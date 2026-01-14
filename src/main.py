"""
FPL Buddy - Fantasy Premier League Assistant
Run this to analyze your squad and get AI-powered advice.
"""

import sys
from .report_builder import ReportBuilder


def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src.main <manager_id>")
        print("")
        print("To find your manager ID:")
        print("  1. Go to fantasy.premierleague.com")
        print("  2. Click 'Points' tab")
        print("  3. Look at the URL - it will be like: /entry/XXXXXX/event/XX")
        print("  4. The XXXXXX is your manager ID")
        sys.exit(1)

    manager_id = int(sys.argv[1])

    print(f"Fetching data for manager {manager_id}...")
    print("")

    try:
        builder = ReportBuilder(manager_id)
        report = builder.build_full_report()
        print(report)

        print("")
        print("=" * 60)
        print("ANALYSIS PROMPT FOR AI ASSISTANT")
        print("=" * 60)
        print("")
        print("Copy the report above and ask me:")
        print("  - 'Who should I captain this week?'")
        print("  - 'What transfers should I make?'")
        print("  - 'Should I use my wildcard?'")
        print("  - 'Who should I bench?'")
        print("")

    except Exception as e:
        print(f"Error: {e}")
        print("")
        print("Make sure the manager ID is correct and the FPL API is accessible.")
        sys.exit(1)


if __name__ == "__main__":
    main()
