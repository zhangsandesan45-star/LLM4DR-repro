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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("case_index", type=int, nargs="?", default=0, help="zero-based position in the fixed cases")
    parser.add_argument("seed", type=int, nargs="?", default=20261129)
    parser.add_argument("--cases", type=Path, help="override the case file")
    parser.add_argument("--model-file", type=Path, help="reuse the verified GGUF from another directory")
    parser.add_argument("--runtime", type=Path, help="path to llama-completion.exe in its extracted runtime directory")
    parser.add_argument("--logs-dir", type=Path, default=ROOT / "logs")
    parser.add_argument("--device", default="Vulkan1")
    parser.add_argument("--gpu-layers", type=int, default=99)
    parser.add_argument("--timeout", type=int, default=1800, help="seconds")
    args = parser.parse_args()
    packed_cases = ROOT / "frozen_evidence" / "cases.jsonl"
    cases_path = (args.cases or (packed_cases if packed_cases.is_file() else ROOT / "cases.jsonl")).resolve()
    if not cases_path.is_file():
        parser.error(f"Case file missing: {cases_path}")
    cases = cases_path.read_text(encoding="utf-8").splitlines()
    if not 0 <= args.case_index < len(cases):
        parser.error(f"Case index must be in 0..{len(cases)-1}")
    case = json.loads(cases[args.case_index])
    model = (args.model_file or ROOT / "env" / "models" / (args.model + ".gguf")).resolve()
    exe = (args.runtime or ROOT / "env" / "llama-b12844-vulkan" / "llama-completion.exe").resolve()
    if not exe.is_file():
        parser.error(f"Runtime missing: {exe}")
    sha, size = MODELS[args.model]
    if not model.is_file() or model.stat().st_size != size:
        parser.error(f"Model missing or wrong size: {model}")
    with model.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != sha:
            parser.error(f"Model SHA-256 mismatch: {model}")

    prompt = (f"I will provide an architecture-related problem and the corresponding architecture decision.\n"
              f"Architecture Problem: {case['problem']}\n"
              f"Architecture Decision: {case['decision']}\n"
              "Please provide the design rationale of the architecture decision in light of the architecture problem.\n")
    start = datetime.datetime.now().astimezone()
    folder = args.logs_dir.resolve() / f"smoke-{args.model}-{start:%Y%m%d-%H%M%S-%f}"
    folder.mkdir(parents=True)
    (folder / "prompt.txt").write_text(prompt, encoding="utf-8")
    cmd = [str(exe), "-m", str(model), "-dev", args.device, "-ngl", str(args.gpu_layers),
           "-c", "8192", "-n", "1024", "--temp", "0.7", "--seed", str(args.seed),
           "--top-p", "1.0", "--top-k", "0", "--min-p", "0", "--repeat-penalty", "1",
           "-st", "--no-display-prompt", "--simple-io", "-sys", "", "--no-escape", "-p", prompt]
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=args.timeout)
        rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as error:
        rc, stdout, stderr = None, error.stdout or b"", error.stderr or b""
    except OSError as error:
        rc, stdout, stderr = None, b"", str(error).encode("utf-8")
    (folder / "stdout.bin").write_bytes(stdout)
    (folder / "stderr.bin").write_bytes(stderr)
    meta = {
        "case_id": case["id"], "model_name": args.model, "model_sha256": sha, "seed": args.seed,
        "started": start.isoformat(), "finished": datetime.datetime.now().astimezone().isoformat(),
        "cases_file": str(cases_path), "log_dir": str(folder), "command": cmd, "returncode": rc,
        "stdout_bytes": len(stdout), "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
        "stderr_bytes": len(stderr), "end_marker": b"[end of text]" in stdout.lower(),
    }
    (folder / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    if rc != 0 or not stdout.strip():
        raise SystemExit(f"Smoke failed or produced empty output; inspect {folder}")


if __name__ == "__main__":
    main()
