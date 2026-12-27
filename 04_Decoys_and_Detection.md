# 4. Decoys and detection

## Decoys (all fake)
| File | Imitates |
|---|---|
| `~/.env` | API keys |
| `~/.ssh/id_rsa` | SSH private key |
| `~/wallet.json` | Crypto wallet |

Ideas to add: fake browser profile, fake `.aws/credentials`. Never use real values.

## Monitoring with strace
strace shows the requests a program makes to Linux.

| Call | Tells you |
|---|---|
| `openat` | A file was opened or an attempt was made |
| `connect`, `sendto` | A network attempt |
| `execve` | A program was started |

`-f` follows child programs, so a script that starts another program is still watched.

## Blind spots
- Reading **environment variables** makes no system call, so strace cannot see it. The prototype passes no real ones in.
- A file opened through a shortcut (link) or a relative path may not match the decoy's name.
- Listing a folder without opening a decoy is not reported.

## Try the prototype
```bash
python3 traproom.py sample node steal.js
python3 traproom.py sample node clean.js
```
Result in my test: the first was HIGH RISK, the second showed no bad behaviour.

## Code
```python
"""TrapRoom prototype: run a command against decoy files and report what it touched.
Linux only. Needs strace. Use ONLY with harmless samples you wrote yourself."""
import os, re, subprocess, sys, tempfile

DECOYS = {
    ".env": "API_KEY=FAKE-TRAPROOM-0001\n",
    ".ssh/id_rsa": "FAKE PRIVATE KEY - TRAPROOM\n",
    "wallet.json": '{"seed": "fake fake fake"}\n',
}

def make_decoys(home):
    paths = {}
    for name, text in DECOYS.items():
        path = os.path.join(home, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        paths[path] = name
    return paths

def parse(log_text, decoys):
    read, network, programs = [], [], []
    for line in log_text.splitlines():
        m = re.search(r'openat\([^,]+, "([^"]+)"', line)
        if m and m.group(1) in decoys and decoys[m.group(1)] not in read:
            read.append(decoys[m.group(1)])
        m = re.search(r'sin6?_port=htons\((\d+)\).*?(?:inet_addr\("|inet_pton\(AF_INET6, ")([^"]+)"', line)
        if m and ("connect(" in line or "sendto(" in line):
            target = f"{m.group(2)} port {m.group(1)}"
            if target not in network:
                network.append(target)
        m = re.search(r'execve\("([^"]+)".*= 0$', line)
        if m and m.group(1) not in programs:
            programs.append(m.group(1))
    return read, network, programs

def run(folder, command):
    with tempfile.TemporaryDirectory() as home:
        decoys = make_decoys(home)
        log = os.path.join(home, "trace.log")
        env = {"PATH": os.environ["PATH"], "HOME": home}  # never pass real variables in
        try:
            subprocess.run(["strace", "-f", "-qq", "-s", "200", "-e",
                            "trace=openat,execve,connect,sendto", "-o", log] + command,
                           cwd=folder, env=env, timeout=60)
            finished = True
        except subprocess.TimeoutExpired:
            finished = False
        if not os.path.exists(log) or os.path.getsize(log) == 0:
            sys.exit("No trace recorded. Do not trust this run.")
        with open(log, errors="replace") as f:
            return parse(f.read(), decoys) + (finished,)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: python3 traproom.py <folder> <command...>")
    read, network, programs, finished = run(sys.argv[1], sys.argv[2:])
    print("\n--- TrapRoom report ---")
    print("Programs started :", programs)
    print("Decoys opened    :", read or "none")
    print("Connection tries :", network or "none")
    if not finished:
        print("Stopped after 60 seconds, so the run is incomplete.")
    if read and network:
        print("VERDICT: HIGH RISK - opened decoy files and tried to connect out")
    elif read or network:
        print("VERDICT: REVIEW")
    else:
        print("VERDICT: no bad behaviour seen (this does not mean safe)")
```
