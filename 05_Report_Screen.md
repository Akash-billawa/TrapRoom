# 5. Report screen

The page is [ui/app.py](ui/app.py). It uses Streamlit and runs on the host,
outside the sandbox. It starts one container and reads its JSON. It never runs
project code on the host.

## Layout, from the real page

```
+------------------------------------------------+
|                   TrapRoom                     |
| Run a sample in the sandbox and read what it did.
| What do you run?  (npm project / command)      |
+------------------------------------------------+
| Folder to mount (read only)                    |
| Command  (only in command mode)                |
| [ Run in TrapRoom ]                            |
+------------------------------------------------+
| HIGH RISK                                      |
| Opened decoy files and tried to connect out.   |
| Decoy files 1 | Connections 1 | Project progs 1| Seconds 1.2
| o Show npm's own programs in the timeline      |
+------------------------------------------------+
| Timeline                                       |
| Time     | Step | Type    | Target             |
| +0.00 s  | run  | program | /usr/local/bin/node|
| +0.55 s  | run  | file    | .env               |
| +0.57 s  | run  | network | 192.0.2.1 port 4444|
+------------------------------------------------+
| > Show evidence   > What this means             |
| [ Download report (JSON) ]                      |
+------------------------------------------------+
```

The mode choice sits outside the form, so the Command box appears and
disappears as you switch. The verdict appears once: a coloured box with fixed
words, then one plain line (`This does not mean safe.` for a clean run). Time
is shown as seconds after the first event, not as a UTC stamp. The page
content is centred, and the Streamlit toolbar is reduced.

Each mode has its own defaults: npm mode uses `prototype/sample/npm_clean`;
command mode uses the folder `prototype/sample` and `node clean.js`. For
`node <file>`, the page checks the file in the folder first. A missing file
shows `File not found` and starts no container. A run that fails shows the
last 6 lines of stderr under the verdict, as plain text, and its steps read
`Step run failed (exit code 3)`. A run with a failed step never shows as
clean: it shows INCOMPLETE. The npm programs checkbox shows only in npm mode.

Screenshots: `results/ui_page.png` (clean npm sample),
`results/ui_page_npm_clean.png` (project programs split),
`results/ui_page_high_risk.png` (`node steal.js`).

## Design rules, and how the page meets them

| Rule | How |
|---|---|
| Verdict first, in words and colour | A badge (`HIGH RISK`, `REVIEW`, `INCOMPLETE`, `NO BAD BEHAVIOUR SEEN`), then the full verdict as plain text |
| Plain sentences, raw lines behind "Show evidence" | Timeline lines are plain text. `st.text()` is used everywhere, so sample text is never read as HTML or Markdown |
| Untrusted text is limited | Sample output, targets and errors are cut at 4000 characters and marked `[cut]` |
| One main button | **Run in TrapRoom** |
| Never runs project code on the host | One `docker run`, same flags as the tool |
| Bind to this machine only | `ui/.streamlit/config.toml` sets `address = "127.0.0.1"`. The page stops if the address is not loopback |
| Only sample folders | A folder is refused unless it is inside `C:\TrapRoom\prototype\sample` |
| Errors are never clean | A Docker error, a host timeout (90 s) or bad JSON shows INCOMPLETE with the reason |
| npm's own programs do not look suspicious | "Project programs" is counted alone; npm's own lines are hidden until ticked |

## How it talks to the sandbox

The page builds the same command the terminal uses:

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges
  --memory 512m --pids-limit 200
  -v <folder>:/src:ro  traproom:v1 python3 /opt/traproom.py --npm /src
```

It reads stdout and requires exactly one JSON object. Three test-only
environment variables make the failure paths testable: `TRAPROOM_IMAGE`,
`TRAPROOM_DOCKER`, `TRAPROOM_HOST_TIMEOUT`.

## Limits of the page

- It shows one run at a time. It does not keep a history.
- It does not prove the JSON came from a clean run. It shows `incomplete` and
  the limitations from the report.
- A path with a quote or a space is not tested.
