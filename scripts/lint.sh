#!/usr/bin/env bash
# Validate a rendered KrakenD config against the public KrakenD 3.0 JSON schema (no license needed).
# Behind a TLS-inspecting proxy, set EXTRA_CA_FILE to a PEM bundle that includes the proxy root.
set -euo pipefail
cd "$(dirname "$0")/.."
CFG=${1:-.rendered/krakend.rendered.json}
CA_ARGS=()
if [ -n "${EXTRA_CA_FILE:-}" ]; then CA_ARGS=(-v "$EXTRA_CA_FILE:/ca.crt:ro" -e SSL_CERT_FILE=/ca.crt -e PIP_CERT=/ca.crt); fi
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp "${CA_ARGS[@]}" -v "$PWD:/w:ro" -w /w python:3.12-alpine sh -c "
  pip install --quiet --disable-pip-version-check --target /tmp/py jsonschema >/dev/null &&
  PYTHONPATH=/tmp/py python scripts/lint.py $CFG"
