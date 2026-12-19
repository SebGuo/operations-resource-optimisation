import json
import unittest

import pandas as pd
from optimise import ROOT, solve


class NetworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = pd.read_csv(ROOT / "results/scenarios.csv").set_index("scenario")
        cls.sites = pd.read_csv(ROOT / "results/sites.csv")
        cls.routes = pd.read_csv(ROOT / "results/routes.csv")

    def test_reproduces_reference(self):
        sites, routes = solve()
        self.assertEqual([x["site"] for x in sites], [1, 4, 5, 7, 9])
        self.assertAlmostEqual(
            sum(x["fixed_cost"] for x in sites) + sum(x["units"] * x["unit_cost"] for x in routes),
            33018.646895,
            places=4,
        )
        self.assertAlmostEqual(self.cases.loc["Base", "total"], 33018.65)

    def test_model_selection(self):
        stats = json.loads((ROOT / "data/model.json").read_text())
        self.assertEqual(stats["n_train"] + stats["n_test"], 90)
        self.assertLess(stats["linear_cv_mse"], stats["tree_cv_mse"])

    def test_coverage_and_cost(self):
        self.assertEqual(len(self.cases), 19)
        for scenario, run in self.cases.query("feasible == 1").iterrows():
            routes = self.routes[self.routes.scenario == scenario]
            sites = self.sites[self.sites.scenario == scenario]
            allocation = routes.groupby("customer").share.sum()
            self.assertEqual(len(allocation), 15)
            self.assertTrue((allocation - 1).abs().max() < 1e-6)
            self.assertLess(abs(routes.units.sum() - run.required), 1e-4)
            self.assertTrue((sites.load <= sites.capacity * sites.limit + 1e-4).all())
            self.assertEqual(set(routes.site) - set(sites.site), set())
            self.assertLess(
                abs((routes.units * routes.unit_cost).sum() + sites.fixed_cost.sum() - run.total),
                0.006,
            )

    def test_stress(self):
        self.assertTrue(pd.isna(self.cases.loc["Fixed capacity +30%", "total"]))
        self.assertEqual(self.cases.loc["Fixed capacity +30% expand", "sites"], 6)
        self.assertEqual(self.cases.loc["10% capacity reserve", "peak_pct"], 90)
        self.assertLessEqual(
            self.cases.loc["Opening budget −10%", "opening"],
            0.9 * self.cases.loc["Base", "opening"],
        )

    def test_outages(self):
        outages = self.cases.loc[self.cases.index.str.contains("offline")]
        self.assertEqual(len(outages), 5)
        for name, c in outages.iterrows():
            self.assertNotIn(name.split()[1], c.network.split(" / "))
        self.assertEqual(outages.delta.idxmax(), "Site 5 offline")

    def test_route_threshold(self):
        z = self.routes.counted
        self.assertTrue((self.routes.share >= 0.01 * z - 1e-6).all())
        self.assertTrue((self.routes.share <= 0.009999 + 0.990001 * z + 1e-6).all())
