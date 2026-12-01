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
