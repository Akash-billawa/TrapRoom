# Stage 2 results: timeout verdict

Date: 2026-12-27
Image rebuilt after the edit: `traproom:v1` (COPY step ran again; `grep -c "def verdict" /opt/traproom.py` = 1).

## What changed

`prototype/traproom.py`:
- New `verdict(read, network, finished)` function with six outcomes.
- Command starts in a new process group (`start_new_session=True`). On timeout the whole group gets `SIGKILL` and is reaped, so no `strace` or `node` process stays alive.
- Report lines and the "Stopped after 60 seconds" line stay the same.

New harmless samples in `prototype/sample/`:
- `slow.js`: waits 90 seconds.
- `slow_decoy.js`: reads `$HOME/.env`, then waits 90 seconds.
- `slow_both.js`: reads `$HOME/.env`, tries 192.0.2.1 port 4444 (TEST-NET address), then waits 90 seconds.

## Commands

Build, inside `C:\TrapRoom\prototype`:

```
docker build --progress=plain -t traproom:v1 .
```

Run, for each sample (all safety flags kept):

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
  --memory 512m --pids-limit 200 \
  -v C:/TrapRoom/prototype/sample:/work:ro -w /work traproom:v1 \
  python3 /opt/traproom.py /work node <sample>.js
```

## Outputs

| sample | seconds | verdict |
|---|---|---|
| steal.js | 2 | HIGH RISK - opened decoy files and tried to connect out |
| clean.js | 1 | no bad behaviour seen (this does not mean safe) |
| slow.js | 61 | INCOMPLETE - time ran out, no sign seen |
| slow_decoy.js | 60 | REVIEW (incomplete run) - one sign seen, time ran out |
| slow_both.js | 62 | HIGH RISK (incomplete run) - two signs seen, time ran out |

No timed-out run said "no bad behaviour seen". After the runs: 0 containers left.

## Not verified at stage 2

- The 60 second limit is still a fixed value; no setting yet.
- npm script steps, JSON output, report page, and planned samples (stages 3 to 5).
- Nothing tests a timeout with several different signs in one category, such as two decoys.
