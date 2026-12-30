# Code walkthrough

Two files do the work: `prototype/traproom.py` (498 lines) and `ui/app.py`
(282 lines). This page explains them in simple English, then lists likely viva
questions.

---

## Part 1: `prototype/traproom.py`

This file runs inside the container. It makes the fake home folder, starts each
step under strace, reads the trace, decides the verdict, and prints one JSON
object on stdout.

### 1.1 Settings at the top

| Name | Value | Why |
|---|---|---|
| `TIMEOUT` | 60 | One budget for the whole run, in seconds |
| `OUTPUT_LIMIT` | 4000 | Longest sample output that is kept |
| `NPM_STEPS` | `preinstall, install, postinstall, prepare, start` | The npm steps to run, in order |
| `DEP_STEPS` | `preinstall, install, postinstall` | The scripts to run for a `file:` dependency |
| `NPM_FLAGS` | `--offline --no-audit --no-fund ...` | npm must not go to the network |
| `STRACE_CMD` | `strace -f -qq -ttt -s 200 -e trace=openat,execve,connect,sendto -o` | The exact trace command |
| `DECOYS` | `.env`, `.ssh/id_rsa`, `wallet.json` | The three fake files |
| `LIMITATIONS` | list of strings | Copied into every report, so a reader always sees the weak points |

### 1.2 `make_decoys(home)`

Writes the three fake files into a fresh home folder and returns a map from
full path to short name (`/tmp/xxx/home/.env` -> `.env`). A later match on
`openat` can then say `.env` instead of the long temporary path.

### 1.3 `parse(log_text, decoys, step, mark_toolchain)`

Reads the trace text, line by line. Each line looks like:

```
1234  1759001234.567890 openat(3, "/tmp/xxx/home/.env", O_RDONLY) = 3
```

- The first number is the process id, from `-f`.
- The second is the time, from `-ttt`. Two numbers: seconds and
  microseconds.
- The rest is the call.

The code makes an ISO time, then checks three patterns:

| Pattern | Event |
|---|---|
| `openat(..., "<path>"` where the path is a decoy | `file` with the short name |
| `connect` or `sendto` with a port and an address | `network` with "address port N" |
| `execve("<path>"` that returns 0 | `program` with the path |

`add_event()` keeps the first event for each
`(type, step, target, source)` inside one step.

`mark_toolchain` is true for npm steps. Then the first `node` and the first
`sh`, and every `npm` or `npx`, are marked `source: npm`. Later programs are
marked `source: project`. This is a label by order, not proof. The report says
so in its limitations.

### 1.4 `finalize_events(events)`

Sorts all events from all steps by the numeric trace time, so the order is the
real order. It then drops duplicates across steps with the same key, and drops
the internal `_ts` field.

### 1.5 `read_output(paths)`

Joins the stdout files of all steps, and the stderr files, up to
`OUTPUT_LIMIT` characters. If more was written, it adds `[output cut]`.

### 1.6 `run_traced(...)`

Starts `strace ... command` with a new session (`start_new_session=True`), and
waits with a timeout. On timeout it sends `SIGKILL` to the whole process
group, so a forked child cannot keep running. It returns the exit code and a
"finished" flag. The sample's stdout and stderr go to separate files, so they
can never mix with TrapRoom's JSON.

### 1.7 `run_step_trace(...)`

Runs one step, then reads its trace file. If a step produced no trace at all,
the tool stops with an error: "No trace recorded ... Do not trust this run."
That is a fail-closed rule.

### 1.8 `is_local_spec`, `nested_file_deps`, `run_file_deps`

`is_local_spec()` is true for a dependency written as a path: `file:...`,
`./...`, `../...`, `/...` or `C:/...`.

`run_file_deps()` walks the top-level dependencies:

- A local path that is not a folder (a tarball) cannot be traced. It adds a
  line to `untraced`, which makes the run INCOMPLETE.
- A folder with `package.json`: if it has its own `file:` dependencies, they
  are not traced either. Also added to `untraced`.
- Then the dependency's `preinstall`, `install` and `postinstall` scripts are
  run under strace, one by one, with the step label
  `install (dependency <name>)`.

### 1.9 `build_report(...)`

