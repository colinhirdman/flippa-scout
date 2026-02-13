import yaml
from pathlib import Path

_criteria_cache = None

def _load_criteria():
    global _criteria_cache
    if _criteria_cache is None:
        base = Path(__file__).resolve().parents[1]
        _criteria_cache = yaml.safe_load((base / "criteria.yml").read_text())
    return _criteria_cache


def _is_ecommerce(l: dict, c: dict):
    """Classify listing as ecommerce using property_type + keyword fallback."""
    if l.get("property_type") in c["ecommerce"]["valid_property_types"]:
        return True
    ctx = f"{(l.get('title') or '')} {(l.get('summary') or '')}".lower()
    return any(kw in ctx for kw in c["ecommerce"]["positive_keywords"])


def score_listing(l: dict):
    c = _load_criteria()

    title = (l.get("title") or "").lower()
    summary = (l.get("summary") or "").lower()
    ctx = f"{title} {summary}"
    location = (l.get("seller_location") or "").upper()

    # --- AUTO-REJECT checks ---

    # Regulated keywords
    for kw in c["no_go"]["regulated_keywords"]:
        if kw in ctx:
            return {"score": 0, "bucket": "AUTO-REJECT", "reasons": [f"no-go: {kw}"]}

    # Non-ecommerce keywords
    for kw in c["no_go"]["non_ecommerce_keywords"]:
        if kw in ctx:
            return {"score": 0, "bucket": "AUTO-REJECT", "reasons": [f"not ecommerce: {kw}"]}

    # Not ecommerce by classification
    if not _is_ecommerce(l, c):
        return {"score": 0, "bucket": "AUTO-REJECT", "reasons": ["not ecommerce"]}

    # Over budget
    asking = l.get("asking_price")
    if asking is not None and asking > c["budget"]["max_asking_price"]:
        return {"score": 0, "bucket": "AUTO-REJECT", "reasons": [f"over budget ${asking:,.0f}"]}

    # Negative profit
    profit = l.get("profit_per_month")
    if profit is not None and profit < 0:
        return {"score": 0, "bucket": "AUTO-REJECT", "reasons": [f"negative profit ${profit:,.0f}/mo"]}

    # Missing critical financial data
    if asking is None and profit is None:
        return {"score": 0, "bucket": "AUTO-REJECT", "reasons": ["missing price and profit data"]}

    # Non-US → REVIEW (not reject, per spec)
    forced_review = False
    location_note = ""
    if "UNITED STATES" in location:
        location_note = "US-based"
    elif location:
        forced_review = True
        location_note = f"non-US: {l.get('seller_location', '')}"
    else:
        forced_review = True
        location_note = "location unknown"

    # --- SCORING ---
    score = 0
    reasons = [location_note]
    w = c["weights"]

    # 1. Recurring / repeat revenue (15 pts)
    recurring_words = ["subscription", "recurring", "mrr", "repeat", "members", "monthly plan", "auto-ship", "subscribe"]
    rev_sources = [s.lower() if isinstance(s, str) else "" for s in l.get("revenue_sources", [])]
    if any(rw in ctx for rw in recurring_words) or "subscription" in rev_sources:
        score += w["recurring"]
        reasons.append("recurring revenue")

    # 2. Branded product (15 pts) — not arbitrage/reseller
    brand_words = ["brand", "branded", "trademark", "private label", "own brand", "proprietary", "dtc", "direct to consumer"]
    arbitrage_words = ["arbitrage", "reseller", "reselling", "wholesale flip", "retail arbitrage"]
    if any(bw in ctx for bw in brand_words) and not any(aw in ctx for aw in arbitrage_words):
        score += w["branded_product"]
        reasons.append("branded product")

    # 3. Operational simplicity (10 pts)
    if any(kw in ctx for kw in c["no_go"]["complexity_keywords"]):
        reasons.append("complex operations")
    else:
        score += w["simplicity"]
        reasons.append("simple operations")

    # 4. Low SKU complexity (10 pts)
    high_sku_words = ["1000+ sku", "hundreds of sku", "large catalog", "10,000 products", "5,000 products"]
    low_sku_words = ["few sku", "single product", "1 sku", "2 sku", "3 sku", "focused catalog", "niche product"]
    if any(lw in ctx for lw in low_sku_words):
        score += w["low_sku"]
        reasons.append("low SKU count")
    elif not any(hw in ctx for hw in high_sku_words):
        score += w["low_sku"] // 2
        reasons.append("SKU count unclear")

    # 5. Low supplier concentration risk (5 pts)
    risky_supplier = ["single supplier", "one supplier", "sole source", "china only", "dependent on"]
    if not any(rs in ctx for rs in risky_supplier):
        score += w["low_supplier_risk"]
        reasons.append("no supplier red flags")

    # 6. Low ad dependency (10 pts)
    ad_dependent = ["paid ads", "facebook ads", "google ads", "ppc dependent", "high ad spend", "ad-driven", "ad heavy"]
    organic_words = ["organic", "seo", "word of mouth", "email list", "repeat customer", "zero ad spend", "no ad spend", "low ad spend"]
    if any(ow in ctx for ow in organic_words):
        score += w["low_ad_dependency"]
        reasons.append("low ad dependency")
    elif not any(aw in ctx for aw in ad_dependent):
        score += w["low_ad_dependency"] // 2
        reasons.append("ad dependency unclear")

    # 7. Payback period (15 pts)
    payback = l.get("payback_period")
    if payback is not None and payback <= c["targets"]["max_payback_years"]:
        score += w["payback_period"]
        reasons.append(f"payback {payback:.1f}yr")
    elif payback is not None:
        reasons.append(f"slow payback {payback:.1f}yr")
    else:
        reasons.append("payback unknown")

    # 8. Profit signal (15 pts)
    if profit is not None and profit >= c["targets"]["min_monthly_profit"]:
        score += w["profit_signal"]
        reasons.append(f"profit ${profit:,.0f}/mo")
    elif profit is not None:
        reasons.append(f"low profit ${profit:,.0f}/mo")
    else:
        reasons.append("no profit data")

    # 9. Saves-money angle (5 pts bonus)
    saves = ["save", "savings", "reduce cost", "cut cost", "roi", "pays for itself"]
    if any(x in ctx for x in saves):
        score += w["saves_money"]
        reasons.append("saves-money angle")

    # Bonus notes (no points, informational)
    if l.get("has_verified_revenue"):
        reasons.append("verified revenue")

    # Bucket assignment
    t = c["thresholds"]
    if forced_review:
        bucket = "REVIEW"
    elif score >= t["shortlist"]:
        bucket = "SHORTLIST"
    elif score >= t["review"]:
        bucket = "REVIEW"
    else:
        bucket = "REVIEW"

    return {"score": score, "bucket": bucket, "reasons": reasons}
