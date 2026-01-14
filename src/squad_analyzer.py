"""
Analyzes a manager's squad and provides insights.
"""

from .fpl_client import FPLClient


class SquadAnalyzer:
    POSITION_MAP = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}

    def __init__(self, manager_id: int):
        self.manager_id = manager_id
        self.client = FPLClient()
        self._squad_data = None
        self._manager_info = None

    def get_manager_info(self) -> dict:
        """Get cached manager info."""
        if self._manager_info is None:
            self._manager_info = self.client.get_manager_info(self.manager_id)
        return self._manager_info

    def get_squad_data(self, gameweek: int = None) -> dict:
        """Get squad picks for the gameweek."""
        if gameweek is None:
            gameweek = self.client.get_current_gameweek()
        return self.client.get_manager_squad(self.manager_id, gameweek)

    def get_squad_with_details(self, gameweek: int = None) -> list:
        """Get squad with full player details."""
        squad_data = self.get_squad_data(gameweek)
        picks = squad_data["picks"]

        squad = []
        for pick in picks:
            player = self.client.get_player_by_id(pick["element"])
            team = self.client.get_team_by_id(player["team"])

            squad.append({
                "id": player["id"],
                "name": player["web_name"],
                "full_name": f"{player['first_name']} {player['second_name']}",
                "team": team["short_name"],
                "team_id": team["id"],
                "position": self.POSITION_MAP[player["element_type"]],
                "position_id": player["element_type"],
                "price": player["now_cost"] / 10,
                "form": float(player["form"]),
                "points_per_game": float(player["points_per_game"]),
                "total_points": player["total_points"],
                "minutes": player["minutes"],
                "goals": player["goals_scored"],
                "assists": player["assists"],
                "clean_sheets": player["clean_sheets"],
                "expected_goals": float(player["expected_goals"]),
                "expected_assists": float(player["expected_assists"]),
                "expected_goal_involvements": float(player["expected_goal_involvements"]),
                "ict_index": float(player["ict_index"]),
                "selected_by_percent": float(player["selected_by_percent"]),
                "transfers_in_event": player["transfers_in_event"],
                "transfers_out_event": player["transfers_out_event"],
                "chance_of_playing": player["chance_of_playing_next_round"],
                "news": player["news"],
                "is_captain": pick["is_captain"],
                "is_vice_captain": pick["is_vice_captain"],
                "multiplier": pick["multiplier"],
                "is_benched": pick["multiplier"] == 0,
                "bench_order": pick["position"] - 11 if pick["position"] > 11 else None,
            })

        return squad

    def get_upcoming_fixtures(self, num_gameweeks: int = 5) -> dict:
        """Get upcoming fixtures for each team."""
        fixtures = self.client.get_fixtures()
        current_gw = self.client.get_next_gameweek()
        teams = {t["id"]: t for t in self.client.get_all_teams()}

        upcoming = {team_id: [] for team_id in teams}

        for fixture in fixtures:
            gw = fixture.get("event")
            if gw is None:
                continue
            if current_gw <= gw < current_gw + num_gameweeks:
                home_team = fixture["team_h"]
                away_team = fixture["team_a"]
                home_diff = fixture["team_h_difficulty"]
                away_diff = fixture["team_a_difficulty"]

                upcoming[home_team].append({
                    "gameweek": gw,
                    "opponent": teams[away_team]["short_name"],
                    "opponent_id": away_team,
                    "is_home": True,
                    "difficulty": home_diff,
                })
                upcoming[away_team].append({
                    "gameweek": gw,
                    "opponent": teams[home_team]["short_name"],
                    "opponent_id": home_team,
                    "is_home": False,
                    "difficulty": away_diff,
                })

        return upcoming

    def build_analysis_report(self, gameweek: int = None) -> dict:
        """Build a comprehensive analysis report."""
        manager = self.get_manager_info()
        squad = self.get_squad_with_details(gameweek)
        history = self.client.get_manager_history(self.manager_id)
        fixtures = self.get_upcoming_fixtures()
        next_gw = self.client.get_next_gameweek()

        starters = [p for p in squad if not p["is_benched"]]
        bench = [p for p in squad if p["is_benched"]]

        for player in squad:
            player["fixtures"] = fixtures.get(player["team_id"], [])

        total_value = sum(p["price"] for p in squad)
        bank = history["current"][0]["bank"] / 10 if history["current"] else 0

        injured_or_doubtful = [
            p for p in squad
            if p["chance_of_playing"] is not None and p["chance_of_playing"] < 100
        ]

        return {
            "manager": {
                "id": manager["id"],
                "name": f"{manager['player_first_name']} {manager['player_last_name']}",
                "team_name": manager["name"],
                "overall_rank": manager.get("summary_overall_rank"),
                "overall_points": manager.get("summary_overall_points"),
            },
            "next_gameweek": next_gw,
            "squad": squad,
            "starters": starters,
            "bench": bench,
            "captain": next((p for p in squad if p["is_captain"]), None),
            "vice_captain": next((p for p in squad if p["is_vice_captain"]), None),
            "total_value": round(total_value, 1),
            "bank": bank,
            "free_transfers": history["current"][0]["event_transfers"] if history["current"] else 1,
            "injured_or_doubtful": injured_or_doubtful,
            "chips_available": self._get_available_chips(history),
        }

    def _get_available_chips(self, history: dict) -> list:
        """Determine which chips are still available."""
        used_chips = {chip["name"] for chip in history.get("chips", [])}
        all_chips = {"wildcard", "freehit", "bboost", "3xc"}
        return list(all_chips - used_chips)
