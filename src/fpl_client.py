"""
FPL API client for fetching squad and gameweek data.
Uses the official Fantasy Premier League API (no auth required for public data).
"""

import requests
from typing import Optional


class FPLClient:
    BASE_URL = "https://fantasy.premierleague.com/api"

    def __init__(self):
        self.session = requests.Session()
        self._bootstrap_data = None

    def get_bootstrap_data(self) -> dict:
        """Get static data: all players, teams, gameweeks, etc."""
        if self._bootstrap_data is None:
            response = self.session.get(f"{self.BASE_URL}/bootstrap-static/")
            response.raise_for_status()
            self._bootstrap_data = response.json()
        return self._bootstrap_data

    def get_current_gameweek(self) -> int:
        """Get the current gameweek number."""
        data = self.get_bootstrap_data()
        for gw in data["events"]:
            if gw["is_current"]:
                return gw["id"]
            if gw["is_next"]:
                return gw["id"]
        return 1

    def get_next_gameweek(self) -> int:
        """Get the next gameweek number."""
        data = self.get_bootstrap_data()
        for gw in data["events"]:
            if gw["is_next"]:
                return gw["id"]
        return self.get_current_gameweek() + 1

    def get_manager_info(self, manager_id: int) -> dict:
        """Get manager's basic info."""
        response = self.session.get(f"{self.BASE_URL}/entry/{manager_id}/")
        response.raise_for_status()
        return response.json()

    def get_manager_squad(self, manager_id: int, gameweek: Optional[int] = None) -> dict:
        """Get manager's squad picks for a gameweek."""
        if gameweek is None:
            gameweek = self.get_current_gameweek()
        response = self.session.get(f"{self.BASE_URL}/entry/{manager_id}/event/{gameweek}/picks/")
        response.raise_for_status()
        return response.json()

    def get_manager_history(self, manager_id: int) -> dict:
        """Get manager's history (past gameweeks, chips, transfers)."""
        response = self.session.get(f"{self.BASE_URL}/entry/{manager_id}/history/")
        response.raise_for_status()
        return response.json()

    def get_manager_transfers(self, manager_id: int) -> list:
        """Get manager's transfer history."""
        response = self.session.get(f"{self.BASE_URL}/entry/{manager_id}/transfers/")
        response.raise_for_status()
        return response.json()

    def get_fixtures(self) -> list:
        """Get all fixtures for the season."""
        response = self.session.get(f"{self.BASE_URL}/fixtures/")
        response.raise_for_status()
        return response.json()

    def get_player_by_id(self, player_id: int) -> Optional[dict]:
        """Get player details by ID."""
        data = self.get_bootstrap_data()
        for player in data["elements"]:
            if player["id"] == player_id:
                return player
        return None

    def get_team_by_id(self, team_id: int) -> Optional[dict]:
        """Get team details by ID."""
        data = self.get_bootstrap_data()
        for team in data["teams"]:
            if team["id"] == team_id:
                return team
        return None

    def get_all_players(self) -> list:
        """Get all players."""
        return self.get_bootstrap_data()["elements"]

    def get_all_teams(self) -> list:
        """Get all teams."""
        return self.get_bootstrap_data()["teams"]

    def get_element_types(self) -> list:
        """Get position types (GKP, DEF, MID, FWD)."""
        return self.get_bootstrap_data()["element_types"]
