"""SYNTHETIC frequencies (not CPIC data) to test the arithmetic."""
from research.pgx_equity import panel


def test_panel_from_reference():
    assert panel.design_panel({"*2": 0.05, "*3": 0.001, "*4": 0.2}) == {"*2", "*4"}


def test_missed_share_values():
    pan = {"*2", "*4"}; abn = {"*2", "*3", "*5"}
    assert abs(panel.missed_share({"*2": 0.1, "*3": 0.1, "*5": 0.2}, abn, pan) - 0.75) < 1e-9
    assert panel.missed_share({"*4": 0.3}, abn, pan) == 0.0


def test_equal_populations_miss_nothing_below_threshold_alleles_only():
    f = {"*2": 0.05, "*3": 0.05}; assert panel.missed_share(f, {"*2", "*3"}, panel.design_panel(f)) == 0.0
