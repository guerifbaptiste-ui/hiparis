"""Command line entry point for the Gemini observatory."""
import argparse
from . import observatory
from .observatory import run, read_observations, schedule
from .observatory_analysis import export
from . import emotion_experiment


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
    for name, text in (("emotion", "Neutral vs emotional prompts, under the neutral-tone system instruction"),
                       ("emotion-raw", "Neutral vs emotional prompts, new questions, no system instruction")):
        emotion = sub.add_parser(name, help=text)
        emotion.add_argument("action", choices=("dry-run", "status", "test", "smoke", "pilot", "subject", "full", "analyze"))
        emotion.add_argument("--subject")
        emotion.add_argument("--free-tier-confirmed", action="store_true")
    billing = sub.add_parser("billing-check", help="Check that the Gemini project is on the Free Tier (sends no billable request)")
    args = parser.parse_args()
    try:
        if args.command == "billing-check":
            key, model = observatory.load_config()
            adapter = observatory.GeminiAdapter(key)
            result = observatory.check_free_tier(adapter)
            print({k: (v.replace(key, "[redacted]") if isinstance(v, str) else v) for k, v in result.items()})
            if result["free_tier"] is not True:
                raise ValueError("Free Tier NOT confirmed: do not run collections")
        elif args.command in emotion_experiment.EXPERIMENTS:
            experiment = emotion_experiment.EXPERIMENTS[args.command]
            if args.action == "status":
                rows = observatory.read_observations(experiment.raw)
                successful = sum(row["request_status"] == "success" for row in rows.values())
                print(f"Saved {successful}/{len(emotion_experiment.schedule(experiment=experiment))} successful responses; {len(rows) - successful} failed slots")
            elif args.action == "analyze":
                result = emotion_experiment.export(experiment=experiment)
                print(f'Exported {result["counts"]["collected"]} responses forming {result["counts"]["pairs"]} neutral/emotional pairs')
            else:
                mode = "full" if args.action == "subject" else args.action
                print(emotion_experiment.run(mode, subject_id=args.subject, confirm_free_tier=args.free_tier_confirmed, experiment=experiment))
        elif args.command == "status":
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
