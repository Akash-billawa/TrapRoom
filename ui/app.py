"""TrapRoom report page (Streamlit).

The page starts the sandbox container and reads its JSON report.
It never runs project code on the host.
It shows sample text as plain text only.
"""
import datetime
import json
import os
import shlex
import subprocess

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_DIR = os.path.join(ROOT, "prototype", "sample")
SAMPLE_ROOT = os.path.realpath(SAMPLE_DIR)
IMAGE = os.environ.get("TRAPROOM_IMAGE", "traproom:v1")
DOCKER = shlex.split(os.environ.get("TRAPROOM_DOCKER", "docker"))
HOST_TIMEOUT = float(os.environ.get("TRAPROOM_HOST_TIMEOUT", "90"))
MAX_TEXT = 4000
MAX_TIMELINE = 200
STDERR_LINES = 6
STDERR_LIMIT = 800
DEFAULT_NPM = "interview_task"
DEFAULT_COMMAND_FILE = "clean.js"

DOCKER_FLAGS = [
    "--rm",
    "--network", "none",
    "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges",
    "--memory", "512m",
    "--pids-limit", "200",
]
REQUIRED_KEYS = {
    "tool", "mode", "target", "verdict", "incomplete", "failed_steps",
    "steps_run", "duration_seconds", "events", "sample_output", "limitations",
}


def check_loopback():
    """Stop when the server does not listen on this machine only."""
    try:
        from streamlit import config as st_config
        address = st_config.get_option("server.address")
    except Exception:
        return True
    return address in ("127.0.0.1", "localhost", "::1")


def bad_path_reason(raw):
    """Return why a folder must not be mounted, or None when it is allowed."""
    if not raw.strip():
        return "Give a folder to mount."
    path = os.path.abspath(raw.strip())
    if not os.path.isdir(path):
        return "That path is not a folder: " + path
    real = os.path.realpath(path)
    home = os.path.realpath(os.path.expanduser("~"))
    drive, tail = os.path.splitdrive(real)
    if tail.strip("\\/") == "":
        return "Refused: that is a drive root. Pick a sample folder."
    if os.path.normcase(real) == os.path.normcase(home):
        return "Refused: that is your home folder."
    if os.path.normcase(home).startswith(os.path.normcase(real) + os.sep):
        return "Refused: that folder holds your home folder. Pick a sample folder."
    if os.path.normcase(real) != os.path.normcase(SAMPLE_ROOT) and not (
        os.path.normcase(real).startswith(os.path.normcase(SAMPLE_ROOT) + os.sep)
    ):
        return "Refused: pick a folder inside " + SAMPLE_ROOT + "."
    return None


def sample_choices(mode, root=None):
    """Short names for the dropdown. Skip links that leave the sample folder."""
    base = os.path.realpath(root or SAMPLE_DIR)
    if not os.path.isdir(base):
        return []
    try:
        entries = sorted(os.listdir(base), key=str.lower)
    except OSError:
        return []
    own = os.path.normcase(base)
    names = []
    for name in entries:
        if name.startswith("."):
            continue
        full = os.path.join(base, name)
        real = os.path.realpath(full)
        low = os.path.normcase(real)
        if low != own and not low.startswith(own + os.sep):
            continue
        if mode == "npm":
            pkg = os.path.join(full, "package.json")
            if not os.path.isdir(full) or not os.path.isfile(pkg):
                continue
            pkg_real = os.path.normcase(os.path.realpath(pkg))
            if not pkg_real.startswith(own + os.sep):
                continue
            names.append(name)
        else:
            if os.path.isfile(full) and name.lower().endswith(".js"):
                names.append(name)
    return names


def missing_local_file(folder, command_text):
    """Name the file when "node <file>" points at a file that is not in the folder."""
    try:
        words = shlex.split(command_text, posix=True)
    except ValueError:
        return None
    if len(words) < 2:
        return None
    if os.path.basename(words[0]).lower() not in ("node", "nodejs"):
        return None
    name = words[1]
    if not name.lower().endswith((".js", ".mjs", ".cjs")):
        return None
    if os.path.isabs(name) or "/" in name or "\\" in name:
        return None
    if os.path.isfile(os.path.join(folder, name)):
        return None
    return name


def build_command(mode, folder, command_text):
    args = DOCKER + ["run"] + DOCKER_FLAGS
    if mode == "npm":
        args += ["-v", folder + ":/src:ro", IMAGE,
                 "python3", "/opt/traproom.py", "--npm", "/src"]
        return args
    words = shlex.split(command_text, posix=True)
    args += ["-v", folder + ":/work:ro", "-w", "/work", IMAGE,
             "python3", "/opt/traproom.py", "/work"] + words
    return args


