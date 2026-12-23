from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
payload=json.loads((root/'manifest.json').read_text(encoding="utf-8-sig"))
for s,h in payload.items():
    p=root/s
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h,s
print(len(payload),'files verified')
