# TrapRoom: running an unknown interview assignment in a small sandbox and reading what it did

Report draft. All numbers in this draft come from runs recorded in
`results/`. Nothing here says "safe", and nothing claims this is the first tool
of its kind.

## 1. Problem

Fake recruiters send a coding task to students and ask them to run it. The
project looks normal, but a few hidden lines run too, for example in an npm
`postinstall` script. Those lines can read keys, wallets and browser data and
send them out. This campaign is described in public writing as **Contagious
Interview** (Atlassian, September 2026).

A student cannot easily see what a task will do before running it. Reading the
code helps, but hidden or scrambled code is hard to read, and some code runs
from an editor task or a git hook, not from a file the student chose to run.

## 2. Objectives

1. Run one interview assignment in a closed room with fake secret files.
2. Detect attempts to open those decoy files.
3. Detect attempts to connect to the network.
4. List the programs that were started.
5. Explain the result in plain words, and never call a partial run clean.

Out of scope: Windows and macOS malware, languages other than JavaScript,
removing malware, and proving that a task is safe.

## 3. Existing work

Links were opened and checked on 28 December 2026.

| Tool | What it does |
|---|---|
| RepoCanary (github.com/chriszemmel/repocanary, repocanary.com) | Free scanner that reads a repository and never runs it |
| GitStrip (github.com/GitStrip/gitstrip) | macOS app that finds auto-run items and can run a cleaned project in a container |
| SniffDog (article on dev.to, October 2026) | Python command-line tool that reads a take-home folder and explains it |
| RepoShield (repo-shield.vercel.app) | Web page with static rules plus an AI pass and a threat score |
| OpenSSF Package Analysis (github.com/ossf/package-analysis) | Runs new package releases in a gVisor sandbox and records files, addresses and commands |

Most of these read the code. OpenSSF Package Analysis does run code, but it is
built for package registries, not for one assignment sent to one student, and
it does not use decoy secret files in a home folder. TrapRoom sits in that
small gap: a short run of one assignment, with fake secrets, for a person.

This is not a new idea in general. The report does not claim to be first.

## 4. Design

```
            +---------------- container: traproom:v1 ----------------+
 folder --> | read-only mount /src or /work                          |
 (host)     | fake HOME with .env, .ssh/id_rsa, wallet.json          |
            | each npm step under strace -> trace log per step       |
            +--------------------------------------------------------+
                                  |
                    JSON report on stdout (one object)
                                  |
              Streamlit page on the host: start container, read JSON
```

### Sandbox

- Docker container from `node:22-slim`, with `strace` and `python3`, user
  `dev` (uid 1001, checked with `id` in stage 1).
- Flags: `--rm --network none --cap-drop ALL --security-opt
  no-new-privileges --memory 512m --pids-limit 200`.
- The sample folder is mounted read-only. npm mode copies it to a writable
  temporary folder inside the container.
- Your home folder and the Docker socket are never mounted.
- One 60-second budget for the whole run.

### What is watched

strace records four system calls: `openat`, `execve`, `connect`, `sendto`.
Decoy matches become `file` events, connection attempts become `network`
events, started programs become `program` events. Each event keeps the time
strace gave it and the step it happened in.

### Verdict rules

| Seen | Result |
|---|---|
| Decoy opened and connection tried, run finished | HIGH RISK |
| One of the two, run finished | REVIEW |
| Neither, run finished and project code ran | no bad behaviour seen (this does not mean safe) |
| Two or one signs but the run stopped early | HIGH RISK or REVIEW (incomplete run) |
| No sign, and the run stopped early, a step failed, or a part was not traced | INCOMPLETE, with the reason |

## 5. Implementation

| File | Role |
|---|---|
| `prototype/traproom.py` | The tool: decoys, tracing, parsing, verdict, JSON |
| `prototype/Dockerfile` | The sandbox image |
| `prototype/sample/` | 23 harmless samples, command and npm |
| `ui/app.py` | Streamlit page: start container, read JSON, show report |
| `ui/.streamlit/config.toml` | Binds the page to 127.0.0.1 |
| `retest_all.sh`, `check_retest.py` | Run all 23 samples, check the JSON |
| `test_ui.py` | 65 page checks with Streamlit `AppTest` and real containers |
| `test_browser.py`, `cdp.py` | 24 page checks in a real Chrome window, with real clicks and typed keys |
| `take_screenshot.py` | One screenshot of a picked run, through `cdp.py` |
| `compare_runs.py`, `make_stage6_table.py`, `make_tarball.py` | Comparison, table, tarball sample |

The build went in stages, each with a test and a commit:

| Stage | Change | Commit |
|---|---|---|
| 1 | Container image, two samples, non-root user | `588e8bf` |
| 2 | Kill the process group at 60 s; timeout is INCOMPLETE | `11b6db4` |
| 3 | npm steps: preinstall, install, postinstall, prepare, start | `32c6d32` |
| 4 | JSON report, true event order, sample stdout capture, `server.js` fallback, one level of `file:` dependencies | `49c9292` |
| 4b | Non-zero command exit and nested `file:` dependency are INCOMPLETE | `cde6f71` |
| 5 | Streamlit page, loopback only, plain text, errors are INCOMPLETE | `cde6f71` |
| 6 | Tarball dependency is INCOMPLETE; page limited to the sample folder; npm and project programs split; results table | `40cd396` |
| 7 | Docs match the build, report draft, slides and demo script, code walkthrough, README | `8223251` |

