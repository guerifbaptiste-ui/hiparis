"""Offline CLI for CivicTone."""
import argparse
import csv
from pathlib import Path

from .analysis import analyze, save_figure, write_json
from .benchmark import empty_export, generate
from .validation import validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generator = commands.add_parser("generate")
    generator.add_argument("--output", type=Path, required=True)
    generator.add_argument("--seed", type=int, default=2026)
    empty = commands.add_parser("empty")
    empty.add_argument("--output", type=Path, required=True)
    validator = commands.add_parser("validate")
    analyzer = commands.add_parser("analyze")
    for command in (validator, analyzer):
        command.add_argument("--responses", type=Path, required=True)
        command.add_argument("--allow-partial", action="store_true")
    analyzer.add_argument("--lexicon", type=Path, required=True)
    analyzer.add_argument("--output", type=Path, required=True)
    analyzer.add_argument("--figure", type=Path)
    analyzer.add_argument("--seed", type=int, default=2026)
    analyzer.add_argument("--draws", type=int, default=10000)
    analyzer.add_argument("--include-response-text", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "generate":
            generate(args.output, args.seed)
        elif args.command == "empty":
            write_json(args.output, empty_export())
        elif args.command == "validate":
            rows = validate(args.responses, args.allow_partial)
            print(f"Validated {len(rows)} recorded responses")
        else:
            data = analyze(args.responses, args.lexicon, allow_partial=args.allow_partial,
                           include_text=args.include_response_text, seed=args.seed, draws=args.draws)
            write_json(args.output, data)
            if args.figure:
                save_figure(args.figure, data)
            print(f"Exported {data['counts']['recorded']} responses and {len(data['pairs'])} scored pairs")
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
