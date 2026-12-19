#!/usr/bin/env bash
# Fails if any Linux-side file in the working tree has CRLF line endings.
# Run on Windows too: there git's autocrlf would add CRLF if .gitattributes stopped working.
set -euo pipefail

bad=0
while IFS= read -r -d '' f; do
  if grep -q $'\r' "$f"; then
    echo "CRLF found: $f"
    bad=1
  fi
done < <(git ls-files -z -- '*.sh' '*.py' '*.launch.py' '*CMakeLists.txt' '*package.xml')

if [ "$bad" -ne 0 ]; then
  echo "Fix: run 'git add --renormalize .' and commit (see .gitattributes)."
  exit 1
fi
echo "All .sh/.py/CMakeLists.txt/package.xml files use LF."
