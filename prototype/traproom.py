"""TrapRoom prototype: run a command against decoy files and report what it touched.
Linux only. Needs strace. Use ONLY with harmless samples you wrote yourself."""
import json, os, re, shutil, signal, subprocess, sys, tempfile, time

TIMEOUT = 60
NPM_STEPS = ["preinstall", "install", "postinstall", "prepare", "start"]
NPM_FLAGS = [
    "--offline",
    "--no-audit",
    "--no-fund",
    "--no-update-notifier",
    "--no-progress",
]
NPM_ENV = {
    "NPM_CONFIG_OFFLINE": "true",
    "NPM_CONFIG_AUDIT": "false",
    "NPM_CONFIG_FUND": "false",
    "NPM_CONFIG_UPDATE_NOTIFIER": "false",
    "NPM_CONFIG_PROGRESS": "false",
    "CI": "1",
}
STRACE_CMD = [
    "strace", "-f", "-qq", "-s", "200", "-e",
    "trace=openat,execve,connect,sendto", "-o",
]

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

def run_traced(command, cwd, env, log, timeout):
    proc = subprocess.Popen(
        STRACE_CMD + [log] + command,
        cwd=cwd, env=env, start_new_session=True)
    try:
        returncode = proc.wait(timeout=timeout)
        finished = True
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        returncode = None
        finished = False
    return returncode, finished

def run(folder, command):
    with tempfile.TemporaryDirectory() as home:
        decoys = make_decoys(home)
        log = os.path.join(home, "trace.log")
        env = {"PATH": os.environ["PATH"], "HOME": home}  # never pass real variables in
        _, finished = run_traced(command, folder, env, log, TIMEOUT)
        if not os.path.exists(log) or os.path.getsize(log) == 0:
            sys.exit("No trace recorded. Do not trust this run.")
        with open(log, errors="replace") as f:
            return parse(f.read(), decoys) + (finished,)

def run_npm(source_folder):
    if not os.path.isdir(source_folder):
        sys.exit(f"Source folder not found: {source_folder}")
    with tempfile.TemporaryDirectory() as root:
        home = os.path.join(root, "home")
        os.makedirs(home)
        decoys = make_decoys(home)
        workdir = os.path.join(root, "project")
        shutil.copytree(source_folder, workdir, symlinks=True)
        env = {"PATH": os.environ["PATH"], "HOME": home}  # never pass real variables in
        env.update(NPM_ENV)

        steps_run = []
        steps_failed = []
        read = []
        network = []
        programs = []
        finished = True
        start = time.monotonic()

        for step in NPM_STEPS:
            remaining = TIMEOUT - (time.monotonic() - start)
            if remaining <= 0:
                finished = False
                break
            steps_run.append(step)
            log = os.path.join(root, f"trace-{step}.log")
            if step == "install":
                command = ["npm", "install", "--ignore-scripts"] + NPM_FLAGS
            else:
                command = ["npm", "run", step, "--if-present"] + NPM_FLAGS
            returncode, step_finished = run_traced(command, workdir, env, log, remaining)
            if not os.path.exists(log) or os.path.getsize(log) == 0:
                sys.exit(f"No trace recorded for step {step}. Do not trust this run.")
            if step == "install" and step_finished and returncode == 0:
                pkg_path = os.path.join(workdir, "package.json")
                try:
                    with open(pkg_path, encoding="utf-8") as f:
                        pkg = json.load(f)
                    if not isinstance(pkg, dict):
                        raise ValueError("package.json must be a JSON object")
                except (OSError, json.JSONDecodeError, ValueError):
                    returncode = 1
                    pkg = None
                install_script = None
                if isinstance(pkg, dict):
                    scripts = pkg.get("scripts")
                    if isinstance(scripts, dict):
                        value = scripts.get("install")
                        if isinstance(value, str) and value.strip():
                            install_script = value
                if install_script is not None:
                    remaining = TIMEOUT - (time.monotonic() - start)
                    if remaining <= 0:
                        step_finished = False
                    else:
                        script_env = dict(env)
                        script_env["PATH"] = (
                            os.path.join(workdir, "node_modules", ".bin") + ":" + env["PATH"]
                        )
                        script_log = os.path.join(root, f"trace-{step}-script.log")
                        returncode, step_finished = run_traced(
                            ["sh", "-c", install_script], workdir, script_env, script_log, remaining
                        )
                        if not os.path.exists(script_log) or os.path.getsize(script_log) == 0:
                            sys.exit(f"No trace recorded for step {step}. Do not trust this run.")
                        with open(script_log, "rb") as sf, open(log, "ab") as lf:
                            lf.write(sf.read())
                        os.remove(script_log)
            with open(log, errors="replace") as f:
                step_read, step_network, step_programs = parse(f.read(), decoys)
            for item in step_read:
                entry = (item, step)
                if entry not in read:
                    read.append(entry)
            for item in step_network:
                entry = (item, step)
                if entry not in network:
                    network.append(entry)
            for prog in step_programs:
                if prog not in programs:
                    programs.append(prog)
            if not step_finished:
                finished = False
                break
            if returncode != 0:
                steps_failed.append((step, returncode))

        return steps_run, steps_failed, read, network, programs, finished

def format_step_items(items):
    if not items:
        return "none"
    return "[" + ", ".join(f"'{item}' at {step}" for item, step in items) + "]"

def format_failed(steps_failed):
    if not steps_failed:
        return "none"
    return "[" + ", ".join(f"'{step}' (exit {code})" for step, code in steps_failed) + "]"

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

def npm_verdict(read, network, finished, steps_failed):
    signs = bool(read) + bool(network)
    if finished and not steps_failed:
        if signs == 2:
            return "VERDICT: HIGH RISK - opened decoy files and tried to connect out"
        if signs == 1:
            return "VERDICT: REVIEW"
        return "VERDICT: no bad behaviour seen (this does not mean safe)"
    reason = "time ran out" if not finished else f"step {steps_failed[0][0]} failed"
    if signs == 2:
        return f"VERDICT: HIGH RISK (incomplete run) - two signs seen; {reason}"
    if signs == 1:
        return f"VERDICT: REVIEW (incomplete run) - one sign seen; {reason}"
    return f"VERDICT: INCOMPLETE - {reason}, no sign seen"

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--npm":
        if len(sys.argv) != 3:
            sys.exit("usage: python3 traproom.py --npm <source-folder>")
        steps_run, steps_failed, read, network, programs, finished = run_npm(sys.argv[2])
        print("\n--- TrapRoom report ---")
        print("Steps run        :", steps_run)
        print("Steps failed     :", format_failed(steps_failed))
        print("Programs started :", programs)
        print("Decoys opened    :", format_step_items(read))
        print("Connection tries :", format_step_items(network))
        if not finished:
            print("Stopped after 60 seconds, so the run is incomplete.")
        print(npm_verdict(read, network, finished, steps_failed))
    else:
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