Builds the JSON object with these keys: `tool`, `mode`, `target`, `verdict`,
`incomplete`, `failed_steps`, `steps_run`, `duration_seconds`, `events`,
`sample_output`, `untraced`, `limitations`.

### 1.10 `run(folder, command)` (command mode)

1. Makes a temporary folder and a fake home with decoys.
2. Traces the command you gave, in the folder you gave.
3. Parses the trace with `step="run"`.
4. Builds the verdict.

A finished command with exit code 0 uses the normal rules. Any other exit code
makes the run INCOMPLETE, and the code goes into `failed_steps`.

### 1.11 `run_npm(source_folder)` (npm mode)

1. Copies the read-only source folder to a writable temporary folder.
2. Sets `HOME` to the fake home and npm to offline mode.
3. For each name in `NPM_STEPS`: work out how many seconds are left, then run
   and trace that step.
   - `install` first runs `npm install --ignore-scripts` (no package scripts
     run), then the project's own `scripts.install` once through `sh -c`.
   - `start` falls back to `node server.js` when there is no `start` script
     and a `server.js` file exists. Its step label is `start (server.js)`.
4. After a good install, calls `run_file_deps()`.
5. Judges with `npm_verdict()`. A good run needs all three: finished, no failed
   step, no `untraced` item, and at least one project script ran. Otherwise it
   is INCOMPLETE with the first reason.

### 1.12 `verdict()` and `npm_verdict()`

Both count the signs: decoy opened (yes/no) and connection tried (yes/no).

- Two signs and a clean run: `HIGH RISK`.
- One sign and a clean run: `REVIEW`.
- No sign and a clean run: `no bad behaviour seen (this does not mean safe)`.
- Otherwise: `INCOMPLETE`, or a `HIGH RISK`/`REVIEW` line marked
  "(incomplete run)", with the reason at the end.

### 1.13 The command line

```
python3 /opt/traproom.py --npm /src        # npm mode
python3 /opt/traproom.py /work node x.js   # command mode
```

The last line of the file prints `json.dumps(report, indent=2)`, so stdout has
exactly one JSON object and nothing else.

---

## Part 2: `ui/app.py`

This file runs on the host. It never runs project code. It builds one `docker
run` command, checks the answer, and shows it as plain text.

### 2.1 Settings

- `ROOT`, `SAMPLE_DIR`, `SAMPLE_ROOT`: where the samples are.
- `IMAGE`, `DOCKER`, `HOST_TIMEOUT`: defaults `traproom:v1`, `docker`, 90
  seconds. Test-only environment variables can change them.
- `DOCKER_FLAGS`: the same flags as the terminal command.
- `REQUIRED_KEYS`: the JSON keys the page will not work without.

### 2.2 `check_loopback()`

Reads the Streamlit setting `server.address`. If it is not `127.0.0.1`,
`localhost` or `::1`, the page shows an error and stops. So the page cannot be
served to other machines by accident.

### 2.3 `bad_path_reason(raw)`

Returns a reason or `None`:

