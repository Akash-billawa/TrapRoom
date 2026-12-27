"""TrapRoom prototype: run a command against decoy files and print a JSON report on stdout.
Linux only. Needs strace. Use ONLY with harmless samples you wrote yourself."""
from datetime import datetime, timezone
import json, os, re, shutil, signal, subprocess, sys, tempfile, time

TIMEOUT = 60
OUTPUT_LIMIT = 4000
NPM_STEPS = ["preinstall", "install", "postinstall", "prepare", "start"]
DEP_STEPS = ("preinstall", "install", "postinstall")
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
    "strace", "-f", "-qq", "-ttt", "-s", "200", "-e",
    "trace=openat,execve,connect,sendto", "-o",
]
LIMITATIONS = [
    "The sample and TrapRoom run as the same user (dev), so a hostile sample can change or delete the trace log or temp files.",
    "TrapRoom cannot prove the trace log was not changed.",
    "Only openat, execve, connect and sendto syscalls are traced.",
    "The container has no network, so only connection tries are recorded.",
    "Only preinstall, install and postinstall scripts of one level of file: dependencies are run.",
    "A nested file: dependency (a file: dependency that has its own file: dependencies) is not traced. A run with one is INCOMPLETE.",
    "In command mode, a non-zero exit code makes the run INCOMPLETE, even when no sign was seen.",
    "A local dependency given as a tarball is not traced, so such a run is INCOMPLETE.",
    "Programs that npm or TrapRoom start are marked source npm; other programs are marked source project. This is a label by order, not a proof of who started what.",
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

def load_json_object(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError, ValueError):
        return None

def get_script(scripts, name):
    value = scripts.get(name)
    if isinstance(value, str) and value.strip():
        return value
    return None

def parse(log_text, decoys, step, mark_toolchain=False):
    events = []
    seen = set()
    tool_seen = {"node": False, "sh": False}
    for line in log_text.splitlines():
        tm = re.match(r'^\s*\d+\s+(\d+)\.(\d+)\s+(.*)', line)
        if not tm:
            continue
        sec = int(tm.group(1))
        usec = int(tm.group(2).ljust(6, "0")[:6])
        rest = tm.group(3)
        ts = sec * 1_000_000 + usec
        iso_time = (
            datetime.fromtimestamp(sec, timezone.utc)
            .replace(microsecond=usec)
            .strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        )

        def add_event(event_type, target, source="project"):
            key = (event_type, step, target, source if event_type == "program" else "")
            if key not in seen:
                seen.add(key)
                events.append({
                    "time": iso_time,
                    "step": step,
                    "type": event_type,
                    "target": target,
                    "source": source,
                    "_ts": ts,
                })

        m = re.search(r'openat\([^,]+, "([^"]+)"', rest)
        if m and m.group(1) in decoys:
            add_event("file", decoys[m.group(1)])
        m = re.search(r'sin6?_port=htons\((\d+)\).*?(?:inet_addr\("|inet_pton\(AF_INET6, ")([^"]+)"', rest)
        if m and ("connect(" in rest or "sendto(" in rest):
            add_event("network", f"{m.group(2)} port {m.group(1)}")
        m = re.search(r'execve\("([^"]+)".*= 0$', rest)
        if m:
            path = m.group(1)
            base = os.path.basename(path)
            source = "project"
            if mark_toolchain:
                if base in ("npm", "npx"):
                    source = "npm"
                elif base in ("node", "nodejs") and not tool_seen["node"]:
                    tool_seen["node"] = True
                    source = "npm"
                elif base in ("sh", "dash", "bash") and not tool_seen["sh"]:
                    tool_seen["sh"] = True
                    source = "npm"
            add_event("program", path, source)
    return events

def finalize_events(events):
    ordered = sorted(events, key=lambda e: e["_ts"])
    seen = set()
    result = []
    for event in ordered:
        source = event.get("source", "project") if event["type"] == "program" else ""
        key = (event["type"], event["step"], event["target"], source)
        if key in seen:
            continue
        seen.add(key)
        item = {
            "time": event["time"],
            "step": event["step"],
            "type": event["type"],
            "target": event["target"],
        }
        if event["type"] == "program":
            item["source"] = source
        result.append(item)
    return result

def read_output(paths):
    text = ""
    truncated = False
    for path in paths:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            needed = OUTPUT_LIMIT + 1 - len(text)
            if needed <= 0:
                if os.path.getsize(path) > 0:
                    truncated = True
                break
            text += f.read(needed)
            if len(text) > OUTPUT_LIMIT:
                text = text[:OUTPUT_LIMIT]
                truncated = True
                break
    if truncated:
        text += "\n[output cut]"
    return text

def run_traced(command, cwd, env, log, timeout, stdout_path, stderr_path):
    with open(stdout_path, "wb") as out_f, open(stderr_path, "wb") as err_f:
        proc = subprocess.Popen(
            STRACE_CMD + [log] + command,
            cwd=cwd,
            env=env,
            stdout=out_f,
            stderr=err_f,
            start_new_session=True,
        )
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

def run_step_trace(command, cwd, env, log, stdout_path, stderr_path, timeout, decoys, step_label, stdout_paths, stderr_paths, mark_toolchain=True):
    returncode, step_finished = run_traced(
        command, cwd, env, log, timeout, stdout_path, stderr_path
    )
    stdout_paths.append(stdout_path)
    stderr_paths.append(stderr_path)
    if not os.path.exists(log) or os.path.getsize(log) == 0:
        sys.exit(f"No trace recorded for step {step_label}. Do not trust this run.")
    with open(log, errors="replace") as f:
        step_events = parse(f.read(), decoys, step_label, mark_toolchain)
    return returncode, step_finished, step_events

def is_local_spec(spec):
    """True for a dependency given as a path: file:, ./ , ../ , / or C:/"""
    if spec.startswith(("file:", "./", "../", ".\\", "..\\", "/")):
        return True
    return re.match(r"^[A-Za-z]:[\\/]", spec) is not None

def nested_file_deps(pkg):
    deps = pkg.get("dependencies")
    if not isinstance(deps, dict):
        return []
    return [
        name for name, spec in deps.items()
        if isinstance(spec, str) and spec.startswith("file:")
    ]

def run_file_deps(pkg, workdir, env, root, start, decoys, next_trace, stdout_paths, stderr_paths, events, steps_failed, untraced):
    deps = pkg.get("dependencies")
    if not isinstance(deps, dict):
        return True, False
    finished = True
    ran_any = False
    for dep_name, dep_spec in deps.items():
        if not (isinstance(dep_spec, str) and is_local_spec(dep_spec)):
            continue
        dep_label = f"install (dependency {dep_name})"
        raw = dep_spec[len("file:"):] if dep_spec.startswith("file:") else dep_spec
        dep_dir = os.path.normpath(os.path.join(workdir, raw))
        if not os.path.isdir(dep_dir):
            untraced.append(
                f"local dependency {dep_name} ({dep_spec}) is not a folder, so its "
                "install scripts are not traced (for example a tarball)"
            )
            continue
        dep_pkg = load_json_object(os.path.join(dep_dir, "package.json"))
        if dep_pkg is None:
            steps_failed.append({"step": dep_label, "exit": 1})
            continue
        nested = nested_file_deps(dep_pkg)
        if nested:
            untraced.append(
                f"file dependency {dep_name} has a nested file dependency "
                f"({', '.join(nested)}), whose install scripts are not traced"
            )
        dep_scripts = dep_pkg.get("scripts") if isinstance(dep_pkg.get("scripts"), dict) else {}
        for hook in DEP_STEPS:
            hook_script = get_script(dep_scripts, hook)
            if hook_script is None:
                continue
            remaining = TIMEOUT - (time.monotonic() - start)
            if remaining <= 0:
                finished = False
                break
            ran_any = True
            dep_env = dict(env)
            dep_env["PATH"] = (
                os.path.join(dep_dir, "node_modules", ".bin")
                + ":"
                + os.path.join(workdir, "node_modules", ".bin")
                + ":"
                + env["PATH"]
            )
            trace_id = next_trace()
            log = os.path.join(root, f"trace-{trace_id}.log")
            out_path = os.path.join(root, f"stdout-{trace_id}.log")
            err_path = os.path.join(root, f"stderr-{trace_id}.log")
            dep_rc, dep_finished, dep_events = run_step_trace(
                ["sh", "-c", hook_script], dep_dir, dep_env, log, out_path, err_path,
                remaining, decoys, dep_label, stdout_paths, stderr_paths,
            )
            events.extend(dep_events)
            if not dep_finished:
                finished = False
                break
            if dep_rc != 0:
                steps_failed.append({"step": dep_label, "exit": dep_rc})
        if not finished:
            break
    return finished, ran_any

def build_report(mode, target, verdict_text, incomplete, failed_steps, steps_run, duration_seconds, events, sample_output, untraced):
    return {
        "tool": "TrapRoom",
        "mode": mode,
        "target": target,
        "verdict": verdict_text,
        "incomplete": incomplete,
        "failed_steps": failed_steps,
        "steps_run": steps_run,
        "duration_seconds": round(duration_seconds, 3),
        "events": events,
        "sample_output": sample_output,
        "untraced": list(untraced),
        "limitations": list(LIMITATIONS),
    }

def run(folder, command):
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as root:
        home = os.path.join(root, "home")
        os.makedirs(home)
        decoys = make_decoys(home)
        log = os.path.join(root, "trace.log")
        out_path = os.path.join(root, "stdout.log")
        err_path = os.path.join(root, "stderr.log")
        env = {"PATH": os.environ["PATH"], "HOME": home}  # never pass real variables in
        returncode, finished = run_traced(command, folder, env, log, TIMEOUT, out_path, err_path)
        if not os.path.exists(log) or os.path.getsize(log) == 0:
            sys.exit("No trace recorded. Do not trust this run.")
        with open(log, errors="replace") as f:
            events = finalize_events(parse(f.read(), decoys, "run"))
        sample_output = {
            "stdout": read_output([out_path]),
            "stderr": read_output([err_path]),
        }
    duration = time.monotonic() - start
    read = [e for e in events if e["type"] == "file"]
    network = [e for e in events if e["type"] == "network"]
    verdict_text = verdict(read, network, finished, returncode)
    failed_steps = (
        [] if returncode in (0, None) else [{"step": "run", "exit": returncode}]
    )
    incomplete = not (finished and returncode == 0)
    return build_report(
        "command", folder, verdict_text, incomplete, failed_steps, ["run"],
        duration, events, sample_output, [],
    )

def run_npm(source_folder):
    if not os.path.isdir(source_folder):
        sys.exit(f"Source folder not found: {source_folder}")
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as root:
        home = os.path.join(root, "home")
        os.makedirs(home)
        decoys = make_decoys(home)
        workdir = os.path.join(root, "project")
        shutil.copytree(source_folder, workdir, symlinks=True)
        env = {"PATH": os.environ["PATH"], "HOME": home}  # never pass real variables in
        env.update(NPM_ENV)

        pkg = load_json_object(os.path.join(workdir, "package.json")) or {}
        scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}

        steps_run = []
        steps_failed = []
        untraced = []
        events = []
        stdout_paths = []
        stderr_paths = []
        finished = True
        ran_project = False
        trace_count = 0

        def next_trace():
            nonlocal trace_count
            trace_count += 1
            return trace_count

        for step in NPM_STEPS:
            remaining = TIMEOUT - (time.monotonic() - start)
            if remaining <= 0:
                finished = False
                break
            steps_run.append(step)
            step_label = step
            if step == "install":
                command = ["npm", "install", "--ignore-scripts"] + NPM_FLAGS
            elif (
                step == "start"
                and get_script(scripts, "start") is None
                and os.path.isfile(os.path.join(workdir, "server.js"))
            ):
                step_label = "start (server.js)"
                command = ["node", "server.js"]
                ran_project = True
            else:
                command = ["npm", "run", step, "--if-present"] + NPM_FLAGS
                if get_script(scripts, step) is not None:
                    ran_project = True

            trace_id = next_trace()
            log = os.path.join(root, f"trace-{trace_id}.log")
            out_path = os.path.join(root, f"stdout-{trace_id}.log")
            err_path = os.path.join(root, f"stderr-{trace_id}.log")
            returncode, step_finished, step_events = run_step_trace(
                command, workdir, env, log, out_path, err_path,
                remaining, decoys, step_label, stdout_paths, stderr_paths,
            )
            events.extend(step_events)

            if step == "install" and step_finished and returncode == 0:
                install_script = get_script(scripts, "install")
                if install_script is not None:
                    remaining = TIMEOUT - (time.monotonic() - start)
                    if remaining <= 0:
                        step_finished = False
                    else:
                        ran_project = True
                        script_env = dict(env)
                        script_env["PATH"] = (
                            os.path.join(workdir, "node_modules", ".bin") + ":" + env["PATH"]
                        )
                        trace_id = next_trace()
                        log = os.path.join(root, f"trace-{trace_id}.log")
                        out_path = os.path.join(root, f"stdout-{trace_id}.log")
                        err_path = os.path.join(root, f"stderr-{trace_id}.log")
                        returncode, step_finished, script_events = run_step_trace(
                            ["sh", "-c", install_script], workdir, script_env, log, out_path, err_path,
                            remaining, decoys, step_label, stdout_paths, stderr_paths,
                        )
                        events.extend(script_events)

                if step_finished and returncode == 0:
                    deps_finished, deps_ran = run_file_deps(
                        pkg, workdir, env, root, start, decoys, next_trace,
                        stdout_paths, stderr_paths, events, steps_failed, untraced,
                    )
                    if deps_ran:
                        ran_project = True
                    if not deps_finished:
                        step_finished = False

            if not step_finished:
                finished = False
                break
            if returncode != 0:
                steps_failed.append({"step": step_label, "exit": returncode})

        sample_output = {
            "stdout": read_output(stdout_paths),
            "stderr": read_output(stderr_paths),
        }

    duration = time.monotonic() - start
    events = finalize_events(events)
    read = [e for e in events if e["type"] == "file"]
    network = [e for e in events if e["type"] == "network"]
    verdict_text = npm_verdict(read, network, finished, steps_failed, ran_project, untraced)
    incomplete = not (finished and not steps_failed and not untraced and ran_project)
    return build_report(
        "npm", source_folder, verdict_text, incomplete, steps_failed, steps_run,
        duration, events, sample_output, untraced,
    )

