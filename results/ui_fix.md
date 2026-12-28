# Page fix: command mode defaults and failure text

Date: 2026-12-28. No change to detection, events or verdict logic.

## The problem, reproduced first

Command mode, folder `prototype/sample/npm_clean`, command `node index.js`:

```
$ docker run ... traproom:v1 python3 /opt/traproom.py /work node index.js
verdict: VERDICT: INCOMPLETE - the command exited with code 1, no sign seen
failed_steps: [{'step': 'run', 'exit': 1}]
stderr:
node:internal/modules/cjs/loader:1433
  throw err;
  ^

Error: Cannot find module '/work/index.js'
    at Function._resolveFilename (node:internal/modules/cjs/loader:1430:15)
    ...
  code: 'MODULE_NOT_FOUND',
  requireStack: []
}

Node.js v22.24.0
```

`npm_clean` has no `index.js`. Node exits with code 1. The page showed only
the step dict and no reason.

## Changes in `ui/app.py`

1. Each mode has its own defaults: npm = `prototype/sample/npm_clean`;
   command = folder `prototype/sample` and `node clean.js`. The text inputs
   keep one value per mode.
2. For `node <file>`, when the file is not in the folder, the page shows
   `File not found: <name> is not in <folder>.` and starts no container. The
   check only reads the file system. It ignores absolute paths, paths with a
   slash, and names that are not `.js`, `.mjs` or `.cjs`.
3. A failed run shows the last 6 non-empty lines of stderr under the verdict,
   cut at 800 characters, as plain text.
4. Failed steps read `Step run failed (exit code 3)`.
5. The npm programs checkbox shows only in npm runs.
6. A report with failed steps and a clean verdict shows INCOMPLETE. The page
   never shows a run with a failed step as clean.

## Test output

`.venv/Scripts/python.exe test_ui.py`: 24 checks, `FAILURES: 0`, all on the
real container.

```
PASS npm default folder: C:\TrapRoom\prototype\sample\npm_clean
PASS command mode has two boxes: 2 text inputs in command mode
PASS command default folder: C:\TrapRoom\prototype\sample
PASS command default command: node clean.js
PASS file not found shown: ... | File not found: index.js is not in ...
PASS file not found is INCOMPLETE: verdict box seen
PASS file not found starts no container: marker file made: False
PASS failed run is INCOMPLETE: ... | the command exited with code 3, no sign seen
PASS stderr tail shown: ... | Last lines of stderr: | sample failed: the job did not finish
PASS failed step in words: ... Step run failed (exit code 3) ...
PASS no raw step dict: raw dict gone
PASS no npm checkbox in command mode: 0 checkboxes
PASS clean run / clean line kept / verdict shown once / npm programs hidden
PASS timeline has plus times / timeline table / npm programs shown
PASS bad run / bad line / duration one decimal
PASS refuse home folder / home parent / drive root / home .ssh / outside sample
PASS docker error / host timeout / invalid json

FAILURES: 0
```

The no-container test points `TRAPROOM_DOCKER` at a stub that writes a marker
file and exits 1. The marker stays absent, so the page did not start Docker.

## Screenshots

- `results/ui_page.png`: npm mode, `npm_clean`, clean result.
- `results/ui_page_command.png`: command mode, defaults (`sample`, `node
  clean.js`), clean result, no npm line and no npm checkbox.
- `results/ui_page_file_not_found.png`: command mode, `npm_clean` with
  `node index.js`. Shows INCOMPLETE, `File not found: index.js is not in
  C:\TrapRoom\prototype\sample\npm_clean.` and `This is not a clean result.`
- `results/ui_page_high_risk.png`: unchanged from the earlier polish commit.

## Not verified

- Screenshots come from headless Chrome, not a visible browser.
- I did not try a `node` file name with spaces in a visible browser.
- The file check reads the host folder. A file that exists only inside the
  container image is not seen.
