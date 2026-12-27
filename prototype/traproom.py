"""TrapRoom prototype: run a command against decoy files and report what it touched.
Linux only. Needs strace. Use ONLY with harmless samples you wrote yourself."""
import os, re, signal, subprocess, sys, tempfile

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
        proc = subprocess.Popen(
            ["strace", "-f", "-qq", "-s", "200", "-e",
             "trace=openat,execve,connect,sendto", "-o", log] + command,
            cwd=folder, env=env, start_new_session=True)
        try:
            proc.wait(timeout=60)
            finished = True
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            finished = False
        if not os.path.exists(log) or os.path.getsize(log) == 0:
            sys.exit("No trace recorded. Do not trust this run.")
        with open(log, errors="replace") as f:
            return parse(f.read(), decoys) + (finished,)

def verdict(read, network, finished):
    signs = bool(read) + bool(network)
    if finished:
        if signs == 2:
            return "VERDICT: HIGH RISK - opened decoy files and tried to connect out"
        if signs == 1:
            return "VERDICT: REVIEW"
        return "VERDICT: no bad behaviour seen (this does not mean safe)"
    if signs == 2:
        return "VERDICT: HIGH RISK (incomplete run) - two signs seen, time ran out"
    if signs == 1:
        return "VERDICT: REVIEW (incomplete run) - one sign seen, time ran out"
    return "VERDICT: INCOMPLETE - time ran out, no sign seen"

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
    print(verdict(read, network, finished))
