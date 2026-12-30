# 2. How it works

```
Project folder -> Copy inside container -> Plant decoys -> Run each step under strace
                                                              |
                          JSON report <- Verdict rules <- Read the trace
```

| Step | Input | Output |
|---|---|---|
| Copy | The project folder, mounted read-only at `/src` | A throwaway copy inside the container |
| Plant | A fresh home folder | `.env`, `~/.ssh/id_rsa`, `wallet.json`, all fake |
| Run | npm steps, or your command | One trace log per step |
| Parse | Trace logs | Events: file, network, program |
| Judge | The events, the exit codes, what was not traced | Verdict and JSON |

## Two modes

**Command mode:** `python3 /opt/traproom.py /work node steal.js` runs the
command you give, with `/work` as the working folder.

**npm mode:** `python3 /opt/traproom.py --npm /src` runs the steps below in
order, each one traced on its own, with one 60-second budget for the whole
run:

1. `npm run preinstall --if-present`
2. `npm install --ignore-scripts` (npm's own install, no scripts from packages)
   and then the project's own `scripts.install` once
3. `npm run postinstall --if-present`
4. `npm run prepare --if-present`
5. `npm run start --if-present`; if there is no `start` script but a
   `server.js` file, run `node server.js`

After the install step, TrapRoom also runs the `preinstall`, `install` and
`postinstall` scripts of each one-level `file:` dependency and traces them.

`npm` runs offline (`--offline` and `NPM_CONFIG_OFFLINE`). The container has no
network at all, so npm cannot fetch anything.

## Verdict rules

| What was seen | Verdict |
|---|---|
| Decoy opened **and** connection tried, run finished clean | `HIGH RISK` |
| Only one of the two, run finished clean | `REVIEW` |
| Neither, run finished clean and the project code ran | `no bad behaviour seen` |
| Two signs, but the run stopped early | `HIGH RISK (incomplete run)` |
| One sign, run stopped early | `REVIEW (incomplete run)` |
| No sign, run stopped early or a step failed or part was not traced | `INCOMPLETE` with the reason |

"Run stopped early" means one of these:

- the 60 seconds ran out;
- a step exited with a non-zero code;
- in command mode, the command exited with a non-zero code;
- no project script ran at all;
- a nested `file:` dependency or a local tarball dependency was not traced.

Seeing both signs does **not** prove a file was sent. With the network off,
TrapRoom shows what the code *tried* to do.

## The JSON report

`traproom.py` prints exactly one JSON object on stdout. Keys:

| Key | Meaning |
|---|---|
| `tool`, `mode`, `target` | Name, `command` or `npm`, the folder |
| `verdict` | The sentence to show |
| `incomplete` | `true` when the run is not a full run |
| `failed_steps` | `[{"step", "exit"}]` for each failed step |
| `steps_run` | The steps that were started |
| `duration_seconds` | Wall time of the whole run |
| `events` | `time`, `step`, `type` (`file`/`network`/`program`), `target`, and `source` for programs |
| `sample_output` | `stdout` and `stderr` of the sample, cut at 4000 characters each |
| `untraced` | Parts of the run that were not watched |
| `limitations` | Fixed list of what this run cannot show |

Events are de-duplicated per `(type, step, target, source)` and sorted by the
time strace gave them. That keeps the true order.

A program event has `source` `npm` (the npm, node and sh programs that npm or
TrapRoom start) or `project` (the project's own scripts). The page counts only
the project's.
