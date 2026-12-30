"""Fetch the raw UCI file this project uses.

    python download.py     -> household_power_consumption.txt (127 MB)

Source: UCI Machine Learning Repository, Individual household electric power
consumption, dataset 235. Licensed CC BY 4.0.
"""
import io
import urllib.request
import zipfile
from pathlib import Path

URL = ("https://archive.ics.uci.edu/static/public/235/"
       "individual+household+electric+power+consumption.zip")
OUT = Path(__file__).resolve().parent / "household_power_consumption.txt"


def main() -> None:
    if OUT.exists():
        print(f"{OUT.name} already here")
        return
    print("downloading 20 MB zip ...")
    with urllib.request.urlopen(URL) as r:
        blob = r.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = [n for n in z.namelist() if n.endswith(".txt")][0]
        OUT.write_bytes(z.read(name))
    print(f"wrote {OUT.name} ({OUT.stat().st_size/1e6:.0f} MB)")


if __name__ == "__main__":
    main()
