<p align="center">
  <img src="docs/assets/banner.png" alt="TrapRoom: See what a hidden install script really does." width="100%">
</p>

Docker sandbox with fake secrets that records what a Node.js project reads and where it tries to connect.

> **Important:** Early version, not yet hardened against real malware. Do not rely on it to clear a stranger's code. A verdict of `no bad behaviour seen` does **not** mean a project is safe. The sample projects included in this repository are harmless demos written for testing.

---

## The problem

Fake recruiters sometimes send coding assignments to students and developers and ask them to run `npm install` and `npm start`. The app itself looks normal, but a hidden line in a lifecycle script such as `postinstall` can read SSH keys, `.env` files, or wallet files and send them over the network. This pattern is described publicly as the Contagious Interview campaign.

Reading the code first helps, but scrambled code and automatic hooks can hide behaviour from a quick review. TrapRoom places decoy secret files inside a closed container and records what the project tries to read, execute, and connect to.

## Real result: HIGH RISK

Below is an actual screenshot of the local Streamlit report page after running `prototype/sample/interview_task_dark` inside `traproom:v1`. That sample copies the shape of a fake take-home assignment while staying completely harmless (it reads only fake files inside the container and connects only to reserved documentation addresses).

<p align="center">
  <img src="docs/assets/high-risk-result.png" alt="TrapRoom Streamlit report page showing a HIGH RISK verdict for interview_task_dark with 3 decoy files, 2 network connection attempts, and a timed event timeline" width="760">
</p>

The normal `start` step ran cleanly, while the hidden `postinstall` step opened `.env`, `.ssh/id_rsa`, and `wallet.json` and tried to reach `192.0.2.9:443` and `198.51.100.7:4444`.

## How it works

```mermaid
flowchart TD
    A["Sample folder (read-only mount)"] --> B["Docker sandbox (--network none, user: dev)"]
    B --> C["Fake HOME (.env, .ssh/id_rsa, wallet.json)"]
    B --> D["strace (openat, execve, connect, sendto)"]
    C --> D
    D --> E["One JSON report (events, verdict, limits)"]
    E --> F["Streamlit page (127.0.0.1:8501)"]
```

- **Sandbox:** Built from `node:22-slim` with `strace` and `python3`. Runs as non-root user `dev` with `--network none`, `--cap-drop ALL`, `--security-opt no-new-privileges`, `--memory 512m`, `--pids-limit 200`, and a 60-second limit.
- **Files:** Your sample folder is mounted read-only. In `npm` mode, TrapRoom copies it into a writable temp folder inside the container before running `preinstall`, `install`, `postinstall`, `prepare`, and `start`.
- **No host execution:** The Streamlit page only starts Docker and parses one JSON object. It listens on `127.0.0.1` only and refuses folders outside `prototype/sample`.

## Verdict table

Exact verdict text returned by `prototype/traproom.py`:

| Verdict | When TrapRoom returns it |
|---|---|
| `VERDICT: HIGH RISK - opened decoy files and tried to connect out` | Both signs seen (decoy file opened and network attempt), run finished. |
| `VERDICT: REVIEW` | Exactly one of the two signs seen, run finished. |
| `VERDICT: no bad behaviour seen (this does not mean safe)` | Neither sign seen, project code ran, and no step failed or was left untraced. |
| `VERDICT: HIGH RISK (incomplete run) - two signs seen; <reason>` | Two signs seen, but the run stopped early or part of it was not traced (timeout variant ends with `time ran out`). |
| `VERDICT: REVIEW (incomplete run) - one sign seen; <reason>` | One sign seen, but the run stopped early or part of it was not traced (timeout variant ends with `time ran out`). |
| `VERDICT: INCOMPLETE - <reason>, no sign seen` | No sign seen, and the run timed out, exited non-zero, failed a step, ran no project script, or had an untraced nested `file:` or tarball dependency. |

A run that stops early, crashes, or skips a dependency is never called clean.

## Quick start

### Requirements

- Docker Desktop on Windows or Docker Engine on Linux
- Git
- Python 3.11 or newer (for the report page and checks)
- About 1 GB of free disk space for the container image and Python packages

### 1. Clone the repository

```bash
git clone https://github.com/Akash-billawa/TrapRoom.git
cd TrapRoom
```

### 2. Build the sandbox image

