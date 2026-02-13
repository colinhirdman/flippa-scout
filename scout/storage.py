import json, csv
from pathlib import Path
from datetime import datetime

FIELDNAMES = [
    "id", "title", "url", "asking_price_text", "score", "bucket",
    "profit_per_month", "annual_profit", "payback_period",
    "down_payment_20", "sba_monthly_payment", "cashflow_after_debt",
    "seller_location", "reasons", "last_seen",
]

def _base():
    return Path(__file__).resolve().parents[1]

def load_state():
    p = _base() / "data" / "state.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        return json.loads(p.read_text())
    return {"seen_ids": []}

def save_state(state: dict):
    p = _base() / "data" / "state.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=2))

def _num(val):
    if val is None:
        return ""
    return str(val)

def upsert_rows(rows: list[dict]):
    out = _base() / "output"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "candidates.csv"

    existing = {}
    if p.exists():
        with p.open("r", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                existing[r["id"]] = r

    for r in rows:
        existing[r["id"]] = {
            "id": r.get("id", ""),
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "asking_price_text": r.get("asking_price_text", ""),
            "score": str(r.get("score", "")),
            "bucket": r.get("bucket", ""),
            "profit_per_month": _num(r.get("profit_per_month")),
            "annual_profit": _num(r.get("annual_profit")),
            "payback_period": _num(r.get("payback_period")),
            "down_payment_20": _num(r.get("down_payment_20")),
            "sba_monthly_payment": _num(r.get("sba_monthly_payment")),
            "cashflow_after_debt": _num(r.get("cashflow_after_debt")),
            "seller_location": r.get("seller_location", ""),
            "reasons": "; ".join(r.get("reasons", [])),
            "last_seen": datetime.utcnow().isoformat(),
        }

    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES)
        w.writeheader()
        for row in existing.values():
            w.writerow(row)
