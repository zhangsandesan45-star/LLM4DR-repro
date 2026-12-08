"""Check the delivered archive and run matrix without model files or network."""
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime
from itertools import product

from smoke import END_MARKER, MODELS, ROOT, SEEDS


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_package():
    files = json.loads((ROOT / "PACKAGE_SHA256.json").read_text(encoding="utf-8"))
    for name, record in files.items():
        path = (ROOT / name).resolve()
        require(path.is_relative_to(ROOT), f"Invalid manifest path: {name}")
        data = path.read_bytes()
        require(len(data) == record["bytes"] and file_digest(data) == record["sha256"],
                f"Package integrity mismatch: {name}")
    print(f"Package manifest: {len(files)} files verified.")


def verify_run(folder, case_id, model, seed):
    meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    require((meta["case_id"], meta["model"], meta["seed"]) == (case_id, model, seed),
            f"Run identity mismatch: {folder}")
    require(meta["model_sha256"] == MODELS[model][0], f"Model hash mismatch: {folder}")
    require(meta["returncode"] == 0, f"Failed runtime exit: {folder}")
    started, finished = map(datetime.fromisoformat, (meta["started"], meta["finished"]))
    require(started.utcoffset() is not None and finished >= started, f"Invalid timestamps: {folder}")
    argv = meta["runtime_arguments"]
    require("--seed" in argv and argv[argv.index("--seed") + 1] == str(seed),
            f"Command seed mismatch: {folder}")
    for file in ("prompt.txt", "stdout.txt", "stderr.txt"):
        data = (folder / file).read_bytes()
        record = meta["files"][file]
        require((len(data), file_digest(data)) == (record["bytes"], record["sha256"]),
                f"Native file integrity mismatch: {folder / file}")
    stdout = (folder / "stdout.txt").read_bytes().strip().lower()
    require(stdout.endswith(END_MARKER) and stdout[:-len(END_MARKER)].strip(),
            f"Missing answer or terminal completion marker: {folder}")
    return meta


def verify_matrix():
    sample = read_csv(ROOT / "sample_24.csv")
    mix = Counter(row["source"] for row in sample)
    require(mix == {"#SO": 12, "#Issue": 6, "#Discussion": 6}, f"Unexpected sample mix: {mix}")
    require(len({row["id"] for row in sample}) == len(sample), "Duplicate sample IDs")
    rows = read_csv(ROOT / "evidence/runs.csv")
    def key(row):
        return int(row["question"]), row["model"], int(row["seed"])

    expected = set(product(range(1, len(sample) + 1), MODELS, SEEDS))
    require(len(rows) == len(expected) and {key(row) for row in rows} == expected,
            "Missing, duplicate, or unexpected question/model/seed combinations")
    archive_hashes = {}
    for row in rows:
        question, name, seed = key(row)
        entry = sample[question - 1]
        relative = f"runs/Q{question:02}/{name}/{seed}"
        require(row["folder"] == relative and (row["case_id"], row["source"]) == (entry["id"], entry["source"]),
                f"Index mismatch: {relative}")
        meta = verify_run(ROOT / "evidence" / relative, entry["id"], name, seed)
        stdout = meta["files"]["stdout.txt"]
        require((row["started"], row["finished"], int(row["stdout_bytes"]), row["stdout_sha256"]) ==
                (meta["started"], meta["finished"], stdout["bytes"], stdout["sha256"]),
                f"Index differs from run metadata: {relative}")
        archive_hashes[question, name, seed] = stdout["sha256"]
    print(f"Historical runs: {len(rows)} verified. Sources: SO {mix['#SO']}, issue {mix['#Issue']}, "
          f"discussion {mix['#Discussion']}. Completion markers: {len(rows)}/{len(rows)}.")

    provenance = json.loads((ROOT / "evidence/provenance.json").read_text(encoding="utf-8"))
    replay = json.loads((ROOT / "evidence/replay/verification.json").read_text(encoding="utf-8"))
    require(replay["clean_dir"] and replay["cases_sha256"] == provenance["cases_sha256"],
            "Replay input differs from the frozen case file")
    replay_by_model = {run["model_name"]: run for run in replay["runs"]}
    require(len(replay["runs"]) == len(MODELS) and set(replay_by_model) == set(MODELS),
            "Replay model coverage mismatch")
    for name in MODELS:
        seed = SEEDS[0]
        meta = verify_run(ROOT / "evidence" / "replay" / name, sample[0]["id"], name, seed)
        replay_row = replay_by_model[name]
        require(all(replay_row[key] == meta[key] for key in ("case_id", "seed", "started", "finished")),
                f"Replay metadata mismatch: {name}")
        digest = meta["files"]["stdout.txt"]["sha256"]
        require(digest == replay_row["stdout_sha256"], f"Replay output hash mismatch: {name}")
        matches = digest == archive_hashes[1, name, seed]
        outcome = "MATCH" if matches else "DIFFERS"
        print(f"Clean-folder replay Q01 {name}: {outcome} vs. historical seed {seed}.")


def main():
    try:
        verify_package()
        verify_matrix()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Verification failed: {error}") from error


if __name__ == "__main__":
    main()