```bash
cd prototype
docker build --progress=plain -t traproom:v1 .
cd ..
```

Rebuild the image after any change to `prototype/traproom.py` or `prototype/Dockerfile`.

### 3. Run one command sample

PowerShell:

```powershell
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 200 -v "${PWD}/prototype/sample:/work:ro" -w /work traproom:v1 python3 /opt/traproom.py /work node steal.js
```

Git Bash or Linux:

```bash
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 200 -v "$(pwd)/prototype/sample:/work:ro" -w /work traproom:v1 python3 /opt/traproom.py /work node steal.js
```

Expected: one JSON object with `"verdict": "VERDICT: HIGH RISK - opened decoy files and tried to connect out"` and events for `program`, `file .env`, and `network 192.0.2.1 port 4444`.

Swap `node steal.js` for `node clean.js` to see `VERDICT: no bad behaviour seen (this does not mean safe)`.

### 4. Run one npm sample

PowerShell:

```powershell
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 200 -v "${PWD}/prototype/sample/npm_bad_postinstall:/src:ro" traproom:v1 python3 /opt/traproom.py --npm /src
```

Git Bash or Linux:

```bash
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 200 -v "$(pwd)/prototype/sample/npm_bad_postinstall:/src:ro" traproom:v1 python3 /opt/traproom.py --npm /src
```

Expected: `HIGH RISK`, with both signs reported in the `postinstall` step (around 4 to 5 seconds on a warm image).

### 5. Launch the local report page

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ui
..\.venv\Scripts\streamlit.exe run app.py
```

Linux or macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cd ui
../.venv/bin/streamlit run app.py
```

Open `http://127.0.0.1:8501`. The page binds to loopback only (`ui/.streamlit/config.toml`). Pick `npm project` or `command`, choose a sample from the dropdown, and click **Run in TrapRoom**.

### 6. Run the checks (optional)

Retest all 23 demo samples (takes about 4 minutes because the three slow samples wait 60 seconds each):

```bash
bash retest_all.sh results/retest_new
python check_retest.py results/retest_new
```

Run the Streamlit UI test suite (65 checks using real containers, takes about 4 minutes):

```powershell
.venv\Scripts\python.exe test_ui.py
```

With the page running at `http://127.0.0.1:8501`, run the Chrome browser test suite (24 checks; add `--headless` to hide the window):

```powershell
.venv\Scripts\python.exe test_browser.py --headless
```

## Test results

All numbers below come from real runs recorded in `results/` and verified on this repository (tested on Windows 11 with Docker Desktop, engine `29.10.2`):

| Suite | Scope | Result |
|---|---|---|
| `check_retest.py` | 23 harmless command and npm samples (one JSON object, empty stderr, expected verdict) | `FAILURES: 0` |
| `test_ui.py` | 65 checks with Streamlit `AppTest` and real Docker runs (refused paths, junctions, bad JSON, host timeout, dark sample) | `FAILURES: 0` |
| `test_browser.py` | 24 checks in Chrome with real clicks and typed keys | `FAILURES: 0` |

Representative sample results from `results/retest/` (29 December 2026):

| Sample | Verdict | Incomplete | Seconds |
|---|---|---|---|
| `clean` | `no bad behaviour seen (this does not mean safe)` | No | 0.117 |
| `read_decoy` | `REVIEW` | No | 0.167 |
| `connect_only` | `REVIEW` | No | 0.618 |
| `steal` | `HIGH RISK - opened decoy files and tried to connect out` | No | 0.619 |
| `fail` | `INCOMPLETE - the command exited with code 3, no sign seen` | Yes | 0.117 |
| `slow` | `INCOMPLETE - time ran out, no sign seen` | Yes | 60.005 |
| `slow_decoy` | `REVIEW (incomplete run) - one sign seen, time ran out` | Yes | 60.011 |
| `slow_both` | `HIGH RISK (incomplete run) - two signs seen, time ran out` | Yes | 60.007 |
| `npm_clean` | `no bad behaviour seen (this does not mean safe)` | No | 5.237 |
| `npm_bad_postinstall` | `HIGH RISK - opened decoy files and tried to connect out` | No | 4.828 |
| `npm_nested_file_dep` | `INCOMPLETE - not all run` (nested `file:` dependency not traced) | Yes | 4.432 |
| `npm_tarball_dep` | `INCOMPLETE - not all run` (tarball dependency not traced) | Yes | 4.268 |
| `interview_task` | `HIGH RISK - opened decoy files and tried to connect out` | No | 5.457 |
| `interview_task_dark` | `HIGH RISK - opened decoy files and tried to connect out` | No | 5.015 |

