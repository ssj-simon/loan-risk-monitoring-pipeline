"""Command-line entry point."""

from __future__ import annotations

import argparse
import json

from .pipeline import run_pipeline
from .sample import generate_sample


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build loan risk monitoring marts")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sample_parser = subparsers.add_parser("generate-sample")
    sample_parser.add_argument("--output", default="data")
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--data", default="data")
    run_parser.add_argument("--output", default="output")
    run_parser.add_argument("--thresholds", default="config/thresholds.yaml")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "generate-sample":
        loans, performance = generate_sample(args.output)
        print(f"Created {loans} and {performance}")
        return 0
    summary = run_pipeline(args.data, args.output, thresholds_path=args.thresholds)
    print(json.dumps({
        "status": summary["status"],
        "mart_row_counts": summary["mart_row_counts"],
        "alerts": summary["alerts"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