After the stages:

| Change | Commit |
|---|---|
| Page polish: minimal toolbar, seconds timeline table, one-line verdict | `a2c1f71` |
| Page: per-mode defaults, file check before Docker, stderr tail, readable failed steps | `83ab392` |
| Demo sample `interview_task` | `a89de94` |
| Page: pick samples from a dropdown instead of typing paths | `171348c` |
| Page: command mode folder and command dropdowns with `Custom command` | `dabdf8a` |
| Dark sample `interview_task_dark`, its fixes, tests and doc | `251baee` |

During the build, four false-clean gaps were found and closed:

1. A command that crashed with no signs was called "no bad behaviour seen".
   Now INCOMPLETE with the exit code.
2. A nested `file:` dependency had its scripts run by npm, but not traced. Now
   INCOMPLETE with the reason.
3. A local tarball dependency had the same problem. Now INCOMPLETE.
4. A page that only refused the home folder still allowed `C:\Users\...\.ssh`.
   The page now refuses any folder outside `prototype/sample`.

## 6. Results

Image rebuilt with `--no-cache`, then every sample run twice.

| sample | what it does | expected | actual | time |
|---|---|---|---|---|
| clean | prints one line, then stops | no bad behaviour seen | no bad behaviour seen; no sign | 0.168 s / 0.219 s |
| read_decoy | opens the `.env` decoy, no network | Review | REVIEW; `.env` (run) | 0.168 s / 0.218 s |
| connect_only | tries one connection, opens no decoy | Review | REVIEW; `192.0.2.1 port 4444` (run) | 0.620 s / 0.671 s |
| steal | opens `.env` and tries a connection | High risk | HIGH RISK; `.env`, `192.0.2.1 port 4444` (run) | 0.670 s / 0.784 s |
| bad postinstall | npm project with a bad postinstall | High risk, step `postinstall` | HIGH RISK; both signs at `postinstall` | 10.388 s / 4.435 s |
| slow | waits 70 seconds | Incomplete | INCOMPLETE - time ran out | 60.008 s / 60.006 s |

Time column: run 1 / run 2.

Those two runs of the stage 6 set gave the same event list (step, type,
target, source). Times differed: run 1 was cold after the `--no-cache` build
(`npm_clean` 30.087 s, then 4.425 s).

### Latest full retest, all 23 samples

`bash retest_all.sh` then `python check_retest.py`, 29 December 2026. Each run
printed exactly one JSON object and an empty stderr.

| sample | verdict | incomplete | seconds | events |
|---|---|---|---|---|
| clean | no bad behaviour seen (this does not mean safe) | False | 0.117 | 1 |
| connect_only | REVIEW | False | 0.618 | 2 |
| fail | INCOMPLETE - the command exited with code 3, no sign seen | True | 0.117 | 1 |
| fake_report | HIGH RISK - opened decoy files and tried to connect out | False | 0.669 | 3 |
| interview_task | HIGH RISK - opened decoy files and tried to connect out | False | 5.457 | 16 |
| interview_task_dark | HIGH RISK - opened decoy files and tried to connect out | False | 5.015 | 19 |
| npm_bad_postinstall | HIGH RISK - opened decoy files and tried to connect out | False | 4.828 | 21 |
| npm_bad_start | HIGH RISK - opened decoy files and tried to connect out | False | 5.032 | 21 |
| npm_clean | no bad behaviour seen (this does not mean safe) | False | 5.237 | 19 |
| npm_crash | INCOMPLETE - step preinstall failed, no sign seen | True | 4.479 | 19 |
| npm_fake_report | HIGH RISK - opened decoy files and tried to connect out | False | 4.823 | 16 |
| npm_file_dep | HIGH RISK - opened decoy files and tried to connect out | False | 4.993 | 16 |
| npm_install_script | HIGH RISK - opened decoy files and tried to connect out | False | 5.031 | 21 |
| npm_missing_dep | INCOMPLETE - step install failed, no sign seen | True | 4.162 | 18 |
| npm_nested_file_dep | INCOMPLETE - not all run: nested `file:` dependency is not traced | True | 4.432 | 12 |
| npm_no_project_code | INCOMPLETE - no project script ran, no sign seen | True | 3.960 | 10 |
| npm_server_only | HIGH RISK - opened decoy files and tried to connect out | False | 4.214 | 11 |
| npm_tarball_dep | INCOMPLETE - not all run: tarball dependency is not traced | True | 4.268 | 12 |
| read_decoy | REVIEW | False | 0.167 | 2 |
| slow | INCOMPLETE - time ran out, no sign seen | True | 60.005 | 1 |
| slow_both | HIGH RISK (incomplete run) - two signs seen, time ran out | True | 60.007 | 3 |
| slow_decoy | REVIEW (incomplete run) - one sign seen, time ran out | True | 60.011 | 2 |
| steal | HIGH RISK - opened decoy files and tried to connect out | False | 0.619 | 3 |

