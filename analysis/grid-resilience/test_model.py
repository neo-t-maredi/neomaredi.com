import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from model import SHOCK, dispatch, simulate

PUBLISHED = Path(__file__).resolve().parents[2] / "public" / "writing" / "grid-resilience"


class TestStorage(unittest.TestCase):
    def test_evening(self):
        for wind, expected in [([50] * 4, [0] * 4), ([0, 0, 50, 150], [0, 0, 50, 0])]:
            result = dispatch([100] * 4, [0] * 4, wind, [0] * 4, 100, 400, 200)
            self.assertEqual(result.unmet.tolist(), expected)

    def test_efficiency(self):
        result = dispatch([0, 100], [100, 0], [0, 0], [0, 0], 100, 100, 0)
        self.assertEqual(result.soc.iloc[0], 85)
        self.assertEqual(result.unmet.iloc[1], 15)

    def test_power_limit(self):
        result = dispatch([100], [0], [0], [0], 40, 400, 400)
        self.assertEqual(result.unmet.iloc[0], 60)


class TestArticle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hourly, cls.summary, cls.limits = simulate()

    def test_annual_arithmetic(self):
        for mean_mw in [500 * .85, 1700 * .25, 500 * .35 + 1000 * .25]:
            self.assertEqual(mean_mw * 8760 / 1000, 3723)

    def test_published_tables(self):
        for name, actual in [("hourly", self.hourly), ("summary", self.summary),
                             ("transmission_sensitivity", self.limits)]:
            pd.testing.assert_frame_equal(actual, pd.read_csv(PUBLISHED / (name + ".csv")),
                                          check_exact=False, atol=1e-8, rtol=1e-10)

    def test_hourly_energy_balance(self):
        for _, week in self.hourly.groupby("portfolio"):
            self.assertEqual(len(week), 168)
            np.testing.assert_allclose(week.solar + week.wind + week.gas + week.discharge + week.unmet,
                                       week.load + week.charge + week.spill, atol=1e-8)
            self.assertAlmostEqual(week.iloc[SHOCK].load.sum(), 30600)

    def test_equal_counts_different_hours(self):
        def shortages(name):
            case = self.hourly[self.hourly.portfolio == name].iloc[SHOCK]
            return set(case.loc[case.unmet > 1e-8, "hour"])
        a, b = shortages("Mixed + battery"), shortages("Spread + battery")
        self.assertEqual((len(a), len(b), len(a & b)), (53, 53, 52))
        self.assertEqual(a - b, {49})
        self.assertEqual(b - a, {73})

    def test_transfer_limit_comparison(self):
        ens = self.limits.pivot(index="remote_import_limit_mw", columns="profile",
                                values="shock_unserved_mwh")
        self.assertAlmostEqual(ens.common[0], ens.different[0])
        self.assertAlmostEqual(ens.common[150], self.summary.iloc[2].shock_unserved_mwh)
        self.assertAlmostEqual(ens.different[150], self.summary.iloc[3].shock_unserved_mwh)
        self.assertEqual(round(100 * (1 - ens.different[150] / ens.common[150]), 1), 13.5)
        self.assertEqual(round(ens.different[150] - ens.different[250]), 43)
