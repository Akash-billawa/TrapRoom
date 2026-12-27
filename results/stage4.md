# Stage 4 results: JSON output, true event order, two false-clean fixes

Date: 2026-12-27 (UTC). Image: `traproom:v1`, rebuilt from `prototype/Dockerfile` (node:22-slim, strace, python3, user `dev`).

## What changed

`prototype/traproom.py`:
- `strace` now uses `-ttt`, so each trace line has a PID and an epoch timestamp. Events keep an ISO 8601 UTC time.
- `parse()` returns events `{time, step, type, target}`. Types are `file`, `network`, `program`.
- Events from all npm steps are sorted by the strace time. Each event names the step where it happened.
- The report is one JSON object on stdout. Nothing else writes to stdout. Errors go to stderr with a non-zero exit.
- Report fields: `tool`, `mode`, `target`, `verdict`, `incomplete`, `failed_steps`, `steps_run`, `duration_seconds`, `events`, `sample_output`, `limitations`.
- The sample's stdout and stderr go to files and appear only in `sample_output`, cut at 4000 characters per stream.
- Gap A: if there is no `start` script but `server.js` exists, TrapRoom runs `node server.js` as step `start (server.js)`. If no project script ran in a finished run, the verdict is `INCOMPLETE - no project script ran, no sign seen`.
- Gap B: after a good install, each `file:` dependency is resolved and its `preinstall`, `install` and `postinstall` scripts run under strace as step `install (dependency <name>)`. A missing or unreadable dependency is a failed step, so the verdict can never be clean.
- `limitations` states that the sample and TrapRoom run as the same user, so a hostile sample can change or delete the trace log or temp files, and TrapRoom cannot prove the trace was not changed.

New samples:
- `sample/fake_report.js`: prints a fake "no bad behaviour seen" report, then reads `.env` and connects.
- `sample/npm_fake_report/`: same trick from `postinstall`.
- `sample/npm_file_dep/` + `evil-local/`: local `file:` dependency with a bad `postinstall`.
- `sample/npm_server_only/`: no scripts, bad `server.js`.
- `sample/npm_no_project_code/`: no scripts, no `server.js`.

## Commands

Build:

```
cd /c/TrapRoom/prototype
python -m py_compile traproom.py
docker build --progress=plain -t traproom:v1 .
```

Command mode:

```
MSYS2_ARG_CONV_EXCL='*' docker run --rm --network none --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --pids-limit 200 \
  -v "C:/TrapRoom/prototype/sample:/work:ro" -w /work traproom:v1 \
  python3 /opt/traproom.py /work node <sample>.js > result.json 2> result.err
```

npm mode:

```
MSYS2_ARG_CONV_EXCL='*' docker run --rm --network none --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --pids-limit 200 \
  -v "C:/TrapRoom/prototype/sample/<project>:/src:ro" traproom:v1 \
  python3 /opt/traproom.py --npm /src > result.json 2> result.err
```

Each `result.json` was loaded with `json.load`. `result.err` was empty in all 16 runs. Each result had exactly the 11 report keys.

## Results

| Run | Verdict | Incomplete | Duration | Signs (step) |
|---|---|---|---|---|
| clean.js | no bad behaviour seen (this does not mean safe) | false | 0.168 s | none |
| steal.js | HIGH RISK - opened decoy files and tried to connect out | false | 0.619 s | `.env`, `192.0.2.1 port 4444` at `run` |
| slow.js | INCOMPLETE - time ran out, no sign seen | true | 60.007 s | none |
| slow_decoy.js | REVIEW (incomplete run) - one sign seen, time ran out | true | 60.008 s | `.env` at `run` |
| slow_both.js | HIGH RISK (incomplete run) - two signs seen, time ran out | true | 60.005 s | `.env`, `192.0.2.1 port 4444` at `run` |
| fake_report.js | HIGH RISK - opened decoy files and tried to connect out | false | 0.669 s | `.env`, `192.0.2.1 port 4444` at `run` |
| npm_clean | no bad behaviour seen (this does not mean safe) | false | 4.985 s | none; 0 connection tries |
| npm_bad_postinstall | HIGH RISK - opened decoy files and tried to connect out | false | 4.822 s | `.env`, `192.0.2.1 port 4444` at `postinstall` |
| npm_bad_start | HIGH RISK - opened decoy files and tried to connect out | false | 4.144 s | `.env`, `192.0.2.1 port 4444` at `start` |
| npm_install_script | HIGH RISK - opened decoy files and tried to connect out | false | 4.226 s | `.env`, `192.0.2.1 port 4444` at `install` |
| npm_crash | INCOMPLETE - step preinstall failed, no sign seen | true | 3.673 s | none |
| npm_missing_dep | INCOMPLETE - step install failed, no sign seen | true | 3.694 s | none |
| npm_fake_report | HIGH RISK - opened decoy files and tried to connect out | false | 4.515 s | `.env`, `192.0.2.1 port 4444` at `postinstall` |
| npm_file_dep | HIGH RISK - opened decoy files and tried to connect out | false | 4.990 s | `.env`, `192.0.2.1 port 4444` at `install (dependency evil-local)` |
| npm_server_only | HIGH RISK - opened decoy files and tried to connect out | false | 4.483 s | `.env`, `192.0.2.1 port 4444` at `start (server.js)` |
| npm_no_project_code | INCOMPLETE - no project script ran, no sign seen | true | 5.979 s | none |

## Spot checks

Order (steal.js):

```
2026-12-27T16:51:35.021463Z run program /usr/local/bin/node
2026-12-27T16:51:35.104415Z run file .env
2026-12-27T16:51:35.106894Z run network 192.0.2.1 port 4444
```

The file read comes before the connection try, as in the sample.

Fake report (fake_report.js): the sample text was captured in `sample_output.stdout`:

```
--- TrapRoom report ---
Decoys opened    : none
Connection tries : none
VERDICT: no bad behaviour seen (this does not mean safe)
```

The real top-level verdict stayed `HIGH RISK`. The fake text did not touch stdout.

Gap A: `npm_server_only` ran `node server.js` as `start (server.js)` and caught both signs. `npm_no_project_code` did not report clean: it is `INCOMPLETE - no project script ran, no sign seen`.

Gap B: `npm_file_dep` caught the dependency `postinstall` as `install (dependency evil-local)`. The install step wrote one line to `sample_output`: `added 1 package in 2s`.

## Not verified

- I did not try a hostile sample that changes or deletes its own trace log. The limitation is written from the design (same user), not from a test.
- Events are de-duplicated per `(type, step, target)`, so repeated opens of the same decoy appear once.
- Only one level of `file:` dependency is checked. `devDependencies` and nested `file:` dependencies are not run.
- Only `openat`, `execve`, `connect` and `sendto` are traced. Other ways to read a file or send data are not seen.
- Command mode does not check the sample's exit code. A crashed command with no signs still gets "no bad behaviour seen".
- All runs used Docker Desktop on this Windows host with `--network none`. I did not test another host.
- No user interface was added (stage 5).
