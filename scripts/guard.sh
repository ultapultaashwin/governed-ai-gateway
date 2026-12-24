#!/usr/bin/env bash
# Refuse to commit or publish anything that looks like a license, a private key or a live token.
# Runs as a git pre-commit hook (make hooks) and in CI. Exit 1 on any finding.
set -euo pipefail
cd "$(dirname "$0")/.."

# Patterns are split so this file does not match itself.
P_CERT="BEGIN ""CERTIFICATE"
P_KEY="PRIVATE ""KEY"
P_LIC="KrakenD ""Enterprise\""
P_JWT="eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"

files=$( { git ls-files; git diff --cached --name-only --diff-filter=AM 2>/dev/null; } | sort -u )
status=0
for f in $files; do
  [ -f "$f" ] || continue
  case "$(basename "$f")" in
    LICENSE|*.license|*.pem|*.key) echo "guard: $f must not be tracked"; status=1; continue ;;
  esac
  if grep -I -q -E "$P_CERT|$P_KEY|$P_LIC|$P_JWT" "$f"; then
    echo "guard: $f contains a certificate, private key, license marker or JWT"; status=1
  fi
done
[ $status -eq 0 ] && echo "guard: clean ($(echo "$files" | wc -l | tr -d ' ') files checked)"
exit $status
