"""Export selected original cases, preserving problem, decision and reference."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('workbook', nargs='?', type=Path, default=Path(r'D:\down\LLM4DR\Collected_Data.xlsx'))
parser.add_argument('--output', type=Path, default=ROOT / 'cases.jsonl')
args = parser.parse_args()
source = args.workbook
expected = '281bd6673b20e29fca39d19ead8a6f1442a0666fb96c4f41104f690594e0defd'
if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
    raise SystemExit('Unexpected input hash.')
with (ROOT / 'sample_24.csv').open(encoding='utf-8-sig', newline='') as f:
    sample = list(csv.DictReader(f))
sheet = openpyxl.load_workbook(source, read_only=True, data_only=True).active
source_rows = list(sheet.iter_rows(values_only=True))
cases = []
for item in sample:
    row = source_rows[int(item['excel_row'])-1]
    if row[0] != item['id'] or row[1] != item['url']:
        raise SystemExit(f"Source mismatch: {item['id']}")
    cases.append({'id': row[0], 'source': item['source'], 'url': row[1],
                  'problem': row[3], 'decision': row[4], 'expert_rationale': row[6]})
if len(cases) != 24 or len({r['id'] for r in cases}) != 24:
    raise SystemExit('Invalid sample.')
dest = args.output
if dest.exists():
    raise SystemExit('Case file exists; inspect before overwrite.')
with dest.open('x', encoding='utf-8') as out:
    for record in cases:
        out.write(json.dumps(record, ensure_ascii=False) + '\n')
print('Prepared', len(cases), 'cases.')
