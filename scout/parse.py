def parse_listings(raw_listings: list[dict]):
    """Convert raw API listing objects into a normalized format for scoring."""
    out = {}

    for item in raw_listings:
        lid = str(item.get("id", ""))
        if not lid:
            continue

        asking = _to_float(item.get("buy_it_now_price")) or _to_float(item.get("current_price"))
        profit_mo = _to_float(item.get("profit_per_month"))
        avg_profit = _to_float(item.get("average_profit"))
        monthly_profit = profit_mo or avg_profit

        annual_profit = monthly_profit * 12 if monthly_profit else None
        payback_period = None
        if asking and annual_profit and annual_profit > 0:
            payback_period = round(asking / annual_profit, 2)

        down_20 = round(asking * 0.20, 2) if asking else None
        sba_monthly = _sba_payment(asking * 0.80) if asking else None
        cashflow_after_debt = None
        if monthly_profit is not None and sba_monthly is not None:
            cashflow_after_debt = round(monthly_profit - sba_monthly, 2)

        out[lid] = {
            "id": lid,
            "title": (item.get("title") or "")[:200],
            "url": item.get("html_url") or f"https://flippa.com/listings/{lid}",
            "property_type": item.get("property_type", ""),
            "sale_method": item.get("sale_method", ""),
            "asking_price": asking,
            "asking_price_text": _format_price(item),
            "revenue_per_month": _to_float(item.get("revenue_per_month")),
            "profit_per_month": monthly_profit,
            "annual_profit": annual_profit,
            "payback_period": payback_period,
            "down_payment_20": down_20,
            "sba_monthly_payment": sba_monthly,
            "cashflow_after_debt": cashflow_after_debt,
            "average_profit": avg_profit,
            "average_revenue": _to_float(item.get("average_revenue")),
            "has_verified_revenue": bool(item.get("has_verified_revenue")),
            "has_verified_traffic": bool(item.get("has_verified_traffic")),
            "business_model": item.get("business_model", ""),
            "summary": (item.get("summary") or "")[:600],
            "revenue_sources": item.get("revenue_sources", []),
            "seller_location": item.get("seller_location") or "",
        }

    return list(out.values())


def _to_float(val):
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _format_price(item):
    price = _to_float(item.get("buy_it_now_price")) or _to_float(item.get("display_price")) or _to_float(item.get("current_price"))
    if price is not None:
        return f"${price:,.0f}"
    return ""


def _sba_payment(principal, annual_rate=0.10, years=10):
    """Monthly payment for SBA loan: 10% interest, 10-year amortization."""
    if not principal or principal <= 0:
        return None
    r = annual_rate / 12
    n = years * 12
    payment = principal * (r * (1 + r) ** n) / ((1 + r) ** n - 1)
    return round(payment, 2)
