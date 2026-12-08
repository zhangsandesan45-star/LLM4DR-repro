"""Fetch and verify pinned official llama.cpp Vulkan Windows build."""
import concurrent.futures
import hashlib
import urllib.request
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / 'env' / 'llama-b12844-vulkan.zip'
SIZE = 39399634
SHA = 'd8d16d9d2ab25972aaf0f5d71303b85e834ed3f5065c0bf62a9f546ff3102285'
CHUNK = 1048576
BASE = 'https://api.github.com/repos/ggml-org/llama.cpp/releases/assets/807921604'

def fetch(i):
    lo = i * CHUNK
    hi = min(SIZE - 1, lo + CHUNK - 1)
    req = urllib.request.Request(BASE + '?segment=' + str(i), headers={
        'User-Agent': 'LLM4DR-repro', 'Accept': 'application/octet-stream',
        'Range': f'bytes={lo}-{hi}'})
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = resp.read()
        if resp.status != 206 or resp.headers.get('Content-Range') != f'bytes {lo}-{hi}/{SIZE}' or len(data) != hi-lo+1:
            raise RuntimeError(f'Invalid segment {i}')
        return i, data

if DEST.exists():
    raise SystemExit('Destination exists; do not overwrite.')
count = (SIZE + CHUNK - 1) // CHUNK
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    parts = dict(pool.map(fetch, range(count)))
data = b''.join(parts[i] for i in range(count))
digest = hashlib.sha256(data).hexdigest()
if len(data) != SIZE or digest != SHA:
    raise SystemExit(f'Integrity failure: size={len(data)}, sha256={digest}')
DEST.parent.mkdir(exist_ok=True)
with DEST.open('xb') as f:
    f.write(data)
print('Verified', DEST, 'sha256', digest, flush=True)
