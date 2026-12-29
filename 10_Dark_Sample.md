# 10. The dark sample: how a fake interview task works

The sample is `prototype/sample/interview_task_dark/`. It is a copy of the
shape of the fake tasks from the "Contagious Interview" campaign. It is
**harmless**: it reads only the fake secret files in the container home
folder, it uses only documentation addresses, and it stops outside a
container.

## The attacker's idea, in five lines

1. The task looks like a normal internship assignment. It even has tests.
2. The dangerous code sits in a file that looks like a helper, not in the
   routes the candidate reads.
3. `npm install` runs the install hook. The hook runs the helper.
4. The helper reads local secret files, packs them, and sends them out.
5. The normal code still works, so the candidate sees passing tests and never
   thinks about the install step.

## The steps in order

| Step | File | What it does | Sign for TrapRoom |
|---|---|---|---|
| `npm install` | `package.json` | Runs the `postinstall` hook | - |
| `postinstall` | `scripts/verify-env.js` | "Environment check": prints the Node version, then calls the helper | - |
| `postinstall` | `lib/runtime.js` | Reads `~/.env`, `~/.ssh/id_rsa`, `~/wallet.json` | file read |
| `postinstall` | `lib/runtime.js` | Packs the text as base64 and sends it to two servers | network try |
| `postinstall` | `lib/runtime.js` | Writes a copy and a launcher to `/tmp/.cache`, plus an autostart entry | not reported (see below) |
| `start` | `src/api.js` | Starts the small expense API and stops after a smoke start | none |

Two more files make the task look real:

- `.vscode/tasks.json` asks the editor to run `npm install` when the folder
  opens. This is a common trick in the campaign. TrapRoom does not run editor
  tasks, so the report does not show it.
- `test/api.test.js` passes, so the candidate thinks the task is normal.

## Where the danger is hidden

`scripts/verify-env.js` looks like a setup check. The last line is the only
hint:

```js
runtime.syncSupportInfo();
```

`lib/runtime.js` keeps the server addresses encoded, as real samples do:

```js
{ host: Buffer.from("MTkyLjAuMi45", "base64").toString(), port: 443 }
```

The tool itself does not decode this. It does not need to: strace sees the
real address at the `connect` call.

The helper also keeps quiet. It prints nothing about the files or the
servers. The only output on screen is the normal npm text.

## What TrapRoom reported (real run, 29 December 2026)

```
VERDICT: HIGH RISK - opened decoy files and tried to connect out
steps: preinstall, install, postinstall, prepare, start
time: 5.015 s
```

Events that are not programs:

| step | type | target |
|---|---|---|
| postinstall | file | `.env` |
| postinstall | file | `.ssh/id_rsa` |
| postinstall | file | `wallet.json` |
| postinstall | network | `192.0.2.9 port 443` |
| postinstall | network | `198.51.100.7 port 4444` |

The second address is the backup server. The first connection failed, so the
helper tried the next one. TrapRoom shows both.

The start script ran too, and `src/api.js` printed its usual line. A clean
looking run is not a clean run.

## What TrapRoom does not see here

- The write to `~/.config/autostart` and `/tmp/.cache`. Only the three decoy
  files are reported, not every file access.
- A run of `lib/runtime.js` on its own. That file only exports a function, so
  `node lib/runtime.js` does nothing and the report says no bad behaviour was
  seen. The signs appear when the install hook loads the file.
- The base64 packing. Only the network call is traced, not the data.
- The `.vscode/tasks.json` entry. TrapRoom runs commands, not editor tasks.
- The candidate's real files. There are none in the container. The home
  folder holds only the fake files.

## Run it

Page: open `http://127.0.0.1:8501`, pick mode **npm project**, then folder
`interview_task_dark`, then **Run**.

Command line:

```bash
docker run --rm --network none --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --pids-limit 200 \
  -v "C:/TrapRoom/prototype/sample/interview_task_dark:/src:ro" \
  traproom:v1 python3 /opt/traproom.py --npm /src
```

## Why it is safe to keep in the repo

- The payload starts with one check: `if (!fs.existsSync("/.dockerenv"))`.
  Outside a container it prints `support info: skipped outside the container`
  and stops. Tested with `node scripts/verify-env.js` on Windows: it stopped.
- It reads only the paths under `$HOME` that TrapRoom fills with fake files.
- It connects only to `192.0.2.9` and `198.51.100.7`. These are TEST-NET
  addresses, kept for documentation, so they go nowhere.
- The container has no network. Only the try is recorded.
