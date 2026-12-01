import argparse
import pandas as pd
from queries import AttendanceAnalyzer


SKY_CONDITIONS = ["sunny", "cloudy", "overcast", "dome"]
PRECIPITATION_TYPES = ["none", "drizzle", "rain", "showers", "snow"]
DAYS_OF_WEEK = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
]


def _print_section(title: str) -> None:
    print(f"\n{title}")
    print("-" * len(title))


def _prompt_choice(prompt: str, choices: list[str]) -> str:
    normalized_choices = {choice.casefold(): choice for choice in choices}
    while True:
        value = input(prompt).strip()
        if value.casefold() in {"q", "quit"}:
            raise KeyboardInterrupt
        choice = normalized_choices.get(value.casefold())
        if choice is not None:
            return choice
        print(f"Please choose one of: {', '.join(choices)}.")


class GameSimulator:
    def __init__(self):
        self.qa = AttendanceAnalyzer()

    def simulate(
        self,
        home_team: str,
        vis_team: str,
        day_of_week: str,
        daynight: str,
        sky: str = None,
        precip: str = None,
        temp: int = None
    ):
        print("\nBASEBALL GAME FORECAST")
        print("=" * 22)
        print(f"Game: {vis_team} at {home_team}")
        print(f"When: {day_of_week}, {daynight.title()} game")
        if sky and precip and temp is not None:
            print(f"Weather: {sky.title()}, {precip.title()}, {temp}°F")

        _print_section("ATTENDANCE")
        df_att = self.qa.simulate_attendance(home_team, vis_team, day_of_week, daynight)

        park_id = self.qa.get_park_id(home_team)
        capacity = self.qa.get_park_capacity(park_id) if park_id else None

        if df_att.empty or pd.isna(df_att.iloc[0]['predicted_attendance']):
            print("Not enough historical data to estimate attendance.")
        else:
            row = df_att.iloc[0]
            pred_att = int(row['predicted_attendance'])
            print(f"Predicted attendance  {pred_att:,}")
            print(f"Expected range        {int(row['low_estimate']):,} to {int(row['high_estimate']):,}")

            if capacity:
                pct_full = (pred_att / capacity) * 100
                if pct_full > 100:
                    pct_full = 100
                if pred_att > capacity:
                    pred_att = capacity

                print(f"Stadium capacity      {pct_full:.1f}% full ({pred_att:,} / {capacity:,})")

            print(f"Historical basis      {row['match_level']} (n={int(row['sample_size'])})")

        _print_section("FACTORS")
        df_factors = self.qa.factor_impacts(home_team, day_of_week, sky, precip, temp)
        if df_factors.empty:
            print("No factor-specific estimates available.")
        else:
            for _, r in df_factors.iterrows():
                impact = int(r['Impact'])
                sign = "+" if impact > 0 else ""
                print(f"{r['Factor']:<25} {sign}{impact:,} fans")

        _print_section("SECONDARY TICKET PRICES")
        df_tickets = self.qa.predict_ticket_prices(home_team, vis_team)
        if df_tickets.empty or pd.isna(df_tickets.iloc[0]['predicted_floor']):
            print("No secondary-market estimates available for this matchup.")
        else:
            row = df_tickets.iloc[0]
            print(f"Floor price       ${row['predicted_floor']:,.2f}")
            average_price = f"${row['predicted_avg']:,.2f}" if pd.notna(row['predicted_avg']) else "N/A"
            print(f"Average price     {average_price}")
            print(f"Ceiling price     ${row['predicted_ceiling']:,.2f}")
            print(f"Historical basis  {row['match_level']} (n={int(row['data_points'])})")
        print()

def interactive_mode():
    print("INTERACTIVE SIMULATOR")
    print("Type q at any prompt, or press Ctrl+C, to quit.\n")
    sim = GameSimulator()
    valid_teams = sim.qa.get_valid_teams()

    while True:
        try:
            home = _prompt_choice("Home team code: ", valid_teams)
            vis = _prompt_choice("Visiting team code: ", valid_teams)
            if home == vis:
                print("Choose two different teams.")
                continue

            dow = _prompt_choice("Day of week: ", DAYS_OF_WEEK)
            dn = _prompt_choice("Game time (day/night): ", ["day", "night"])
            do_weather = _prompt_choice("Include weather? (y/n): ", ["y", "n"]) == "y"
            sky = None
            precip = None
            temp = None
            if do_weather:
                sky = _prompt_choice("Sky condition: ", SKY_CONDITIONS)
                precip = _prompt_choice("Precipitation: ", PRECIPITATION_TYPES)
                while True:
                    temp_str = input("Temperature (0-120 °F): ").strip()
                    if temp_str.casefold() in {"q", "quit"}:
                        raise KeyboardInterrupt
                    try:
                        temp = int(temp_str)
                    except ValueError:
                        print("Enter a whole number between 0 and 120.")
                        continue
                    if 0 <= temp <= 120:
                        break
                    print("Temperature must be between 0 and 120 °F.")

            sim.simulate(home, vis, dow, dn, sky, precip, temp)
            if _prompt_choice("Run another forecast? (y/n): ", ["y", "n"]) == "n":
                print("Exiting simulator.")
                return
        except (KeyboardInterrupt, EOFError):
            print("\nExiting simulator.")
            return

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Baseball Attendance & Ticket Simulator")
    parser.add_argument("--home", type=str, help="Home team ID (e.g. BOS)")
    parser.add_argument("--vis", type=str, help="Visiting team ID (e.g. NYA)")
    parser.add_argument("--dow", type=str, help="Day of week (e.g. Saturday)")
    parser.add_argument("--dn", type=str, choices=['day', 'night'], help="Day or night game")
    parser.add_argument("--sky", type=str, help="Sky condition (e.g. sunny, cloudy)")
    parser.add_argument("--precip", type=str, help="Precipitation (e.g. none, rain)")
    parser.add_argument("--temp", type=int, help="Temperature in Fahrenheit")
    parser.add_argument("-i", "--interactive", action="store_true", help="Run in interactive mode")
    
    args = parser.parse_args()
    
    if args.interactive:
        interactive_mode()
    elif args.home and args.vis and args.dow and args.dn:
        sim = GameSimulator()
        sim.simulate(
            home_team=args.home.upper(),
            vis_team=args.vis.upper(),
            day_of_week=args.dow.title(),
            daynight=args.dn.lower(),
            sky=args.sky.lower() if args.sky else None,
            precip=args.precip.lower() if args.precip else None,
            temp=args.temp
        )
    else:
        parser.print_help()
        print("\nExample usage:")
        print("  python simulator.py --home BOS --vis NYA --dow Saturday --dn day --sky sunny --precip none --temp 75")
        print("  python simulator.py -i")
