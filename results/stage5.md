# Stage 5: the Streamlit page

Date: 2026-12-27.

## What changed

- `ui/app.py`: the report page. It starts the container, reads one JSON
  object, and shows the report. It never runs project code on the host.
- `ui/.streamlit/config.toml`: `address = "127.0.0.1"`, port 8501.
- `test_ui.py`: Streamlit `AppTest` checks, with real container runs.
- `take_screenshot.py`: Chrome DevTools script for the screenshots.
- `results/ui_page.png`, `results/ui_page_high_risk.png`: screenshots.
- Install: the user said yes to a venv. `python -m venv .venv`, then
  `.venv/Scripts/python.exe -m pip install streamlit` (Streamlit 1.69.0).

## Safety rules in the page

| Rule | How it is done |
|---|---|
| Bind only to 127.0.0.1 | `ui/.streamlit/config.toml`, plus the launch flags. The page stops when the server address is not loopback. |
| Only start the container, read the JSON | One `docker run` with the same flags as the tool. No project code on the host. |
| Refuse a drive root, home folder or its parents | `bad_path_reason()` compares the real path with the home folder. |
| Untrusted text is plain text | Verdict, events, sample output and errors use `st.text()`. Lengths are cut and marked `[cut]`. |
| Docker error, host timeout, invalid JSON are never clean | Each one shows `INCOMPLETE ... not a clean result` with the reason. |
| Verdict first, timeline next, evidence on demand | Verdict badge, then counts, then timeline, then "Show evidence". |

The container flags are the same as stage 4: `--rm --network none --cap-drop
ALL --security-opt no-new-privileges --memory 512m --pids-limit 200`, sample
mount read-only.

## How to start it

```
cd C:\TrapRoom\ui
..\.venv\Scripts\streamlit.exe run app.py
```

The log printed `Uvicorn server started on 127.0.0.1:8501`.
`Get-NetTCPConnection -LocalPort 8501` gave `LocalAddress 127.0.0.1`.

## Test output

Command: `.venv/Scripts/python.exe test_ui.py`

```
PASS load: no exception, shows: Run a sample in the sandbox and read what it did.
PASS refuse home folder: C:\Users\Akash -> ... Refused: that is your home folder. | INCOMPLETE - the run did not finish.
PASS refuse home parent: C:\Users -> ... Refused: that folder holds your home folder. Pick a sample folder. | INCOMPLETE ...
PASS refuse drive root: C:\ -> ... Refused: that is a drive root. Pick a sample folder. | INCOMPLETE ...
PASS clean run: ... VERDICT: no bad behaviour seen (this does not mean safe) ...
PASS bad run: ... VERDICT: HIGH RISK - opened decoy files and tried to connect out ... 192.0.2.1 port 4444
PASS docker error: Docker stopped with code 125. | INCOMPLETE - the run did not finish. This is not a clean result.
PASS host timeout: The container did not answer in time. | The host stopped the container after 2.0 seconds. | INCOMPLETE ...
PASS invalid json: TrapRoom did not print valid JSON. | INCOMPLETE - the run did not finish. This is not a clean result.

FAILURES: 0
```

How each failure was made:

- Docker error: `TRAPROOM_IMAGE=traproom:no-such-image` (a missing image).
- Host timeout: `TRAPROOM_HOST_TIMEOUT=2` with `node slow.js`.
- Invalid JSON: `TRAPROOM_DOCKER` pointed at a stub that prints plain text.
- Refused paths: your home folder, its parent `C:\Users`, and `C:\`.

`TRAPROOM_IMAGE`, `TRAPROOM_DOCKER` and `TRAPROOM_HOST_TIMEOUT` exist only to
test these cases. The default is `traproom:v1`, `docker`, and 90 seconds.

## Screenshots

- `results/ui_page.png`: clean npm sample. Badge "NO BAD BEHAVIOUR SEEN",
  0 decoy files, 0 connections, 15 programs, timeline in time order.
- `results/ui_page_high_risk.png`: `node steal.js`. Badge "HIGH RISK",
  1 decoy file, 1 connection, timeline shows `.env` then
  `192.0.2.1 port 4444`, and the "Show evidence" and "What this means"
  panels.

## Not verified

- I did not try the page in a normal (visible) browser window. The
  screenshots come from headless Chrome with DevTools.
- I did not click "Show evidence", "What this means" or "Download report"
  in the browser. `AppTest` read their content, and the screenshots show the
  controls.
- I did not try a path with a space or a quote in it.
- The page does not keep a history of past runs.