def run_container(mode, folder, command_text):
    """Start the container. Return (stdout, error, timed_out)."""
    args = build_command(mode, folder, command_text)
    try:
        done = subprocess.run(
            args, capture_output=True, text=True, timeout=HOST_TIMEOUT,
            encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        return "", "Docker was not found. Start Docker Desktop.", False
    except subprocess.TimeoutExpired:
        return "", "The container did not answer in time.", True
    except OSError as err:
        return "", "TrapRoom could not start Docker: " + str(err), False
    if done.returncode != 0:
        return done.stdout, "Docker stopped with code " + str(done.returncode) + ".", False
    return done.stdout, None, False


def parse_report(text):
    """Return (report, error). The report must be exactly one JSON object."""
    stripped = text.lstrip()
    try:
        data, end = json.JSONDecoder().raw_decode(stripped)
    except ValueError:
        return None, "TrapRoom did not print valid JSON."
    if stripped[end:].strip():
        return None, "TrapRoom printed more than one JSON value."
    if not isinstance(data, dict) or not REQUIRED_KEYS <= set(data):
        return None, "TrapRoom JSON is missing keys."
    if not isinstance(data.get("events"), list):
        return None, "TrapRoom JSON has no event list."
    if not isinstance(data.get("sample_output"), dict):
        return None, "TrapRoom JSON has no sample output."
    return data, None


def cut(value, limit=MAX_TEXT):
    """Limit a text and mark the cut. The text stays plain."""
    text = "" if value is None else str(value)
    if len(text) > limit:
        return text[:limit] + "\n[cut]"
    return text


def verdict_label(verdict):
    """Return a fixed label and a level for the verdict."""
    head = verdict.upper()
    if "HIGH RISK" in head:
        return "HIGH RISK", "error"
    if head.startswith("VERDICT: REVIEW"):
        return "REVIEW", "warning"
    if "INCOMPLETE" in head:
        return "INCOMPLETE", "warning"
    if "NO BAD BEHAVIOUR SEEN" in head:
        return "NO BAD BEHAVIOUR SEEN", "info"
    return "UNKNOWN", "warning"


def seconds_offsets(events):
    """Turn event times into seconds after the first event."""
    stamps = []
    for event in events:
        try:
            raw = str(event.get("time", "")).replace("Z", "+00:00")
            stamps.append(datetime.datetime.fromisoformat(raw))
        except ValueError:
            stamps.append(None)
    known = [stamp for stamp in stamps if stamp is not None]
    base = min(known) if known else None
    result = []
    for stamp in stamps:
        if stamp is None or base is None:
            result.append("")
        else:
            result.append("+{0:.2f} s".format((stamp - base).total_seconds()))
    return result


def reason_line(report):
    """The verdict without its label, so the box is not repeated."""
    text = cut(report.get("verdict"), 500)
    if text.startswith("VERDICT: "):
        text = text[len("VERDICT: "):]
    for word in ("INCOMPLETE - ", "INCOMPLETE "):
        if text.startswith(word):
            text = text[len(word):]
            break
    return text


def stderr_tail(report):
    """The last lines of sample stderr, as plain text."""
    out = report.get("sample_output") or {}
    text = "" if out.get("stderr") is None else str(out.get("stderr"))
    rows = [row for row in text.splitlines() if row.strip()]
    if not rows:
        return ""
    return cut("\n".join(rows[-STDERR_LINES:]), STDERR_LIMIT)


def failed_step_line(step):
    """Readable text for one failed step."""
    if isinstance(step, dict):
        name = step.get("step")
        code = step.get("exit")
        if name is None:
            return "A step failed: " + cut(step, 200)
        if code is None:
            return "Step " + str(name) + " failed"
        return "Step " + str(name) + " failed (exit code " + str(code) + ")"
    return "A step failed: " + cut(step, 200)


def show_report(report, raw_json):
    label, level = verdict_label(cut(report.get("verdict"), 500))
    failed = report.get("failed_steps") or []
    if failed and level == "info":
        label, level = "INCOMPLETE", "warning"
    if level == "error":
        st.error(label)
    elif level == "warning":
        st.warning(label)
    else:
        st.info(label)
    if label == "HIGH RISK":
        st.text("Opened decoy files and tried to connect out.")
    elif label == "REVIEW":
        st.text("One sign was seen.")
    elif label == "INCOMPLETE":
        st.text(reason_line(report))
    else:
        st.text("This does not mean safe.")
    tail = stderr_tail(report)
    if failed and tail:
        st.text("Last lines of stderr:")
        st.text(tail)

    events = report.get("events") or []
    files = sum(1 for e in events if e.get("type") == "file")
    nets = sum(1 for e in events if e.get("type") == "network")
    npm_progs = sum(
        1 for e in events if e.get("type") == "program" and e.get("source") == "npm"
    )
    progs = sum(
        1 for e in events if e.get("type") == "program" and e.get("source") != "npm"
    )
    try:
        seconds = float(report.get("duration_seconds") or 0)
    except (TypeError, ValueError):
        seconds = 0.0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Decoy files", files)
    c2.metric("Connections", nets)
    c3.metric("Project programs", progs)
    c4.metric("Seconds", "{0:.1f}".format(seconds))
    if npm_progs:
        st.text(
            "npm's own programs: " + str(npm_progs)
            + ". They are hidden from the timeline."
        )

    if report.get("incomplete"):
        st.warning("This run is INCOMPLETE. Signs may be missing.")

    show_npm = False
    if report.get("mode") == "npm":
        show_npm = st.checkbox("Show npm's own programs in the timeline", value=False)
    visible = [
        e for e in events
        if show_npm or not (e.get("type") == "program" and e.get("source") == "npm")
    ]

    st.subheader("Timeline")
    if not visible:
        st.text("No event was seen.")
    offsets = seconds_offsets(visible)
    rows = []
    for event, offset in zip(visible[:MAX_TIMELINE], offsets[:MAX_TIMELINE]):
        rows.append({
            "Time": offset,
            "Step": cut(event.get("step"), 60),
            "Type": cut(event.get("type"), 20),
            "Target": cut(event.get("target"), 200),
        })
    if rows:
        st.dataframe(
            pd.DataFrame(rows, columns=["Time", "Step", "Type", "Target"]),
            hide_index=True, use_container_width=True,
        )
    if len(visible) > MAX_TIMELINE:
        st.text("More events follow. Download the report to see all.")

    if failed:
        st.subheader("Failed steps")
        for step in failed:
            st.text(cut(failed_step_line(step), 400))

    untraced = report.get("untraced") or []
    if untraced:
        st.subheader("Not traced")
        for item in untraced:
            st.text(cut(item))

    with st.expander("Show evidence"):
        out = report.get("sample_output") or {}
        st.text("sample stdout:")
        st.text(cut(out.get("stdout")))
        st.text("sample stderr:")
        st.text(cut(out.get("stderr")))
        st.text("steps run: " + cut(", ".join(report.get("steps_run") or []), 300))
        st.text("raw report:")
        st.code(cut(raw_json, MAX_TEXT * 4), language="json")

    with st.expander("What this means"):
        for line in report.get("limitations") or []:
            st.text(cut(line))

    st.download_button(
        "Download report (JSON)", data=raw_json,
        file_name="traproom_report.json", mime="application/json",
    )


def main():
    st.set_page_config(page_title="TrapRoom", layout="centered")
    st.markdown(
        "<style>.block-container{max-width: 880px; margin: 0 auto;}"
        " h1{text-align: center;}</style>",
        unsafe_allow_html=True,
    )
    if not check_loopback():
        st.error("TrapRoom only serves on 127.0.0.1. Stop the server and start it again.")
        st.stop()

    st.title("TrapRoom")
    st.text("Run a sample in the sandbox and read what it did.")

    mode_label = st.radio("What do you run?", ["npm project", "command"])
    mode = "npm" if mode_label == "npm project" else "command"
    choices = sample_choices(mode)
    folder = None
    command = ""
    with st.form("run"):
        if choices:
            default = DEFAULT_NPM if mode == "npm" else DEFAULT_COMMAND_FILE
            index = choices.index(default) if default in choices else 0
            if mode == "npm":
                picked = st.selectbox("Sample folder", choices, index=index)
                folder = os.path.join(SAMPLE_DIR, picked)
            else:
                picked = st.selectbox("Script file (runs node <file>)", choices, index=index)
                folder = SAMPLE_DIR
                command = "node " + picked
        else:
            st.text("No sample found in prototype/sample.")
        submitted = st.form_submit_button(
            "Run in TrapRoom", disabled=not choices
        )

    if submitted and folder:
        reason = bad_path_reason(folder)
        missing = None if reason else missing_local_file(folder, command)
        if missing:
            reason = ("File not found: " + missing + " is not in "
                      + os.path.abspath(folder.strip()) + ".")
        if reason:
            st.session_state["result"] = None
            st.session_state["error"] = reason
            st.session_state["timed_out"] = False
        else:
            with st.spinner("Running in the sandbox..."):
                stdout, error, timed_out = run_container(mode, folder, command)
            if error:
                st.session_state["result"] = None
                st.session_state["error"] = error
                st.session_state["timed_out"] = timed_out
            else:
                report, parse_error = parse_report(stdout)
                st.session_state["timed_out"] = False
                if parse_error:
                    st.session_state["result"] = None
                    st.session_state["error"] = parse_error
                else:
                    st.session_state["result"] = (report, stdout)
                    st.session_state["error"] = None

    error = st.session_state.get("error")
    result = st.session_state.get("result")
    if error:
        st.warning("INCOMPLETE")
        st.text(cut(error))
        if st.session_state.get("timed_out"):
            st.text("The host stopped the container after " + str(HOST_TIMEOUT) + " seconds.")
        st.text("This is not a clean result.")
    elif result:
        report, raw_json = result
        show_report(report, raw_json)
    else:
        st.info("No run yet. Pick a folder and press Run in TrapRoom.")


if __name__ == "__main__":
    main()
