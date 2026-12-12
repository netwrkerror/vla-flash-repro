#!/usr/bin/env bash
# Run a command and preserve everything under logs/<UTC YYYYMMDD-HHMM>-<slug>/:
# command.txt, stdout.txt, stderr.txt, exit_code.txt, env.json. Paths are written repo-relative:
# repo root -> '.', anything outside it -> '<workspace>', agent temp folders -> '<scratch>'.
# Usage: tools/logrun.sh <slug> -- <command...>
# Never overwrites: if the folder exists, a -2, -3, ... suffix is added.
set -uo pipefail
slug="$1"; shift
[ "${1:-}" = "--" ] && shift
root="$(cd "$(dirname "$0")/.." && pwd)"
base="$root/logs/$(date -u +%Y%m%d-%H%M)-$slug"
dir="$base"; i=2
while [ -e "$dir" ]; do dir="$base-$i"; i=$((i + 1)); done
mkdir -p "$dir"
# Path normalisation (tools/pathnorm.py), then the username as a last resort.
redact() { python3 "$root/tools/pathnorm.py" --root "$root" | sed -e "s#$USER#<user>#g"; }
printf '%q ' "$@" | redact > "$dir/command.txt"; echo >> "$dir/command.txt"
export LOGRUN_DIR="$dir"
# No process substitution: macOS bash 3.2's `wait` does not wait for >(tee ...), so a short
# command could finish before its log files existed. stdout streams live; stderr is shown after.
"$@" 2> "$dir/stderr.raw" | tee "$dir/stdout.raw"
code=${PIPESTATUS[0]}
cat "$dir/stderr.raw" >&2
redact < "$dir/stdout.raw" > "$dir/stdout.txt"; redact < "$dir/stderr.raw" > "$dir/stderr.txt"
rm -f "$dir/stdout.raw" "$dir/stderr.raw"
echo "$code" > "$dir/exit_code.txt"
(cd "$root" && python3 -m harness.env_info --no-redact 2>/dev/null | redact > "$dir/env.json") || true
echo "[logrun] $dir exit=$code" >&2
exit "$code"
