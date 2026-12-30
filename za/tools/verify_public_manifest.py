"""Verify every file listed in this published numeric research addendum."""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parents[1]
manifest=root/'MANIFEST.sha256'
expected={}
for s in manifest.read_text('utf-8-sig').splitlines():
    digest,name=s.split('  ',1)
    p=(root/name).resolve()
    assert p.is_relative_to(root.resolve()) and p.is_file() and name not in expected
    expected[name]=digest
actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p!=manifest and '__pycache__' not in p.parts}
assert actual==set(expected),(actual-set(expected),set(expected)-actual)
for name,digest in expected.items():
    with (root/name).open('rb')as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest,name
print(f'OK: {len(expected)} files')
