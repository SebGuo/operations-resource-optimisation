"""Minimise fixed and service costs with predicted throughput limits."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

ROOT = Path(__file__).resolve().parent


def solve(
    multiplier=1, closed=None, budget=None, utilisation=1, keep=None, single=False, frozen=None
):
    net = pd.read_csv(ROOT / "data/network.csv")
    fixed = (
        pd.read_csv(ROOT / "data/sites.csv").set_index("site").sort_index().fixed_cost.to_numpy()
    )
    unit = net.pivot(index="customer", columns="site", values="unit_cost").sort_index().to_numpy()
    demand = net.groupby("customer").demand.first().to_numpy() * multiplier
    assert net.groupby("customer").demand.nunique().max() == 1 and np.isfinite(unit).all()
    m, n = unit.shape
    model = json.loads((ROOT / "data/model.json").read_text())
    base = model["intercept"] + model["fixed_slope"] * fixed
    beta = model["count_slope"]
    if frozen is not None:
        base = np.array([frozen.get(j, base[j]) for j in range(n)])
        beta = 0.0
    # Coordinates are open[j], share[i,j], counted[i,j].
    x = np.arange(n)
    y = n + np.arange(m * n).reshape(m, n)
    z = y + m * n
    costs = np.r_[fixed, (demand[:, None] * unit).ravel(), np.zeros(m * n)]
    integer = np.ones(costs.size, dtype=int)
    if not single:
        integer[y] = 0
    upper = np.ones_like(costs)
    if closed is not None:
        upper[closed] = 0
    if keep is not None:
        upper[list(set(x) - set(keep))] = 0
    constraints = []

    def add(cols, coeff, lower=-np.inf, high=0):
        constraints.append((cols, coeff, lower, high))

    if budget is not None:
        add(x, fixed, high=budget)
    for i in range(m):
        add(y[i], np.ones(n), 1, 1)
        for j in range(n):
            # Below 1%, a fractional route serves volume but adds no capacity credit.
            add([y[i, j], x[j]], [1, -1])
            add([z[i, j], x[j]], [1, -1])
            add([z[i, j], y[i, j]], [0.01, -1])
            add([y[i, j], z[i, j]], [1, -0.990001], high=0.009999)
    for j in range(n):
        add(
            np.r_[y[:, j], x[j], z[:, j]],
            np.r_[demand, -utilisation * base[j], np.full(m, -utilisation * beta)],
        )
    matrix = lil_matrix((len(constraints), costs.size))
    lo, hi = [], []
    for k, (indices, coeff, l, h) in enumerate(constraints):
        matrix[k, indices] = coeff
        lo.append(l)
        hi.append(h)
    res = milp(
        costs,
        integrality=integer,
        bounds=Bounds(0, upper),
        constraints=LinearConstraint(matrix.tocsr(), lo, hi),
        options={"mip_rel_gap": 1e-8, "time_limit": 90},
    )
    if res.status == 2:
        return None
    if not res.success:
        raise RuntimeError(res.message)
    opened = np.rint(res.x[x]).astype(int)
    shares = np.clip(res.x[y], 0, 1)
    counted = np.rint(res.x[z]).astype(int)
    cap = base * opened + beta * counted.sum(0)
    volume = shares * demand[:, None]
    assert np.allclose(shares.sum(1), 1, atol=1e-6, rtol=0)
    assert np.all(volume.sum(0) <= cap * utilisation + 1e-4)
    assert np.all(shares <= opened + 1e-6) and np.all(shares >= 0.01 * counted - 1e-6)
    assert np.all(shares <= 0.009999 + 0.990001 * counted + 1e-6)
    assert abs(res.fun - fixed @ opened - (volume * unit).sum()) < 1e-4
    sites = [
        {
            "site": int(j),
            "fixed_cost": fixed[j],
            "capacity": cap[j],
            "load": volume[:, j].sum(),
            "customers": int(counted[:, j].sum()),
            "limit": utilisation,
        }
        for j in x[opened == 1]
    ]
    routes = [
        {
            "customer": int(i),
            "site": int(j),
            "demand": demand[i],
            "share": shares[i, j],
            "units": volume[i, j],
            "unit_cost": unit[i, j],
            "counted": int(counted[i, j]),
        }
        for i, j in zip(*np.where(shares > 1e-8))
    ]
    return sites, routes


def scenarios():
    base, _ = solve()
    allowed = [s["site"] for s in base]
    envelope = sum(s["fixed_cost"] for s in base)
    yield "Base", {}
    for pct in (10, 20, 30):
        yield f"Demand +{pct}%", {"multiplier": 1 + pct / 100}
        yield f"Existing +{pct}%", {"multiplier": 1 + pct / 100, "keep": allowed}
    yield "Opening budget −10%", {"budget": envelope * 0.90}
    yield "10% capacity reserve", {"utilisation": 0.90}
    yield "Single source", {"single": True}
    for j in allowed:
        yield f"Site {j} offline", {"closed": j}
    capacity = {s["site"]: s["capacity"] for s in base}
    for pct in (10, 20, 30):
        yield (
            f"Fixed capacity +{pct}%",
            {"multiplier": 1 + pct / 100, "keep": allowed, "frozen": capacity},
        )
    yield "Fixed capacity +30% expand", {"multiplier": 1.30, "frozen": capacity}
