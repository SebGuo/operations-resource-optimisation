"""Re-optimise each scenario, reconcile in SQLite and regenerate the offline report."""

import sqlite3

import pandas as pd
from optimise import ROOT, scenarios, solve
from render import render


def main():
    sites, routes, manifest = [], [], []
    qty = pd.read_csv(ROOT / "data/network.csv").groupby("customer").demand.first().sum()
    for name, args in scenarios():
        outcome = solve(**args)
        manifest.append(
            {
                "scenario": name,
                "feasible": int(outcome is not None),
                "required": round(qty * args.get("multiplier", 1), 2),
            }
        )
        if outcome is not None:
            sites.extend(dict(scenario=name, **s) for s in outcome[0])
            routes.extend(dict(scenario=name, **r) for r in outcome[1])
    db = sqlite3.connect(":memory:")
    for key, rows in [("manifest", manifest), ("sites", sites), ("routes", routes)]:
        pd.DataFrame(rows).to_sql(key, db, index=False)
    db.executescript((ROOT / "sql/performance.sql").read_text())
    errors = db.execute((ROOT / "sql/checks.sql").read_text()).fetchall()
    if errors:
        raise ValueError(errors)
    for src, dst in [("kpis", "scenarios"), ("sites", "sites"), ("routes", "routes")]:
        pd.read_sql("SELECT * FROM " + src, db).to_csv(
            ROOT / f"results/{dst}.csv", index=False, float_format="%.9g"
        )
    render()


if __name__ == "__main__":
    main()
