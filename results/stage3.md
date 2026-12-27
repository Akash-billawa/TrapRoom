# Stage 3 results: npm script steps

Date: 2026-12-27
Image: `traproom:v1`, rebuilt after the edit (COPY step ran again). npm inside: 10.9.9.

## What changed

`prototype/traproom.py`:
- New npm mode: `python3 /opt/traproom.py --npm /src`.
- The mounted source is read-only. It is copied to a writable temp folder inside the container.
- Steps run in order in that copy: preinstall, install, postinstall, prepare, start.
- npm runs with `--offline --no-audit --no-fund --no-update-notifier --no-progress` and
  `NPM_CONFIG_OFFLINE/AUDIT/FUND/UPDATE_NOTIFIER/PROGRESS` plus `CI=1`.
- Each step has its own trace file, so each sign names its step.
- One 60 second limit covers the whole run. A step gets only the time that is left.
- `connect` and `sendto` stay in the trace, so sample connections are still seen.
- The install step installs dependencies with `--ignore-scripts`. If package.json declares its
  own `install` script, that script runs once, traced, as part of the install step.
- A failed step or a missing package can never end with "no bad behaviour seen".

New harmless samples in `prototype/sample/`: `npm_clean`, `npm_bad_postinstall`,
`npm_bad_start`, `npm_install_script`, `npm_crash`, `npm_missing_dep`.

## Commands

```
docker build --progress=plain -t traproom:v1 .          # in C:\TrapRoom\prototype

docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
  --memory 512m --pids-limit 200 \
  -v C:/TrapRoom/prototype/sample/<project>:/src:ro \
  traproom:v1 python3 /opt/traproom.py --npm /src
```

## Outputs

| sample | seconds | Steps failed | signs | verdict |
|---|---|---|---|---|
| npm_clean | 5 | none | none, 0 connection tries | no bad behaviour seen (this does not mean safe) |
| npm_bad_postinstall | 5 | none | `.env` at postinstall, 192.0.2.1:4444 at postinstall | HIGH RISK - opened decoy files and tried to connect out |
| npm_bad_start | 5 | none | `.env` at start, 192.0.2.1:4444 at start | HIGH RISK - opened decoy files and tried to connect out |
| npm_install_script | 5 | none | `.env` at install, 192.0.2.1:4444 at install | HIGH RISK - opened decoy files and tried to connect out |
| npm_crash | 4 | `preinstall` (exit 1) | none | INCOMPLETE - step preinstall failed, no sign seen |
| npm_missing_dep | 6 | `install` (exit 1) | none | INCOMPLETE - step install failed, no sign seen |

First try failed the check: `npm run install` ran the whole install lifecycle, so a bad postinstall
was also reported at `install` and preinstall ran twice. Fix: the install step installs
dependencies with `--ignore-scripts`. Also fixed: a sample's own `install` script is no longer
skipped; it runs once and is traced.

## Retest of earlier samples (same image)

| sample | seconds | verdict |
|---|---|---|
| steal.js | 1 | HIGH RISK - opened decoy files and tried to connect out |
| clean.js | 1 | no bad behaviour seen (this does not mean safe) |
| slow.js | 60 | INCOMPLETE - time ran out, no sign seen |
| slow_decoy.js | 60 | REVIEW (incomplete run) - one sign seen, time ran out |
| slow_both.js | 61 | HIGH RISK (incomplete run) - two signs seen, time ran out |

No containers were left after the runs.

## Not verified at stage 3

- A real dependency install is impossible without network, so a project with packages always
  ends as INCOMPLETE. That is by design, and it is tested with `npm_missing_dep`.
- Scripts run by `sh -c` do not get npm's own lifecycle variables (`npm_lifecycle_event` and
  others). Only the sample's own `install` script uses `sh -c`; it gets PATH with
  `node_modules/.bin` plus the sandboxed env.
- `npm run start --if-present` skips npm's built-in default start (`node server.js`) when the
  project has no start script.
- Known trace blind spots stay: environment variables, file links, folder listing, sandbox checks.
- Install scripts that unpack a native binary or a package from a local tarball are not tested.