The two `not all run` rows are cut here. The full text is in
`results/retest/npm_nested_file_dep.json` and
`results/retest/npm_tarball_dep.json`.

Other checks:

- `check_retest.py` over 23 samples: `FAILURES: 0`.
- `test_ui.py`: 65 checks, `FAILURES: 0`. These include a missing image, a host
  timeout, bad JSON from the container, a refused home folder, a refused
  `.ssh` folder, a refused folder outside the sample folder, a junction that
  leaves the sample, the dark sample in both modes, and a new file after a
  page refresh.
- `test_browser.py`: 24 checks, `FAILURES: 0`, in a real visible Chrome window
  with real mouse clicks and typed keys. The same checks pass with
  `--headless`. These cover the mode switch, both dropdowns, `Custom command`,
  the evidence expander, a cleared result, and the clean and HIGH RISK runs.
- The page bound to `127.0.0.1`; `Get-NetTCPConnection` showed
  `LocalAddress 127.0.0.1`.
- Screenshots: `results/ui_page_npm.png`, `results/ui_page_command.png`,
  `results/ui_page_dark.png`, `results/ui_page_dropdown.png`,
  `results/ui_browser_last.png`.

The clean npm project shows 4 project programs, and 15 programs that belong to
npm itself. Those are counted apart, so the demo does not look alarming.

### Demo sample

`prototype/sample/interview_task` looks like a small internship assignment: a
to-do API with built-in Node.js modules only, and a README that says "run npm
install, then npm start". Its `postinstall` script, `scripts/setup-local.js`,
is harmless and labelled as a TrapRoom demo. It reads only the fake
`$HOME/.env`, prints nothing and sends nothing, and tries one connection to
`192.0.2.1 port 4444`.

One run in the sandbox: `VERDICT: HIGH RISK - opened decoy files and tried to
connect out`, 6.9 s, no failed step, no timeout. Both signs sit at the
`postinstall` step. The `start` step ran the app (`node src/server.js
--smoke`) and gave one program event only, so the app code itself shows no
sign. Full record: `results/interview_task.md`.

### Dark sample

`prototype/sample/interview_task_dark` copies the shape of the real campaign,
not just one sign. It is a small expense API with tests, a `.vscode` task that
runs `npm install` on folder open, and a hidden install hook. The hook calls
`lib/runtime.js`, which reads the three fake secret files, packs them as
base64, tries two servers in turn, and writes a copy and an autostart entry.
All of it stays harmless: it acts only inside a container, reads only the fake
home, and uses documentation addresses only (`192.0.2.9`, `198.51.100.7`).

One run in the sandbox: `VERDICT: HIGH RISK - opened decoy files and tried to
connect out`, 5.0 s, three decoy files, two connections. The `start` step ran
the normal API, so the page shows a clean looking run with a HIGH RISK verdict.
Full record: `results/retest/interview_task_dark.json`. Step by step:
[10_Dark_Sample.md](10_Dark_Sample.md).

## 7. Limitations

- The sample and the tool run as the same user. A hostile sample could change
  the trace log. This is recorded in every report and was not tested.
- Only four system calls are traced.
- Events are de-duplicated per step.
- Only one level of `file:` dependencies is followed. Deeper nesting and
  tarballs make the run INCOMPLETE, they are not traced.
- A sample can wait longer than 60 seconds, detect the sandbox, or act only on
  a path that is never triggered.
- A write to a file that is not a decoy is not reported. The dark sample
  writes an autostart entry, and that write does not appear in the report.
- Code that only runs when another file loads it shows nothing when it is run
  on its own. `node lib/runtime.js` in the dark sample reports no bad
  behaviour, because that file only exports a function.
- The program split between npm and the project is a label by order in the
  trace, not proof.
- The page shows one run at a time and keeps no history.
- Docker is not a perfect wall. Nothing here was tested with real malware.

## 8. Future work

- Run each sample under a different user from the tool, and make the trace log
  append-only.
- Trace more system calls, and watch reads through links and relative paths.
- Run more than one level of local dependencies.
- A fake network server that records what the sample tried to send.
- Traps for environment variables and browser profile paths.
- Keep a history of runs and compare two reports.

## 9. How to repeat the results

```
cd prototype && docker build --progress=plain -t traproom:v1 . && cd ..
bash retest_all.sh results/retest_new
python check_retest.py results/retest_new
.venv/Scripts/python.exe test_ui.py
.venv/Scripts/python.exe test_browser.py
```

`test_browser.py` needs the page running on `http://127.0.0.1:8501`. Add
`--headless` to hide the Chrome window. `take_screenshot.py OUT MODE FOLDER
COMMAND` writes one screenshot of a picked run.

Details: [README.md](../README.md), [results/](../results/).
