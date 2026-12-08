"""Run 24 cases per model three times; stop on the first failed invocation."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for model in ('mistral', 'llama3'):
    for case in range(24):
        for repeat in range(3):
            cmd = [sys.executable, str(root / 'scripts' / 'smoke.py'), model,
                   str(case), str(20261129 + repeat)]
            result = subprocess.run(cmd, cwd=root, stdout=subprocess.DEVNULL)
            if result.returncode:
                raise SystemExit(f'FAILED model={model}, case={case}, repeat={repeat}, rc={result.returncode}')
        print(f'{model}: {case + 1}/24 cases finished', flush=True)
print('Batch completed; outputs and logs require audit.', flush=True)
