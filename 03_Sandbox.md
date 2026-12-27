# 3. The sandbox

A sandbox is a closed room where code can run without reaching your real files or the internet.

## Layers
1. A virtual machine (Docker Desktop on Windows already uses one, but a separate VM is stronger)
2. A Docker container that is deleted after each run
3. A normal user, not root
4. No network

## Run it (from inside `prototype/`, not yet tested)
```bash
docker build -t traproom .
docker run --rm --network none --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --pids-limit 200 \
  -v "$PWD/sample:/work:ro" -w /work traproom \
  python3 /opt/traproom.py /work node steal.js
```
On PowerShell, put it on one line and use `${PWD}`.

## What each option does
| Option | Purpose |
|---|---|
| `--rm` | Delete the container afterwards |
| `--network none` | No internet |
| `--cap-drop ALL` | Remove extra Linux powers |
| `no-new-privileges` | Stop gaining more rights |
| `--memory`, `--pids-limit` | Stop runaway programs |
| `:ro` | The project folder is read-only |

`npm` steps that write files need a writable copy inside the container. Copy `/work` to a temporary folder first.

## Honest point
Docker is not a perfect wall. That is why this project uses only your own harmless samples.