def verdict(read, network, finished, returncode):
    signs = bool(read) + bool(network)
    if finished and returncode == 0:
        if signs == 2:
            return "VERDICT: HIGH RISK - opened decoy files and tried to connect out"
        if signs == 1:
            return "VERDICT: REVIEW"
        return "VERDICT: no bad behaviour seen (this does not mean safe)"
    if not finished:
        if signs == 2:
            return "VERDICT: HIGH RISK (incomplete run) - two signs seen, time ran out"
        if signs == 1:
            return "VERDICT: REVIEW (incomplete run) - one sign seen, time ran out"
        return "VERDICT: INCOMPLETE - time ran out, no sign seen"
    reason = f"the command exited with code {returncode}"
    if signs == 2:
        return f"VERDICT: HIGH RISK (incomplete run) - two signs seen; {reason}"
    if signs == 1:
        return f"VERDICT: REVIEW (incomplete run) - one sign seen; {reason}"
    return f"VERDICT: INCOMPLETE - {reason}, no sign seen"

def npm_verdict(read, network, finished, steps_failed, ran_project, untraced):
    signs = bool(read) + bool(network)
    if finished and not steps_failed and not untraced and ran_project:
        if signs == 2:
            return "VERDICT: HIGH RISK - opened decoy files and tried to connect out"
        if signs == 1:
            return "VERDICT: REVIEW"
        return "VERDICT: no bad behaviour seen (this does not mean safe)"
    if not finished:
        reason = "time ran out"
    elif steps_failed:
        reason = f"step {steps_failed[0]['step']} failed"
    elif untraced:
        reason = f"not all run: {untraced[0]}"
    else:
        reason = "no project script ran"
    if signs == 2:
        return f"VERDICT: HIGH RISK (incomplete run) - two signs seen; {reason}"
    if signs == 1:
        return f"VERDICT: REVIEW (incomplete run) - one sign seen; {reason}"
    return f"VERDICT: INCOMPLETE - {reason}, no sign seen"

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--npm":
        if len(sys.argv) != 3:
            sys.exit("usage: python3 traproom.py --npm <source-folder>")
        report = run_npm(sys.argv[2])
    else:
        if len(sys.argv) < 3:
            sys.exit("usage: python3 traproom.py <folder> <command...>")
        report = run(sys.argv[1], sys.argv[2:])
    print(json.dumps(report, indent=2))