The two `INCOMPLETE - not all run` rows are shortened here; full reason strings are in [results/retest/](results/retest/). See [docs/REPORT.md](docs/REPORT.md) for the full 23-sample table and per-stage records in [results/](results/).

## Limitations

TrapRoom is an honest prototype, not a complete malware sandbox. Known limits:

- **Same container user:** TrapRoom and the sample both run as `dev` (`uid 1001`). A hostile sample could tamper with trace logs or temporary files.
- **Four syscalls only:** Only `openat`, `execve`, `connect`, and `sendto` are traced.
- **No non-decoy write alerts:** Writing an autostart file or dropping a script outside the decoy paths is not reported.
- **One level of local dependencies:** Nested `file:` dependencies and local tarballs are marked `INCOMPLETE` rather than traced.
- **Time and environment checks:** A sample can wait longer than 60 seconds, detect Linux/Docker, or trigger only on user interaction or Windows/macOS.
- **Label by order:** Splitting `source: npm` from `source: project` uses event order, not cryptographic proof.
- **Single run view:** The report page displays one run at a time and stores no history.
- **Docker is not a perfect wall:** This tool was never tested against real malware.

## Roadmap

- Support projects with installed packages, not just self-contained scripts and one level of `file:` dependencies.
- Stop the sample from tampering with the report by separating container users and hardening trace logs.
- Test for false alarms on trusted open-source projects.

## Project structure

```text
TrapRoom/
├── prototype/
│   ├── Dockerfile              # Sandbox image (node:22-slim, strace, python3, user dev)
│   ├── traproom.py             # Decoy setup, strace runner, parser, verdict, JSON output
│   └── sample/                 # 23 harmless command and npm demo samples
├── ui/
│   ├── app.py                  # Local Streamlit report page
│   └── .streamlit/config.toml  # Loopback-only binding (127.0.0.1:8501)
├── docs/
│   ├── assets/                 # banner.png and social-preview.png
│   ├── 00_Start_Here.md        # Documentation map
│   ├── 01_Problem.md .. 10_Dark_Sample.md
│   ├── CODE_WALKTHROUGH.md     # Guided reading of the main scripts
│   ├── Mind_Map.png            # Project overview diagram
│   ├── REPORT.md               # Full report draft with recorded runs
│   └── SLIDES_AND_DEMO.md      # Slide outline and demo script
├── results/                    # Saved JSON reports, stage logs, and UI screenshots
├── retest_all.sh               # Runs all 23 samples in Docker
├── check_retest.py             # Verifies saved JSON reports
├── test_ui.py                  # 65 Streamlit AppTest checks with real containers
├── test_browser.py             # 24 real Chrome UI checks (via cdp.py)
├── cdp.py                      # Chrome DevTools helper
├── take_screenshot.py          # Captures a screenshot of one UI run
├── compare_runs.py             # Compares two retest folders
├── make_stage6_table.py        # Builds the stage 6 comparison table
├── make_tarball.py             # Builds the harmless tarball demo dependency
├── requirements.txt            # Python packages for the UI (Streamlit, pandas)
├── SECURITY.md                 # Safe use rules and reporting notes
├── LICENSE                     # MIT License
└── README.md
```

## Documentation

- [docs/00_Start_Here.md](docs/00_Start_Here.md): map of all notes and diagrams
- [docs/02_How_It_Works.md](docs/02_How_It_Works.md): modes, lifecycle steps, and verdict rules
- [docs/06_Safety_and_Limits.md](docs/06_Safety_and_Limits.md): isolation flags, gaps, and safety rules
- [docs/10_Dark_Sample.md](docs/10_Dark_Sample.md): step-by-step walkthrough of `interview_task_dark`
- [docs/CODE_WALKTHROUGH.md](docs/CODE_WALKTHROUGH.md): how `traproom.py` and `ui/app.py` work
- [docs/REPORT.md](docs/REPORT.md): full report draft with recorded results
- [SECURITY.md](SECURITY.md): safe use and reporting policy

## License

Released under the [MIT License](LICENSE).
