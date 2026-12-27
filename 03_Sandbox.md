# 3. The sandbox

A sandbox is a closed room where code can run without reaching your real files or the internet.

## Layers

1. Docker Desktop on Windows runs Linux containers inside a small virtual machine.
2. A Docker container that is deleted after each run (`--rm`).
3. A normal user, not root: the image makes user `dev` (uid 1001). Checked in
   stage 1: `id` in the container showed uid 1001.
4. No network: `--network none`.

## The image

`prototype/Dockerfile` builds `traproom:v1` from `node:22-slim`. It adds
`strace` and `python3`, copies `traproom.py` to `/opt/traproom.py`, and makes
user `dev`.

```
cd prototype
docker build --progress=plain -t traproom:v1 .
```

Tested on Windows 11 (Git Bash) with Docker Desktop 4.103.0, engine 29.10.2.
A build with `--no-cache` was used for the stage 6 table.

## Run it

Command mode:

```bash
docker run --rm --network none --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --pids-limit 200 \
  -v "C:/TrapRoom/prototype/sample:/work:ro" -w /work traproom:v1 \
  python3 /opt/traproom.py /work node steal.js
```

npm mode:

```bash
docker run --rm --network none --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --pids-limit 200 \
  -v "C:/TrapRoom/prototype/sample/npm_bad_postinstall:/src:ro" traproom:v1 \
  python3 /opt/traproom.py --npm /src
```

On PowerShell, put it on one line and use `${PWD}` instead of `C:/TrapRoom/...`.

## What each option does

| Option | Purpose |
|---|---|
| `--rm` | Delete the container afterwards |
| `--network none` | No internet |
| `--cap-drop ALL` | Remove extra Linux powers |
| `no-new-privileges` | Stop gaining more rights |
| `--memory 512m`, `--pids-limit 200` | Stop runaway programs |
| `:ro` | The sample folder is read-only |
| `-w /work` | Working folder inside the container |

The sample folder is mounted read-only. In npm mode the tool copies it to a
writable temporary folder inside the container, because `npm install` writes
`node_modules`. The real folder is never written to.

The home folder and the Docker socket are never mounted.

## Time limit

One 60-second budget covers the whole run. When it runs out, TrapRoom kills
the whole process group and says INCOMPLETE. Stage 2 checked this with the
`sleep` samples.

## Honest point

Docker is not a perfect wall, and inside the container the sample runs as the
same user as TrapRoom. A hostile sample could change the trace log. That is
why this project uses only your own harmless samples, and why the report lists
this limit in every run.
