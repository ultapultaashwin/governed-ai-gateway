"""Validate a rendered KrakenD config against the public KrakenD 3.0 JSON schema.

Uses the schema's own draft validator; the schema itself is trusted as published by KrakenD.
"""
import json
import sys
import urllib.request

import jsonschema

SCHEMA = "https://www.krakend.io/schema/v3.0/krakend.json"
cfg = json.load(open(sys.argv[1]))
with urllib.request.urlopen(SCHEMA, timeout=30) as r:
    schema = json.load(r)
cls = jsonschema.validators.validator_for(schema)
errors = sorted(cls(schema).iter_errors(cfg), key=lambda e: list(e.absolute_path))
for e in errors[:20]:
    print(f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message[:200]}")
print(f"{sys.argv[1]}: {'valid' if not errors else f'{len(errors)} schema error(s)'} against {SCHEMA}")
sys.exit(1 if errors else 0)
