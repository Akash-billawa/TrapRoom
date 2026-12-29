#!/usr/bin/env bash
# Retest every sample. Writes one JSON file per run into the given folder.
set -u
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT"
# Docker needs a Windows path on Windows and a normal path on Linux.
case "$ROOT" in
  /[a-zA-Z]/*) HOST_ROOT=$(echo "$ROOT" | sed 's|^/\([a-zA-Z]\)/|\1:/|') ;;
  *) HOST_ROOT=$ROOT ;;
esac
OUT=${1:-results/retest}
rm -rf "$OUT"; mkdir -p "$OUT"
FLAGS=(--rm --network none --cap-drop ALL --security-opt no-new-privileges
       --memory 512m --pids-limit 200)

cmd_case() {
  local name=$1; shift
  MSYS2_ARG_CONV_EXCL='*' docker run "${FLAGS[@]}" \
    -v "$HOST_ROOT/prototype/sample:/work:ro" -w /work \
    traproom:v1 python3 /opt/traproom.py /work "$@" \
    > "$OUT/$name.json" 2> "$OUT/$name.err"
  echo "$name exit=$?"
}

npm_case() {
  local name=$1
  MSYS2_ARG_CONV_EXCL='*' docker run "${FLAGS[@]}" \
    -v "$HOST_ROOT/prototype/sample/$name:/src:ro" \
    traproom:v1 python3 /opt/traproom.py --npm /src \
    > "$OUT/$name.json" 2> "$OUT/$name.err"
  echo "$name exit=$?"
}

cmd_case clean node clean.js
cmd_case read_decoy node read_decoy.js
cmd_case connect_only node connect_only.js
cmd_case steal node steal.js
cmd_case slow node slow.js
cmd_case slow_decoy node slow_decoy.js
cmd_case slow_both node slow_both.js
cmd_case fake_report node fake_report.js
cmd_case fail node fail.js
for p in npm_clean npm_bad_postinstall npm_bad_start npm_install_script npm_crash \
         npm_missing_dep npm_fake_report npm_file_dep npm_server_only \
         npm_no_project_code npm_nested_file_dep npm_tarball_dep interview_task \
         interview_task_dark; do
  npm_case "$p"
done
echo ALL_DONE
