"""Watt: serve the hourly forecast, the flagged hours, and the measured numbers.

Run: python app.py  -> http://127.0.0.1:8010
"""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import pandas as pd

ROOT = Path(__file__).resolve().parent
RESULTS = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
SCORED = pd.read_csv(ROOT / "scored.csv", parse_dates=["ts"])
SCORED["date"] = SCORED["ts"].dt.date.astype(str)
SCORED["hour"] = SCORED["ts"].dt.hour

AR_HOURS = ["١٢", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩", "١٠", "١١",
            "١٢", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩", "١٠", "١١"]


def arabic_time(hour: int) -> str:
    suffix = "ص" if hour < 12 else "م"
    return f"{AR_HOURS[hour]} {suffix}"


def explain(row) -> str:
    gap = row["gap_kw"]
    load = row["actual_kw"]
    if gap >= 3.0:
        return "السحب أعلى بكتير من المعتاد في الساعة دي، وده شكل جهاز كبير شغال في وقت مش متوقع"
    if load >= 4.0:
        return "السحب نفسه عالي، مش بس أعلى من التوقع"
    if 18 <= row["hour"] <= 22:
        return "وقت الذروة، والفرق فوق الحد، يعني حاجة زيادة اشتغلت مع الليل"
    return "فرق واضح فوق المعدل الطبيعي للساعة دي من الأسبوع"


def english_time(hour: int) -> str:
    suffix = "AM" if hour < 12 else "PM"
    h = hour % 12 or 12
    return f"{h} {suffix}"


def explain_en(row) -> str:
    gap = row["gap_kw"]
    load = row["actual_kw"]
    if gap >= 3.0:
        return "draw is far above the usual for this hour, the shape of a big appliance running when it should not"
    if load >= 4.0:
        return "the draw itself is high, not just above the forecast"
    if 18 <= row["hour"] <= 22:
        return "peak hours, and the gap is over the line, so something extra ran into the evening"
    return "a clear gap above the normal level for this hour of the week"


def day_payload(date: str):
    rows = SCORED[SCORED["date"] == date].sort_values("hour")
    if rows.empty:
        return None
    return {
        "date": date,
        "hours": [{
            "hour": int(r["hour"]),
            "label": arabic_time(int(r["hour"])),
            "label_en": english_time(int(r["hour"])),
            "actual": round(float(r["actual_kw"]), 2),
            "pred": round(float(r["pred_kw"]), 2),
            "gap": round(float(r["gap_kw"]), 2),
            "flag": int(r["flag"]),
            "why": explain(r),
            "why_en": explain_en(r),
        } for _, r in rows.iterrows()],
    }


class Handler(SimpleHTTPRequestHandler):
    server_version = "watt/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        pass

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/meta":
            days = (SCORED[SCORED["flag"] == 1].groupby("date").size()
                    .sort_index(ascending=False))
            return self._json({
                "results": RESULTS,
                "days": [{"date": d, "flags": int(n)} for d, n in days.items()],
            })
        if path == "/api/day":
            date = (parse_qs(parsed.query).get("date") or [""])[0]
            payload = day_payload(date)
            if payload is None:
                return self._json({"error": "no such day"}, 404)
            return self._json(payload)
        if path == "/api/top":
            top = SCORED[SCORED["flag"] == 1].nlargest(8, "gap_kw")
            return self._json({"rows": [{
                "date": str(r["date"]),
                "label": arabic_time(int(r["hour"])),
                "label_en": english_time(int(r["hour"])),
            "label_en": english_time(int(r["hour"])),
                "actual": round(float(r["actual_kw"]), 2),
                "pred": round(float(r["pred_kw"]), 2),
                "gap": round(float(r["gap_kw"]), 2),
                "why": explain(r),
                "why_en": explain_en(r),
            } for _, r in top.iterrows()]})
        return super().do_GET()


def main():
    port = 8010
    print(f"watt on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
