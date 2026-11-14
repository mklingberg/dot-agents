#!/usr/bin/env bash
# Regression checks for md2adf.py. Run: bash agents/_systems/jira/fixtures/check.sh
set -u
d="$(cd "$(dirname "$0")" && pwd)"; c="$d/../md2adf.py"; fail=0
for f in sample link-parens spaced-rule; do
  python3 "$c" < "$d/$f.md" | diff -q - "$d/$f.adf.json" >/dev/null || { echo "FAIL fixture $f"; fail=1; }
done
[ "$(printf '' | python3 "$c")" = '{"type":"doc","version":1,"content":[]}' ] || { echo "FAIL empty"; fail=1; }
# must exit 1, empty stdout
for in in '|a|b|\n|-|-|\n' '[x](a b)\n' '[x](a\n' '[x]()\n' '[x](a(b)\n'; do
  out=$(printf "$in" | python3 "$c" 2>/dev/null); rc=$?
  [ $rc -eq 1 ] && [ -z "$out" ] || { echo "FAIL loud: $in (rc=$rc)"; fail=1; }
done
[ $fail -eq 0 ] && echo "ok"; exit $fail
