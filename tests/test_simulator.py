import importlib.util
from pathlib import Path

from queries import AttendanceAnalyzer
from simulator import GameSimulator


class FakeAnalyzer:
    def __init__(self):
        pass

    def simulate_attendance(self, *args):
        import pandas as pd
        return pd.DataFrame(
            [{
                "predicted_attendance": 45000,
                "low_estimate": 40000,
                "high_estimate": 50000,
                "match_level": "Exact Match",
                "sample_size": 10,
            }]
        )

    def get_park_id(self, home_team):
        return "BOS01"

    def get_park_capacity(self, park_id):
        return 40000

    def factor_impacts(self, *args):
        import pandas as pd
        return pd.DataFrame()

    def predict_ticket_prices(self, *args):
        import pandas as pd
        return pd.DataFrame()


def test_capacity_clips_displayed_prediction(capsys):
    simulator = GameSimulator.__new__(GameSimulator)
    simulator.qa = FakeAnalyzer()

    simulator.simulate("BOS", "NYA", "Saturday", "day")

    output = capsys.readouterr().out
    assert "Stadium Capacity:     100.0% full (40,000 / 40,000)" in output


def test_postseason_mode_output_omits_factors_and_tickets(capsys):
    simulator = GameSimulator.__new__(GameSimulator)
    simulator.qa = FakeAnalyzer()

    simulator.simulate("BOS", "NYA", game_type="postseason")

    output = capsys.readouterr().out
    assert "Game Type: Post-Season" in output
    assert "FACTOR IMPACT ANALYSIS" not in output
    assert "Postseason ticket pricing is not available" in output


def test_dashboard_simulator_postseason_callbacks():
    import dash

    dash.Dash(__name__, use_pages=False)
    page_path = (
        Path(__file__).resolve().parent.parent
        / "frontend"
        / "src"
        / "pages"
        / "simulator.py"
    )
    spec = importlib.util.spec_from_file_location("dashboard_simulator_page", page_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    reg_style, post_style, badge_text, badge_cls = module.toggle_game_type_mode("postseason")
    assert reg_style == {"display": "none"}
    assert post_style == {"display": "block"}
    assert badge_text == "POST-SEASON"
    assert "postseason" in badge_cls

    reg_style2, post_style2, badge_text2, badge_cls2 = module.toggle_game_type_mode("regular")
    assert reg_style2 == {"display": "block"}
    assert post_style2 == {"display": "none"}
    assert badge_text2 == "REGULAR SEASON"
    assert "regular" in badge_cls2

    output = module.run_simulation(
        1, "BOS", "NYA", "postseason", "Saturday", "day", "sunny", "none", 75
    )
    assert "Game Type: Post-Season" in output
    assert "Postseason ticket pricing is not available" in output
