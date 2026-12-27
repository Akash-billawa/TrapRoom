# Stage 6: results table

Date: 2026-12-27. Image `traproom:v1` rebuilt with `--no-cache` before the runs.

## A. A local tarball dependency is INCOMPLETE

- `prototype/traproom.py`: `run_file_deps()` now looks at every local dependency
  (`file:`, `./`, `../`, an absolute path), not only `file:` folders.
- When the path is not a folder (for example a tarball), its install scripts
  cannot be traced. The run is INCOMPLETE, and the reason goes into `untraced`.
- New sample: `prototype/sample/npm_tarball_dep/` with a real npm tarball
  (`evil-tarball-1.0.0.tgz`, built by `make_tarball.py`) that has a bad
  postinstall.

Real output:

```
"verdict": "VERDICT: INCOMPLETE - not all run: local dependency evil-tarball
(file:./evil-tarball-1.0.0.tgz) is not a folder, so its install scripts are not traced
(for example a tarball), no sign seen"
"untraced": ["local dependency evil-tarball (file:./evil-tarball-1.0.0.tgz) is not a
folder, so its install scripts are not traced (for example a tarball)"]
```

The sample stdout had `added 1 package in 3s`, so npm did install the tarball.
The postinstall never ran under the trace, so the run is INCOMPLETE.

## B. The page only runs folders inside the sample folder

- `ui/app.py`: `bad_path_reason()` also refuses any folder that is not inside
  `C:\TrapRoom\prototype\sample`.
- Test output:

```
PASS refuse home .ssh: C:\Users\Akash\.ssh -> Refused: pick a folder inside C:\TrapRoom\prototype\sample. | INCOMPLETE ...
PASS refuse outside sample: C:\TrapRoom\ui -> Refused: pick a folder inside C:\TrapRoom\prototype\sample. | INCOMPLETE ...
```

## Programs split into npm's own and the project's

- Each program event now has `source`: `npm` (the npm/node/sh chain that npm or
  TrapRoom start) or `project`.
- The page counts "Project programs" and hides npm's own programs from the
  timeline. A tick box shows them.
- `npm_clean`: 4 project programs (one node run per script), 15 npm programs.
  Screenshot: `results/ui_page_npm_clean.png`.
- Limit, recorded in the report: the split is a label by order in the trace, not
  proof of who started what.

Two command samples were missing and are new: `read_decoy.js` (decoy only) and
`connect_only.js` (connection only).

## Table (two real runs, fresh --no-cache image)

| sample | what it does | expected | actual | time |
|---|---|---|---|---|
| clean | prints one line, then stops | no bad behaviour seen | no bad behaviour seen (this does not mean safe); no sign | 0.168 s / 0.219 s |
| read_decoy | opens the .env decoy, no network | Review | REVIEW; .env (run) | 0.168 s / 0.218 s |
| connect_only | tries one connection, opens no decoy | Review | REVIEW; 192.0.2.1 port 4444 (run) | 0.620 s / 0.671 s |
| steal | opens the .env decoy and tries a connection | High risk | HIGH RISK - opened decoy files and tried to connect out; .env (run), 192.0.2.1 port 4444 (run) | 0.670 s / 0.784 s |
| bad postinstall | npm project with a bad postinstall script | High risk, step postinstall | HIGH RISK - opened decoy files and tried to connect out; .env (postinstall), 192.0.2.1 port 4444 (postinstall) | 10.388 s / 4.435 s |
| slow | waits 70 seconds | Incomplete | INCOMPLETE - time ran out, no sign seen; no sign | 60.008 s / 60.006 s |

Time column: run 1 / run 2.

## Differences between the two runs

`python compare_runs.py` over all 21 samples:

- Verdict and `incomplete` were the same in both runs for every sample.
- The event list (step, type, target, source) was the same in both runs for
  every sample.
- Times were not the same. Run 1 was much slower on the npm samples:
  `npm_clean` 30.087 s then 4.425 s, `npm_file_dep` 27.543 s then 3.930 s,
  `npm_server_only` 23.446 s then 3.560 s. Run 1 came right after the
  `--no-cache` build, so the image was cold. Later runs were warm.
- The slow samples stayed at the 60 s limit in both runs.

## Full retest

`python check_retest.py results/stage6_run1` and
`python check_retest.py results/stage6_run2`: `FAILURES: 0` for 21 samples
each. Each run printed exactly one JSON object and an empty stderr.

## Page tests

`.venv/Scripts/python.exe test_ui.py`: `FAILURES: 0` (13 checks). New checks
cover the `.ssh` folder, a folder outside the sample folder, and the npm
program split.

## Not verified

- I did not try the page in a visible browser. The screenshot is headless Chrome.
- I did not test a tarball dependency deeper than one level.
- A local dependency that npm copies from a `node_modules` folder is not checked.
- The program split can be wrong when a project script starts npm or a second
  shell. The report says this in its limitations.
