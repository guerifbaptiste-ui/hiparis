"""Command line entry point for the Gemini and Mistral observatory."""
import argparse
from .observatory import MISTRAL_RAW, RAW, PROVIDERS, run, read_observations, schedule
from .observatory_analysis import export


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("dry-run", "test", "smoke", "subject", "pilot", "full", "pipeline"):
        command = sub.add_parser(name)
        command.add_argument("--provider", choices=PROVIDERS, default="gemini")
        if name in ("subject", "dry-run"):
            command.add_argument("--subject")
        if name in ("test", "smoke", "subject", "pilot", "full", "pipeline"):
            command.add_argument("--free-tier-confirmed", action="store_true")
            command.add_argument("--billing-confirmed", action="store_true")
    for name in ("analyze", "status"):
        sub.add_parser(name).add_argument("--provider", choices=PROVIDERS, default="gemini")
    args = parser.parse_args()
    try:
        if args.command == "status":
            rows = read_observations(RAW if args.provider == "gemini" else MISTRAL_RAW)
            successful = sum(row["request_status"] == "success" for row in rows.values())
            print(f"{args.provider}: saved {successful}/{len(schedule())} successful responses; {len(rows) - successful} failed slots")
        elif args.command == "analyze":
            result = export(provider=args.provider)
            print(f'Exported {result["counts"]["collected"]} real {args.provider} responses')
        else:
            mode = {"subject": "full", "pipeline": "full"}.get(args.command, args.command)
            result = run(mode, subject_id=getattr(args, "subject", None),
                         confirm_free_tier=getattr(args, "free_tier_confirmed", False),
                         confirm_billing=getattr(args, "billing_confirmed", False),
                         provider=args.provider)
            if args.command == "pipeline":
                result["exported"] = export(provider=args.provider)["counts"]["collected"]
            print(result)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
