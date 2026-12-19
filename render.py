"""Bundle local CSV tables and the view in one HTML file, with no network requests."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent


def render():
    tables = {}
    for folder in ("data", "results"):
        for p in (ROOT / folder).glob("*.csv"):
            if p.stem in INCLUDED:
                tables[p.stem] = json.loads(
                    pd.read_csv(p).to_json(orient="records", force_ascii=False, double_precision=10)
                )
    if set(tables) != set(INCLUDED):
        raise ValueError("Missing dashboard tables")
    payload = json.dumps(tables, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    html = (ROOT / "template.html").read_text(encoding="utf-8")
    (ROOT / "index.html").write_text(html.replace("@@DATA@@", payload), encoding="utf-8")


INCLUDED = ["scenarios", "sites", "routes"]
if __name__ == "__main__":
    render()
