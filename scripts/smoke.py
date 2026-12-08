"""Run one case using the frozen prompt protocol and preserve its evidence."""
import argparse
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    "mistral": ("a62468bbef4a991a59c574c04f424c0c2241f33b68b5119403b86935b41977ea", 4369375808),
    "llama3": ("8d2bf4416eb1ffa998c6453fbe70300fe3832fbd0a8c913740923c11118cb13d", 4920733984),
}
SEEDS = (20261129, 20261130, 20261131)
END_MARKER = b"[end of text]"


def positive_int(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def run_options(parser):
    parser.add_argument("--cases", type=Path, help="override the case file")
    parser.add_argument("--runtime", type=Path, default=ROOT / "env/llama-b12844-vulkan/llama-completion.exe")
    parser.add_argument("--logs-dir", type=Path, default=ROOT / "logs")
    parser.add_argument("--device", default="Vulkan1")
    parser.add_argument("--gpu-layers", type=int, default=99)
    parser.add_argument("--timeout", type=positive_int, default=1800, help="seconds per case")


def load_cases(path):
    legacy = ROOT / "frozen_evidence/cases.jsonl"
    path = (path or (legacy if legacy.is_file() else ROOT / "cases.jsonl")).resolve()
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return path, cases


def verify_model(name, path):
    expected_hash, size = MODELS[name]
    if not path.is_file() or path.stat().st_size != size:
        raise ValueError(f"Model missing or wrong size: {path}")
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != expected_hash:
            raise ValueError(f"Model SHA-256 mismatch: {path}")


def run_case(name, case, seed, cases_path, model, args):
    prompt = (f"I will provide an architecture-related problem and the corresponding architecture decision.\n"
              f"Architecture Problem: {case['problem']}\n"
              f"Architecture Decision: {case['decision']}\n"
              "Please provide the design rationale of the architecture decision in light of the architecture problem.\n")
    start = datetime.datetime.now().astimezone()
    args.logs_dir.mkdir(exist_ok=True, parents=True)
    folder = args.logs_dir.resolve() / f"smoke-{name}-{start:%Y%m%d-%H%M%S-%f}"
    folder.mkdir()
    (folder / "prompt.txt").write_text(prompt, encoding="utf-8")
    cmd = [str(args.runtime.resolve()), "-m", str(model.resolve()), "-dev", args.device, "-ngl", str(args.gpu_layers),
           "-c", "8192", "-n", "1024", "--temp", "0.7", "--seed", str(seed),
           "--top-p", "1.0", "--top-k", "0", "--min-p", "0", "--repeat-penalty", "1",
           "-st", "--no-display-prompt", "--simple-io", "-sys", "", "--no-escape", "-p", prompt]

    execution_error = None
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=args.timeout)
        rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as error:
        rc, stdout, stderr = None, error.stdout or b"", error.stderr or b""
        execution_error = f"timed out after {args.timeout}s"
    except OSError as error:
        rc, stdout, stderr = None, b"", b""
        execution_error = str(error)

    (folder / "stdout.bin").write_bytes(stdout)
    (folder / "stderr.bin").write_bytes(stderr)
    answer, marker, trailing = stdout.strip().lower().rpartition(END_MARKER)
    complete = bool(answer.strip() and marker and not trailing)
    if execution_error:
        failure = execution_error
    elif rc != 0:
        failure = f"runtime returned {rc}"
    elif not complete:
        failure = "expected a nonempty answer ending with [end of text]"
    else:
        failure = None
    meta = {
        "case_id": case["id"], "model_name": name, "model_sha256": MODELS[name][0], "seed": seed,
        "started": start.isoformat(), "finished": datetime.datetime.now().astimezone().isoformat(),
        "cases_file": str(cases_path), "log_dir": str(folder), "command": cmd, "returncode": rc,
        "stdout_bytes": len(stdout), "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
        "stderr_bytes": len(stderr), "end_marker": complete, "failure": failure,
    }
    (folder / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def require_success(meta):
    if meta["failure"]:
        raise SystemExit(f"{meta['model_name']} {meta['case_id']} seed={meta['seed']}: "
                         f"{meta['failure']}; evidence retained at {meta['log_dir']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("case_index", type=int, nargs="?", default=0, help="zero-based position in the fixed cases")
    parser.add_argument("seed", type=int, nargs="?", default=SEEDS[0])
    parser.add_argument("--model-file", type=Path, help="reuse the verified GGUF from another directory")
    run_options(parser)
    args = parser.parse_args()
    model = args.model_file or ROOT / "env/models" / f"{args.model}.gguf"
    try:
        cases_path, cases = load_cases(args.cases)
        if not 0 <= args.case_index < len(cases):
            raise ValueError(f"Case index must be in 0..{len(cases) - 1}")
        if not args.runtime.is_file():
            raise ValueError(f"Runtime missing: {args.runtime}")
        verify_model(args.model, model)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    meta = run_case(args.model, cases[args.case_index], args.seed, cases_path, model, args)
    print(json.dumps(meta), flush=True)
    require_success(meta)


if __name__ == "__main__":
    main()
