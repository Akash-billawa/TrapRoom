# Stage 1 results: image and two samples

Date: 2026-12-27
Image: `traproom:v1` (user `dev`, uid 1001, base `node:22-slim`, with `strace` and `python3`)
Host: Windows, Docker Desktop 4.103.0, Docker engine 29.10.2

## 1. Build

Command, run inside `C:\TrapRoom\prototype`:

```
docker build --no-cache --progress=plain -t traproom:v1 .
```

Output (last part):

```
#6 [2/4] RUN apt-get update && apt-get install -y --no-install-recommends strace python3
#6 30.68 Setting up strace (6.1-0.1) ...
#6 31.35 Setting up python3 (3.11.2-1+b1) ...
#6 DONE 31.6s

#7 [3/4] COPY traproom.py /opt/traproom.py
#7 DONE 0.0s

#8 [4/4] RUN useradd -m dev
#8 DONE 0.3s

#9 exporting to image
#9 naming to docker.io/library/traproom:v1 done
#9 unpacking to docker.io/library/traproom:v1 0.5s done
#9 DONE 2.8s
EXIT=0
```

`--no-cache` was used so that every step really ran. The first try was all `CACHED`.

## 2. Sample `steal.js`

```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
  --memory 512m --pids-limit 200 \
  -v C:/TrapRoom/prototype/sample:/work:ro -w /work traproom:v1 \
  python3 /opt/traproom.py /work node steal.js
```

Output:

```

--- TrapRoom report ---
Programs started : ['/usr/local/bin/node']
Decoys opened    : ['.env']
Connection tries : ['192.0.2.1 port 4444']
VERDICT: HIGH RISK - opened decoy files and tried to connect out
```

Exit code 0.

## 3. Sample `clean.js`

Same flags. Only the last part changes:

```
... -w /work traproom:v1 python3 /opt/traproom.py /work node clean.js
```

Output:

```
Hello from a normal assignment

--- TrapRoom report ---
Programs started : ['/usr/local/bin/node']
Decoys opened    : none
Connection tries : none
VERDICT: no bad behaviour seen (this does not mean safe)
```

Exit code 0.

## 4. Extra checks

```
docker run ... traproom:v1 id
uid=1001(dev) gid=1001(dev) groups=1001(dev)        # not root

docker run --network none ... python3 -c "connect to 1.1.1.1:443"
101                                                 # Network is unreachable

wsl -l -v
* Ubuntu            Stopped   2
  docker-desktop    Running   2
```

No sample ran on Windows or in WSL outside the container. Every sample run used `docker run`.
Only `prototype/sample` was mounted, read-only. The home folder and `docker.sock` were not mounted.

## 5. Free space on C:

15 GB free of 476 GB.

## 6. Not verified at stage 1

- The 60 second timeout path (done in stage 2).
- npm script steps, JSON output, report page, and the six planned samples (stages 3 to 5).
- Known blind spots: environment variables, file links, folder listing, and code that waits for a sandbox.
- "No bad behaviour seen" does not prove a sample is safe.
- A build with no internet was not tried; `apt-get` inside the build needs the network.
