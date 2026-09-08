from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parent
entries=json.loads((r/'file_manifest.json').read_text())
for x in entries:
 p=r/x['file']
 assert p.stat().st_size==x['bytes'],x['file']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],x['file']
print(f"PASS: {len(entries)} payload files")
