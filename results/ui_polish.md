# UI polish

Date: 2026-12-28. No change to detection, events or verdict logic.

## Changes in `ui/app.py` and `ui/.streamlit/config.toml`

1. `[client] toolbarMode = "minimal"` hides the Streamlit toolbar (Deploy and
   the menu). The `127.0.0.1` bind is unchanged.
2. The mode radio now sits outside the form, so the page updates on change.
   The Command box shows only in command mode.
3. The timeline is a table with **Time, Step, Type, Target**. Time is seconds
   after the first event (`+0.00 s`), not a UTC stamp. Targets stay plain
   text inside the table. At most 200 rows.
4. The duration shows one decimal (`4.5`, not `4.554`).
5. The verdict appears once. The box holds fixed words, then one plain line:
   `Opened decoy files and tried to connect out.` / `One sign was seen.` /
   the INCOMPLETE reason / `This does not mean safe.`
6. The page content is centred with a maximum width, and the title is centred.

## Test output

`.venv/Scripts/python.exe test_ui.py` (18 checks, real container runs):

```
PASS load: no exception, shows: Run a sample in the sandbox and read what it did.
PASS npm mode has one box: 1 text inputs in npm mode
PASS command mode has two boxes: 2 text inputs in command mode
PASS refuse home folder / home parent / drive root / home .ssh / outside sample
PASS clean run: ... This does not mean safe. ...
PASS clean line kept
PASS verdict shown once: old verdict line removed
PASS npm programs hidden
PASS timeline has plus times: found +0.00 s
PASS timeline table: columns: ['Time', 'Step', 'Type', 'Target']
PASS npm programs shown: timeline after tick: 5 npm lines
PASS bad run: ... HIGH RISK ... 192.0.2.1 port 4444
PASS bad line: Opened decoy files and tried to connect out.
PASS duration one decimal: Seconds metric: ['4.5']
PASS docker error / host timeout / invalid json

FAILURES: 0
```

## Screenshots

- `results/ui_page.png`: clean npm sample. No toolbar, centred, table with
  `+0.00 s` to `+4.14 s`, `Seconds 5.1`, one verdict line.
- `results/ui_page_npm_clean.png`: same, `Seconds 7.1`.
- `results/ui_page_high_risk.png`: command mode with `node steal.js`. HIGH RISK,
  1 decoy file, 1 connection, `+0.00` / `+0.55` / `+0.57 s`, `Seconds 1.2`.

## Not verified

- The screenshots come from headless Chrome, not a visible browser.
- I did not try the tick box or the expanders in a visible browser; the tests
  read their content.
- A very long target (over 200 characters) is cut, but I did not test one.
