#!/bin/bash
# Records the same settings twice (two new logs) and compares every GIF: the GIF Log maker should give the same
# pictures every run. Usage: tests/same_twice.sh [settings file]   (default settings/check_small.txt)
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SET="$(realpath "${1:-$HERE/settings/check_small.txt}")"
PY="${XTALK_PY:-$HOME/projects/xtalk_py}/.venv/bin/python"
cd "${XTALK_PY:-$HOME/projects/xtalk_py}" || exit 1
A=$("$PY" -I "$HERE/python/gif_log.py" "$SET" --new | sed -n 's/^new log //p')
B=$("$PY" -I "$HERE/python/gif_log.py" "$SET" --new | sed -n 's/^new log //p')
[ -n "$A" ] && [ -n "$B" ] || { echo "a run failed"; exit 1; }
same=0; diff=0
while read -r f; do
    if cmp -s "$A/$f" "$B/$f"; then same=$((same+1)); else diff=$((diff+1)); echo "DIFFERENT: $f"; fi
done < <(cd "$A" && find . -name '*.gif' | sort)
echo "$(basename "$A") vs $(basename "$B"): $same the same, $diff different"
[ "$same" -gt 0 ] && [ "$diff" -eq 0 ]
