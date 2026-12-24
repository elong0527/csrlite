# pyre-strict
import unittest

import polars as pl

from csrlite.common.utils import apply_common_filters, filter_to_expr


class TestUtils(unittest.TestCase):
    def test_apply_common_filters_no_filters(self) -> None:
        pop = pl.DataFrame({"id": [1, 2, 3], "group": ["A", "B", "A"]})
        obs = pl.DataFrame({"id": [1, 2, 3], "val": [10, 20, 30]})

        res_pop, res_obs = apply_common_filters(pop, obs, None, None, None)

        self.assertTrue(res_pop.equals(pop))
        self.assertTrue(res_pop.equals(pop))
        self.assertIsNotNone(res_obs)
        self.assertTrue(res_obs.equals(obs))

    def test_apply_common_filters_population_filter(self) -> None:
        pop = pl.DataFrame({"id": [1, 2, 3], "group": ["A", "B", "A"]})
        obs = pl.DataFrame({"id": [1, 2, 3], "val": [10, 20, 30]})

        # Filter for group A
        res_pop, res_obs = apply_common_filters(pop, obs, "group == 'A'", None, None)

        expected_pop = pop.filter(pl.col("group") == "A")
        self.assertTrue(res_pop.equals(expected_pop))
        self.assertTrue(res_pop.equals(expected_pop))
        self.assertIsNotNone(res_obs)
        self.assertTrue(
            res_obs.equals(obs)
        )  # Observation not filtered by population filter directly in this function

    def test_apply_common_filters_observation_filter(self) -> None:
        pop = pl.DataFrame({"id": [1, 2, 3]})
        obs = pl.DataFrame({"id": [1, 2, 3], "val": [10, 20, 30]})

        res_pop, res_obs = apply_common_filters(pop, obs, None, "val > 15", None)

        expected_obs = obs.filter(pl.col("val") > 15)
        self.assertTrue(res_pop.equals(pop))
        self.assertTrue(res_pop.equals(pop))
        self.assertIsNotNone(res_obs)
        self.assertTrue(res_obs.equals(expected_obs))

    def test_apply_common_filters_parameter_filter(self) -> None:
        pop = pl.DataFrame({"id": [1, 2, 3]})
        obs = pl.DataFrame({"id": [1, 2, 3], "param": ["X", "Y", "X"]})

        res_pop, res_obs = apply_common_filters(pop, obs, None, None, "param == 'X'")

        expected_obs = obs.filter(pl.col("param") == "X")
        self.assertTrue(res_pop.equals(pop))
        self.assertTrue(res_pop.equals(pop))
        self.assertIsNotNone(res_obs)
        self.assertTrue(res_obs.equals(expected_obs))

    def test_apply_common_filters_all_filters(self) -> None:
        pop = pl.DataFrame({"id": [1, 2, 3], "group": ["A", "B", "A"]})
        obs = pl.DataFrame({"id": [1, 2, 3], "val": [10, 20, 30], "param": ["X", "Y", "X"]})

        res_pop, res_obs = apply_common_filters(pop, obs, "group == 'A'", "val > 0", "param == 'X'")

        expected_pop = pop.filter(pl.col("group") == "A")
        expected_obs = obs.filter((pl.col("val") > 0) & (pl.col("param") == "X"))

        self.assertTrue(res_pop.equals(expected_pop))
        self.assertTrue(res_pop.equals(expected_pop))
        self.assertIsNotNone(res_obs)
        self.assertTrue(res_obs.equals(expected_obs))

    def test_filter_to_expr_sql_keywords(self) -> None:
        """Columns can have the name of a SQL keyword, which is an error in Polars 2."""
        df = pl.DataFrame(
            {"GROUP": ["A", "B", None], "ORDER": [1, 2, 3], "VALUES": ["order in", "x = 1", "A"]}
        )
        filters = {
            "GROUP = 'A'": [1],
            "GROUP IN ('A', 'B')": [1, 2],
            "GROUP NOT IN ('A')": [2],
            "GROUP IS NULL": [3],
            "NOT GROUP = 'A'": [2],
            "ORDER BETWEEN 1 AND 2": [1, 2],
            "ORDER >= 2 AND (GROUP = 'B' OR VALUES = 'A')": [2, 3],
            "VALUES = 'order in'": [1],
            "VALUES = 'x = 1' OR ORDER = 1": [1, 2],
            "\"GROUP\" = 'A' AND ORDER = 1": [1],
            "1=1": [1, 2, 3],
            "ORDER = 1 OR TRUE = (GROUP = 'B')": [1, 2],
        }
        for filter_str, expected in filters.items():
            with self.subTest(filter_str):
                result = df.filter(filter_to_expr(filter_str))
                self.assertEqual(result["ORDER"].to_list(), expected)

    def test_filter_to_expr_error(self) -> None:
        for filter_str in ["GROUP = ", "1 = = 1"]:
            with self.subTest(filter_str), self.assertRaises(pl.exceptions.PolarsError):
                filter_to_expr(filter_str)
