from pathlib import Path
from datetime import datetime

def write_report(rows: list[dict]):
    base = Path(__file__).resolve().parents[1]
    out = base / "output"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "daily_report.md"

    day = datetime.utcnow().strftime("%Y-%m-%d")
    shortlist = sorted([r for r in rows if r.get("bucket") == "SHORTLIST"], key=lambda x: x.get("score", 0), reverse=True)
    review = sorted([r for r in rows if r.get("bucket") == "REVIEW"], key=lambda x: x.get("score", 0), reverse=True)

    lines = [f"# Flippa Scout — {day}", "", f"New listings processed: **{len(rows)}**", ""]

    lines.append("## SHORTLIST")
    if not shortlist:
        lines.append("_None today._")
    for r in shortlist[:20]:
        lines += [
            f"- **{r['title']}** (score {r['score']}) {r.get('asking_price_text','')}",
            f"  {r['url']}",
            f"  _Why_: {', '.join(r.get('reasons', []))}",
            ""
        ]

    lines.append("## REVIEW")
    if not review:
        lines.append("_None today._")
    for r in review[:30]:
        lines += [
            f"- **{r['title']}** (score {r['score']}) {r.get('asking_price_text','')}",
            f"  {r['url']}",
            f"  _Why_: {', '.join(r.get('reasons', []))}",
            ""
        ]

    p.write_text("\n".join(lines), encoding="utf-8")
