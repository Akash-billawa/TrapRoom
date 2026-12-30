# 5. Report screen

The page is [ui/app.py](../ui/app.py). It uses Streamlit and runs on the host,
outside the sandbox. It starts one container and reads its JSON. It never runs
project code on the host.

## Layout, from the real page

```
+-----------------------------------------------------+
|                     TrapRoom                        |
| Run a sample in the sandbox and read what it did.    |
| What do you run?   (npm project / command)          |
+-----------------------------------------------------+
| npm project mode:   Sample folder  [ interview_task v]|
| command mode:       Folder [ sample v]              |
|                     Command [ node clean.js v]      |
| [ Run in TrapRoom ]                                 |
+-----------------------------------------------------+
| HIGH RISK                                           |
| Opened decoy files and tried to connect out.        |
| Decoy files 3 | Connections 2 | Project programs 2  |
| Seconds 5.3                                         |
| npm's own programs: 12. They are hidden.            |
| [ ] Show npm's own programs in the timeline         |
+-----------------------------------------------------+
| Timeline                                            |
| Time    | Step        | Type    | Target            |
| +0.00 s | postinstall | program | /usr/local/bin/node|
| +0.10 s | postinstall | file    | .env              |
| +0.12 s | postinstall | network | 192.0.2.9 port 443|
+-----------------------------------------------------+
| > Show evidence   > What this means                 |
| [ Download report (JSON) ]                          |
+-----------------------------------------------------+
```

## The choices

| What | Rules |
|---|---|
| Mode | `npm project` runs the install steps. `command` runs one command in a folder |
| Sample folder (npm) | A dropdown of the folders in `prototype/sample` that hold a `package.json`. Default `interview_task` |
| Folder (command) | A dropdown of `sample` and the folders directly inside it. Default `sample` |
| Command (command) | A dropdown of `node <file>` for each `.js` file directly in that folder, plus `Custom command`. Default `node clean.js` |
| Custom command | A text box, shown only when `Custom command` is picked. You type the whole command |
| Run | One button: **Run in TrapRoom** |

There is no folder text box, so the page cannot mount a typed path. Every
folder comes from the sample list. A new file or folder appears after a page
refresh.

A pick that is not inside `prototype/sample` is refused before Docker starts.
A link or junction that points outside the sample folder is skipped from the
lists. A missing file in `node <file>` is named on the page and starts no
container.

## What the page shows

| Part | Content |
|---|---|
| Verdict | One coloured box with fixed words: `HIGH RISK` (red), `REVIEW` (amber), `INCOMPLETE` (amber), `NO BAD BEHAVIOUR SEEN` (blue) |
| Plain line | `Opened decoy files and tried to connect out.`, `One sign was seen.`, the INCOMPLETE reason, or `This does not mean safe.` |
| Metrics | `Decoy files`, `Connections`, `Project programs`, `Seconds` with one decimal |
| npm note | `npm's own programs: N. They are hidden from the timeline.` plus a checkbox, npm mode only |
| Timeline | A table: `Time` in seconds after the first event, `Step`, `Type`, `Target` |
| Failed steps | One line per failed step, for example `Step run failed (exit code 3)` |
| Not traced | Why part of the run was not traced |
| Show evidence | Sample stdout, sample stderr, steps run, and the raw report JSON |
| What this means | The report's limitations |
| Download report (JSON) | The same JSON as a file |

A failed step or an INCOMPLETE run never shows as clean. A run with failed
steps and a clean word in the verdict shows `INCOMPLETE`, then the reason.

## Errors

A Docker error, a host timeout (90 s) or bad JSON shows the `INCOMPLETE` box,
the reason, and `This is not a clean result.` A wrong command shows the last
lines of stderr under the verdict, as plain text.

## Design rules, and how the page meets them

| Rule | How |
|---|---|
| Verdict first, in words and colour | A fixed label, then one plain line |
| Plain text only | `st.text()` everywhere, so sample text is never read as HTML or Markdown |
| Untrusted text is limited | Sample output, targets and errors are cut at 4000 characters and marked `[cut]` |
| One main button | **Run in TrapRoom** |
| Never runs project code on the host | One `docker run`, same flags as the tool |
| Bind to this machine only | `ui/.streamlit/config.toml` sets `address = "127.0.0.1"`. The page stops if the address is not loopback |
| Only sample folders | A folder is refused unless it is inside `C:\TrapRoom\prototype\sample` |
| No stale report | A change of mode, folder or command clears the old result |
| npm's own programs do not look suspicious | `Project programs` is counted alone; npm's own lines are hidden until ticked |

## How it talks to the sandbox

npm mode:

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges
  --memory 512m --pids-limit 200
  -v <project>:/src:ro  traproom:v1 python3 /opt/traproom.py --npm /src
```

command mode:

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges
  --memory 512m --pids-limit 200
  -v <folder>:/work:ro -w /work traproom:v1 python3 /opt/traproom.py /work node <file>.js
```

The page reads stdout and requires exactly one JSON object. Three test-only
environment variables make the failure paths testable: `TRAPROOM_IMAGE`,
`TRAPROOM_DOCKER`, `TRAPROOM_HOST_TIMEOUT`.

## Tests

| File | What it checks |
|---|---|
| `test_ui.py` | The page with Streamlit `AppTest` and real containers: lists, defaults, path refusals, a junction that leaves the sample, a new file after a refresh, failed steps, wrong commands, the host timeout, bad JSON |
| `test_browser.py` | The page in a real Chrome window, with real mouse clicks and real typed keys: mode switch, both dropdowns, `Custom command`, the evidence expander, a cleared result, and the clean and HIGH RISK runs |
| `cdp.py` | The small Chrome helper that both `test_browser.py` and `take_screenshot.py` use |
| `take_screenshot.py` | One screenshot of a picked run |

`test_browser.py` opens Chrome headless with `--headless`, and in a normal
window without it. The page must run on `http://127.0.0.1:8501` first.

## Limits of the page

- It shows one run at a time. It does not keep a history.
- It does not prove the JSON came from a clean run. It shows `incomplete` and
  the limitations from the report.
- A path with a quote or a space is not tested.
- The timeline table draws on a canvas, so a page test cannot read its cells as
  text. The tests check the table and read the same data from the raw report.
