"""Download pinned Ollama model blobs in resumable, checked HTTP ranges."""
import concurrent.futures
import hashlib
import os
import sys
import time
import urllib.request
from pathlib import Path

MODELS = {
    'mistral': ('mistral', 'a62468bbef4a991a59c574c04f424c0c2241f33b68b5119403b86935b41977ea', 4369375808),
    'llama3': ('llama3', '8d2bf4416eb1ffa998c6453fbe70300fe3832fbd0a8c913740923c11118cb13d', 4920733984),
}
name = sys.argv[1]
repo, sha, size = MODELS[name]
root = Path(__file__).resolve().parents[1] / 'env' / 'models'
parts = root / (name + '-parts')
parts.mkdir(parents=True, exist_ok=True)
target = root / (name + '.gguf')
chunk = 8 * 1024 * 1024
count = (size + chunk - 1) // chunk
url = f'https://registry.ollama.ai/v2/library/{repo}/blobs/sha256:{sha}'

def get(i):
    lo, hi = i * chunk, min(size - 1, (i + 1) * chunk - 1)
    path = parts / f'{i:05d}.part'
    if path.exists() and path.stat().st_size == hi-lo+1:
        return i
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={lo}-{hi}', 'User-Agent': 'LLM4DR-repro'})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
                if r.status != 206 or r.headers.get('Content-Range') != f'bytes {lo}-{hi}/{size}' or len(data) != hi-lo+1:
                    raise ValueError(f'invalid response segment {i}')
            tmp = path.with_suffix('.tmp')
            tmp.write_bytes(data)
            os.replace(tmp, path)
            return i
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

if target.exists():
    raise SystemExit('Final model already exists; inspect before proceeding.')
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    for n, _ in enumerate(pool.map(get, range(count)), 1):
        if n % 10 == 0 or n == count:
            print(f'{name}: {n}/{count} segments', flush=True)
temporary = target.with_suffix('.gguf.part')
if temporary.exists():
    raise SystemExit('Assembly partial exists; inspect before retrying.')
h = hashlib.sha256()
with temporary.open('xb') as out:
    for i in range(count):
        data = (parts / f'{i:05d}.part').read_bytes()
        out.write(data)
        h.update(data)
if temporary.stat().st_size != size or h.hexdigest() != sha:
    raise SystemExit('Model integrity verification failed; files retained.')
os.replace(temporary, target)
print('Verified', name, size, sha, flush=True)
