"""
Builds formatted reports for AI analysis.
"""

from .squad_analyzer import SquadAnalyzer
from .fpl_client import FPLClient


class ReportBuilder:
    def __init__(self, manager_id: int):
        self.analyzer = SquadAnalyzer(manager_id)
        self.client = FPLClient()

    def build_full_report(self) -> str:
        """Build a complete text report for AI analysis."""
        report = self.analyzer.build_analysis_report()
        lines = []

        lines.append("=" * 60)
        lines.append("FPL SQUAD ANALYSIS REPORT")
        lines.append("=" * 60)
        lines.append("")

        lines.append(f"Manager: {report['manager']['name']}")
        lines.append(f"Team: {report['manager']['team_name']}")
        lines.append(f"Overall Rank: {report['manager']['overall_rank']:,}" if report['manager']['overall_rank'] else "Overall Rank: N/A")
        lines.append(f"Total Points: {report['manager']['overall_points']}")
        lines.append(f"Next Gameweek: GW{report['next_gameweek']}")
        lines.append(f"Squad Value: £{report['total_value']}m")
        lines.append(f"Bank: £{report['bank']}m")
        lines.append(f"Chips Available: {', '.join(report['chips_available']) if report['chips_available'] else 'None'}")
        lines.append("")

        lines.append("-" * 60)
        lines.append("CURRENT STARTING XI")
        lines.append("-" * 60)

        for pos in ["GKP", "DEF", "MID", "FWD"]:
            pos_players = [p for p in report["starters"] if p["position"] == pos]
            for p in pos_players:
                captain_marker = " (C)" if p["is_captain"] else " (VC)" if p["is_vice_captain"] else ""
                injury_flag = f" ⚠️ {p['chance_of_playing']}%" if p["chance_of_playing"] is not None and p["chance_of_playing"] < 100 else ""
                fixtures_str = self._format_fixtures(p["fixtures"][:3])
                lines.append(
                    f"  {pos} | {p['name']:<15} | {p['team']:<4} | £{p['price']:.1f}m | "
                    f"Form: {p['form']:.1f} | Pts: {p['total_points']}{captain_marker}{injury_flag}"
                )
                if fixtures_str:
                    lines.append(f"       Fixtures: {fixtures_str}")

        lines.append("")
        lines.append("-" * 60)
        lines.append("BENCH")
        lines.append("-" * 60)

        bench_sorted = sorted(report["bench"], key=lambda x: x["bench_order"] if x["bench_order"] else 99)
        for i, p in enumerate(bench_sorted):
            injury_flag = f" ⚠️ {p['chance_of_playing']}%" if p["chance_of_playing"] is not None and p["chance_of_playing"] < 100 else ""
            lines.append(
                f"  {i+1}. {p['position']} | {p['name']:<15} | {p['team']:<4} | £{p['price']:.1f}m | "
                f"Form: {p['form']:.1f}{injury_flag}"
            )

        if report["injured_or_doubtful"]:
            lines.append("")
            lines.append("-" * 60)
            lines.append("INJURY CONCERNS")
            lines.append("-" * 60)
            for p in report["injured_or_doubtful"]:
                news = p["news"] if p["news"] else "No details"
                lines.append(f"  {p['name']} ({p['team']}): {p['chance_of_playing']}% - {news}")

        lines.append("")
        lines.append("-" * 60)
        lines.append("FIXTURE DIFFICULTY (Next 5 GWs)")
        lines.append("-" * 60)

        squad_teams = set(p["team_id"] for p in report["squad"])
        for team_id in squad_teams:
            team_players = [p for p in report["squad"] if p["team_id"] == team_id]
            if team_players:
                team_name = team_players[0]["team"]
                fixtures = team_players[0]["fixtures"]
                fixtures_str = self._format_fixtures(fixtures)
                player_names = ", ".join(p["name"] for p in team_players)
                lines.append(f"  {team_name}: {fixtures_str}")
                lines.append(f"       Players: {player_names}")

        lines.append("")
        lines.append("-" * 60)
        lines.append("TOP TRANSFER TARGETS (by form)")
        lines.append("-" * 60)

        targets = self._get_transfer_targets(report)
        for pos, players in targets.items():
            lines.append(f"  {pos}:")
            for p in players[:3]:
                lines.append(
                    f"    {p['name']:<15} | {p['team']:<4} | £{p['price']:.1f}m | "
                    f"Form: {p['form']:.1f} | xGI: {p['xgi']:.2f} | Owned: {p['selected_by']}%"
                )

        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)

    def _format_fixtures(self, fixtures: list) -> str:
        """Format fixtures with difficulty coloring."""
        if not fixtures:
            return "No fixtures"

        parts = []
        for f in fixtures:
            venue = "H" if f["is_home"] else "A"
            diff = f["difficulty"]
            diff_marker = "🟢" if diff <= 2 else "🟡" if diff == 3 else "🔴"
            parts.append(f"{f['opponent']}({venue}){diff_marker}")

        return " | ".join(parts)

    def _get_transfer_targets(self, report: dict) -> dict:
        """Get top transfer targets by position."""
        all_players = self.client.get_all_players()
        teams = {t["id"]: t["short_name"] for t in self.client.get_all_teams()}
        squad_ids = {p["id"] for p in report["squad"]}

        position_map = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}
        targets = {"GKP": [], "DEF": [], "MID": [], "FWD": []}

        budget = report["bank"] + max(p["price"] for p in report["squad"])

        for player in all_players:
            if player["id"] in squad_ids:
                continue
            if player["minutes"] < 90:
                continue

            price = player["now_cost"] / 10
            if price > budget:
                continue

            pos = position_map[player["element_type"]]
            targets[pos].append({
                "id": player["id"],
                "name": player["web_name"],
                "team": teams[player["team"]],
                "price": price,
                "form": float(player["form"]),
                "xgi": float(player["expected_goal_involvements"]),
                "selected_by": float(player["selected_by_percent"]),
                "total_points": player["total_points"],
            })

        for pos in targets:
            targets[pos] = sorted(targets[pos], key=lambda x: x["form"], reverse=True)[:5]

        return targets

    def get_raw_data(self) -> dict:
        """Get raw analysis data for programmatic use."""
        return self.analyzer.build_analysis_report()
