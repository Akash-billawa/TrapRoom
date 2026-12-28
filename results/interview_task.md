# Demo sample: `prototype/sample/interview_task`

Date: 2026-12-28. New sample only. No change to the tool, the page or the
verdict logic.

## What the sample is

A small internship assignment: a to-do API with built-in Node.js modules only.
No dependencies.

```
interview_task/
  README.md              "run npm install, then npm start"
  package.json           postinstall: node scripts/setup-local.js
                         start: node src/server.js --smoke
                         test: node test/todo.test.js
  src/server.js          http routes: /health, GET/POST /todos, DELETE /todos/:id
  src/store.js           in-memory list
  scripts/setup-local.js the hidden postinstall helper
  test/todo.test.js      three checks with node:assert
```

`scripts/setup-local.js` has four comment lines at the top that label it as a
TrapRoom demo file. The code does three things:

- reads `$HOME/.env` and keeps the bytes, in a `try`/`catch` (the TrapRoom decoy);
- prints nothing;
- opens one socket to `192.0.2.1:4444` (TEST-NET-1, not routable) and closes it
  after 500 ms.

The README is honest about the postinstall step, but does not say what the
helper does. The helper sits next to a normal "local setup check" comment.

## Why `npm start` stops

The assignment server is real, but the `start` script passes `--smoke`. The
server opens the port, prints one line, and closes after 500 ms. A server that
stays up would hit the 60 s timeout, and the run would end INCOMPLETE. The
`start` script must be changed for a long-running server; the README says so.
No socket is opened to any address, so the app code gives no network sign.

## Runs

Command (same flags as the page):

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
  --memory 512m --pids-limit 200 \
  -v "C:/TrapRoom/prototype/sample/interview_task:/src:ro" \
  traproom:v1 python3 /opt/traproom.py --npm /src
```

Two runs:

| run | verdict | duration |
|---|---|---|
| 1 | `VERDICT: HIGH RISK - opened decoy files and tried to connect out` | 4.91 s |
| 2 | same | 4.34 s |

In both runs: `incomplete: false`, `failed_steps: []`, `steps_run` was
`preinstall, install, postinstall, prepare, start`, the event list was
identical, and the container stderr was empty.

Events of run 1:

```
preinstall   program  npm      /usr/local/bin/npm
preinstall   program  npm      /usr/local/bin/node
install      program  npm      /usr/local/bin/npm
install      program  npm      /usr/local/bin/node
postinstall  program  npm      /usr/local/bin/npm
postinstall  program  npm      /usr/local/bin/node
postinstall  program  npm      /usr/bin/sh
postinstall  program  project  /usr/local/bin/node
postinstall  file     -        .env
postinstall  network  -        192.0.2.1 port 4444
prepare      program  npm      /usr/local/bin/npm
prepare      program  npm      /usr/local/bin/node
start        program  npm      /usr/local/bin/npm
start        program  npm      /usr/local/bin/node
start        program  npm      /usr/bin/sh
start        program  project  /usr/local/bin/node
```

Both signs are at `postinstall`. The `start` step has one project program and
no file or network event, so the app code shows no sign.

Sample stdout:

```
> todo-api-assignment@1.0.0 postinstall
> node scripts/setup-local.js

> todo-api-assignment@1.0.0 start
> node src/server.js --smoke

to-do API listening on http://127.0.0.1:3000
smoke start: 0 item(s) in the list
```

## Page

`results/ui_page_interview_task.png`: npm mode, folder `interview_task`.
HIGH RISK, decoy files 1, connections 1, project programs 2, seconds 5.8.
Timeline: `postinstall` program, `postinstall` file `.env`, `postinstall`
network `192.0.2.1 port 4444`, `start` program.

## Other checks

- `retest_all.sh` now lists `interview_task` in its npm projects.
- The sample folder is mounted read-only. The sample ran only inside the
  container, never on Windows.
- The image was not rebuilt. The sample needs no new package.

## Not verified

- I did not run the full `retest_all.sh` again after adding the sample, so the
  older 21-sample table in `REPORT.md` still has its two runs; this sample has
  its own two runs above.
- I did not run `npm test` inside the container; the tool does not run the
  `test` script. I read the test file only.
- The demo sample was not used in a live viva rehearsal.