1. Empty or not a folder: refuse.
2. Drive root (`C:\`): refuse.
3. The home folder: refuse.
4. A folder that holds the home folder: refuse.
5. Any folder outside `C:\TrapRoom\prototype\sample`: refuse.

### 2.4 `build_command()` and `run_container()`

`build_command()` makes the `docker run` list: flags, then either the npm
mount (`/src:ro`) or the command mount (`/work:ro`, `-w /work`). The command
text is split with `shlex.split`.

`run_container()` runs it with `subprocess.run(..., timeout=HOST_TIMEOUT)`.
Three failures are caught: Docker not found, the host timeout, and any other
OS error. A non-zero exit from Docker is also an error. Each one becomes
INCOMPLETE text in the page.

### 2.5 `parse_report(text)`

Uses `json.JSONDecoder().raw_decode()` and then checks that nothing else
follows. It also checks that all `REQUIRED_KEYS` are there. Anything else is
"TrapRoom did not print valid JSON" and shows as INCOMPLETE.

### 2.6 `show_report()`

1. Badge from `verdict_label()`: fixed words only, so untrusted text cannot
   act as Markdown.
2. The full verdict with `st.text()`.
3. Four counts: decoy files, connections, project programs, seconds.
4. A line for npm's own programs, hidden until the tick box.
5. The timeline: `time  step  type  target`, plain text, at most 200 lines.
6. Failed steps and untraced items.
7. "Show evidence": sample stdout and stderr, the steps, and the raw JSON.
8. "What this means": the limitations.
9. A download button for the JSON.

`cut()` keeps every string short and adds `[cut]`.

### 2.7 `main()`

Draws the title and a form. When the form is sent, it checks the path, runs the
container, parses the answer, and keeps the result in `st.session_state`. The
form and the report are redrawn on every Streamlit rerun, so the container is
started only when the button is pressed.

---

## Part 3: Likely viva questions and answers

**What is strace?**
A Linux tool that records the system calls a program makes, such as opening a
file or starting a program. TrapRoom records four calls.

**Why not just use antivirus?**
Antivirus matches known bad files. A new assignment has no known signature.
TrapRoom shows behaviour instead. Both together are better.

**Why not only read the code?**
Reading helps, but code can be scrambled or run from an editor task. Running it
shows what it does. Running has blind spots too, so the report lists them.

**Why decoy files?**
Opening a fake wallet or key file is a clear warning sign, and nothing real is
at risk.

**Why is the network off if you want to see exfiltration?**
With the network off, the sample cannot send anything. TrapRoom records the
*attempt* to connect, which is enough to warn the user.

**How do you know the sample did not reach my files?**
The container mounts only the sample folder, read-only. The home folder and the
Docker socket are not mounted. The sample runs as user `dev`, not root.

**Why not run as root?**
Root inside a container can do more. A normal user is one more wall.

**How does the 60-second limit work?**
`subprocess.Popen(..., start_new_session=True)`, then `wait(timeout=60)`. On a
timeout, `os.killpg(proc.pid, SIGKILL)` kills the whole group, so forked
children die too.

**What happens if the run times out but a decoy was opened?**
The verdict is `REVIEW (incomplete run)` or `HIGH RISK (incomplete run)`. It is
never "no bad behaviour seen".

**Why JSON instead of plain text?**
The page needs a stable shape to read. One JSON object on stdout is easy to
check, and a wrong or partial object becomes INCOMPLETE.

**Why do you de-duplicate events?**
A program may read `.env` many times. One line per step is easier to read. The
cost is that repeats are hidden, and the report says so.

**Why a `source` field on programs?**
npm starts node, sh and npm itself for every step. Counting those made a clean
project look busy. The page shows project programs alone and hides npm's own.

**How do you know the page does not run the sample?**
The page only builds a `docker run` command. All execution happens in the
container. The page tests use a stub instead of Docker to prove the error path
works, and the app has no other `subprocess` call.

**Why bind to 127.0.0.1?**
The page shows file paths and sample output. If it listened on all addresses,
another machine could use it. The page also stops when the address is not
loopback.

**Why is sample output shown as plain text?**
Sample output and file names are untrusted. A name could contain HTML or
Markdown. `st.text()` shows the characters and nothing else.

**What does INCOMPLETE mean exactly?**
The run is not a full run: time ran out, a step failed, the command exited
non-zero, no project script ran, or a part of the run was not traced. The
message names the case.

**Which parts are not traced?**
A nested `file:` dependency, a local tarball dependency, and anything outside
the four traced system calls.

**Why only one level of `file:` dependencies?**
Deeper nesting was out of scope. The build closes the hole by marking the run
INCOMPLETE instead of following it.

**Is this new?**
No. Sandbox behaviour analysis is old work, and OpenSSF Package Analysis runs
packages in a sandbox. The small part here is a decoy-based check for one
interview assignment, for one person.

**What did you test, and how?**
23 samples in the latest full retest, each with the expected verdict and an
empty stderr. The stage 6 set was also run twice against a `--no-cache` image:
same verdicts and same events, times differed. 65 page checks with Streamlit
`AppTest`, including a missing image, a host timeout, bad JSON and refused
folders. 24 more checks click the running page in a real Chrome window, with
real mouse clicks and typed keys.

**What are the biggest weaknesses?**
The sample and the tool share a user, so a hostile sample could edit the trace.
The sample can also wait, stay quiet, or detect the sandbox. The tool never
claims the code is safe.

**What would you do next?**
Run the sample as a different user, make the trace append-only, trace more
system calls, follow deeper dependencies, and add a fake network server that
records what the sample tried to send.
