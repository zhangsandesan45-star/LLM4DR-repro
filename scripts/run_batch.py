"""Run the fixed cases and seeds, preserving each attempt's raw files."""
import argparse
import csv
from pathlib import Path

from smoke import MODELS, ROOT, SEEDS, load_cases, require_success, run_case, run_options, verify_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, help="run only one pinned model")
    parser.add_argument("--model-dir", type=Path, default=ROOT / "env/models")
    run_options(parser)
    args = parser.parse_args()
    models = {name: args.model_dir / f"{name}.gguf" for name in ((args.model,) if args.model else MODELS)}
    try:
        cases_path, cases = load_cases(args.cases)
        with (ROOT / "sample_24.csv").open(encoding="utf-8-sig", newline="") as stream:
            expected_ids = [row["id"] for row in csv.DictReader(stream)]
        if [case["id"] for case in cases] != expected_ids:
            raise ValueError("Case IDs and ordering must match sample_24.csv")
        if not args.runtime.is_file():
            raise ValueError(f"Runtime missing: {args.runtime}")
        for name, path in models.items():
            verify_model(name, path)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    for name, path in models.items():
        for number, case in enumerate(cases, 1):
            for seed in SEEDS:
                require_success(run_case(name, case, seed, cases_path, path, args))
            print(f"{name}: {number}/{len(cases)} cases finished", flush=True)
    print(f"Batch completed: {len(models) * len(cases) * len(SEEDS)} runs. Logs: {args.logs_dir.resolve()}")


if __name__ == "__main__":
    main()
