# TrapRoom

Run a suspicious interview "assignment" inside a small Docker sandbox with fake
secret files, and read a report of what it opened, which programs it started and
what it tried to connect to.

TrapRoom never says "safe". It says "no bad behaviour seen". If a run stops
early, a step fails, or a part of the run was not watched, it says INCOMPLETE.

**Use it only on harmless samples you wrote yourself. Never run real malware.**

## What you need

- Windows 11 with Docker Desktop (tested: Docker Desktop 4.103.0, engine
  29.10.2), or a Linux machine with Docker
- Git
- Python 3.11 or newer, for the page and the checks
- About 1 GB free for the Docker image and the page's packages

The tool runs inside Linux. The samples live in `prototype/sample/`.

## 1. Get the code

```
git clone https://github.com/your-name/TrapRoom.git
cd TrapRoom
```

## 2. Build the sandbox image

```
cd prototype
docker build --progress=plain -t traproom:v1 .
cd ..
```

The image is built from `node:22-slim` and adds `strace` and `python3`. It runs
as user `dev`, not root. Rebuild it after any change to `prototype/traproom.py`.

## 3. Run one command sample

Git Bash, one line:

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 200 -v "C:/TrapRoom/prototype/sample:/work:ro" -w /work traproom:v1 python3 /opt/traproom.py /work node steal.js
```

Change the folder in `-v` if your clone is elsewhere. In PowerShell, wrap it on
one line and use `${PWD}` instead of `C:/TrapRoom/...`.

Expected: one JSON object with

```
"verdict": "VERDICT: HIGH RISK - opened decoy files and tried to connect out"
```

and three events: `program`, `file .env`, `network 192.0.2.1 port 4444`.

Swap `node steal.js` for `node clean.js` to see
`VERDICT: no bad behaviour seen (this does not mean safe)`.

## 4. Run one npm sample

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 200 -v "C:/TrapRoom/prototype/sample/npm_bad_postinstall:/src:ro" traproom:v1 python3 /opt/traproom.py --npm /src
```

Expected: HIGH RISK, with both signs at step `postinstall`. It takes about
4 to 5 seconds.

## 5. Check every sample again (optional, about 4 minutes)

The three slow samples wait 60 seconds each.

```
bash retest_all.sh results/retest_new
python check_retest.py results/retest_new
```

Expected last line: `FAILURES: 0`. The script writes one JSON file per sample
into `results/retest_new/`.

## 6. The page

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
cd ui
../.venv/Scripts/streamlit.exe run app.py
```

Open http://127.0.0.1:8501. The page listens on this machine only
(`ui/.streamlit/config.toml`).

- Pick `npm project` or `command`.
- In npm mode, pick a folder from the **Sample folder** dropdown.
- In command mode, pick a **Folder**, then a **Command**. Pick
  `Custom command` to type your own command.
- The folder must be inside `C:\TrapRoom\prototype\sample`. Other folders are
  refused.
- Press **Run in TrapRoom**. The page starts one container and reads its JSON.

The page never runs project code on the host.

On Linux, use `.venv/bin/python` and `.venv/bin/streamlit`.

## 7. Check the page (optional, about 4 minutes)

```
.venv/Scripts/python.exe test_ui.py
```

Expected last line: `FAILURES: 0` (65 checks). It runs the real container.

With the page running, click it in a real Chrome window:

```
.venv/Scripts/python.exe test_browser.py
```

Expected last line: `FAILURES: 0` (24 checks). Add `--headless` to hide the
Chrome window. `take_screenshot.py OUT MODE FOLDER COMMAND` writes one
screenshot of a picked run.

## The JSON report

| Key | Meaning |
|---|---|
| `verdict` | The sentence to show |
| `incomplete` | `true` when the run is not a full run |
| `failed_steps` | `[{"step", "exit"}]` |
| `steps_run` | Steps that were started |
| `duration_seconds` | Wall time |
| `events` | `time`, `step`, `type`, `target`, and `source` for programs |
| `sample_output` | Sample `stdout` and `stderr`, cut at 4000 characters each |
| `untraced` | Parts of the run that were not watched |
| `limitations` | What this run cannot show |

## Safety

- The container has no network, no extra Linux powers, no new privileges, and
  memory and process limits.
- The sample folder is mounted read-only. In npm mode the tool copies it to a
  writable temporary folder inside the container.
- Your home folder and the Docker socket are never mounted.
- One 60-second limit for the whole run.
- Docker is not a perfect wall. Use your own harmless samples only.

## More reading

- [00_Start_Here.md](00_Start_Here.md): map of the docs
- [02_How_It_Works.md](02_How_It_Works.md): modes, steps, verdict rules
- [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md): how the code works
- [REPORT.md](REPORT.md): report draft with real results
- [results/](results/): each stage, with commands and output
