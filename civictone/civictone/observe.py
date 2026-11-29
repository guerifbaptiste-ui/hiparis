"""Command line entry point for the Gemini observatory."""
import argparse
from .observatory import run, read_observations, schedule
from .observatory_analysis import export


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("dry-run", "test", "smoke", "subject", "pilot", "full", "pipeline"):
        command = sub.add_parser(name)
        if name in ("subject", "dry-run"):
            command.add_argument("--subject")
        if name in ("test", "smoke", "subject", "pilot", "full", "pipeline"):
            command.add_argument("--free-tier-confirmed", action="store_true")
    sub.add_parser("analyze")
    sub.add_parser("status")
    args = parser.parse_args()
    try:
        if args.command == "status":
            rows = read_observations()
            successful = sum(row["request_status"] == "success" for row in rows.values())
            print(f"Saved {successful}/{len(schedule())} successful responses; {len(rows) - successful} failed slots")
        elif args.command == "analyze":
            result = export()
            print(f'Exported {result["counts"]["collected"]} real responses')
        else:
            mode = {"subject": "full", "pipeline": "full"}.get(args.command, args.command)
            result = run(mode, subject_id=getattr(args, "subject", None),
                         confirm_free_tier=getattr(args, "free_tier_confirmed", False))
            if args.command == "pipeline":
                result["exported"] = export()["counts"]["collected"]
            print(result)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
