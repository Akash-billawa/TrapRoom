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
CUSTOM_COMMAND = "Custom command"
SAMPLE_FOLDER = "sample"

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

STATIC_CSS = """
<style>
/* Warm editorial cream palette matching docs/assets/banner.png. Static only. */
:root {
  --tr-cream: #F7F3EC;
  --tr-card: #FCF9F4;
  --tr-tint: #EFE8DE;
  --tr-border: #DAD0C2;
  --tr-ink: #1F1B18;
  --tr-muted: #5C5349;
  --tr-faint: #7A6F63;
  --tr-terra: #B85035;
  --tr-terra-dark: #9A3F28;
  --tr-red-bg: #F8E9E7;
  --tr-red-border: #C97A72;
  --tr-red-ink: #8A261E;
  --tr-amber-bg: #FBF1E0;
  --tr-amber-border: #D4A154;
  --tr-amber-ink: #7F4E0C;
  --tr-inc-bg: #F1ECE4;
  --tr-inc-border: #B8AA93;
  --tr-inc-ink: #574D3F;
  --tr-blue-bg: #EAF1F6;
  --tr-blue-border: #86A8C4;
  --tr-blue-ink: #204A6B;
}

.stApp {
  background-color: var(--tr-cream);
  color: var(--tr-ink);
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
}

header[data-testid="stHeader"] {
  background-color: var(--tr-cream);
}

.block-container {
  max-width: 1180px;
  padding-top: 2.2rem;
  padding-bottom: 3rem;
  padding-left: 2rem;
  padding-right: 2rem;
}

/* Header */
.st-key-tr-header {
  border-bottom: 1px solid var(--tr-border);
  padding-bottom: 1.25rem;
  margin-bottom: 1.75rem;
}

.st-key-tr-header h1 {
  font-family: Georgia, "Times New Roman", serif !important;
  font-weight: 400 !important;
  font-size: 2.65rem !important;
  line-height: 1.12 !important;
  color: var(--tr-ink) !important;
  letter-spacing: -0.02em;
  margin: 0 0 0.35rem 0 !important;
  padding: 0 !important;
}

.st-key-tr-header [data-testid="stText"] {
  color: var(--tr-muted) !important;
  font-size: 1.05rem !important;
  line-height: 1.45 !important;
  margin: 0 !important;
}

/* Serif section headings */
h2, h3, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3 {
  font-family: Georgia, "Times New Roman", serif !important;
  font-weight: 400 !important;
  color: var(--tr-ink) !important;
  letter-spacing: -0.01em;
}

/* Eyebrow rule above controls */
.tr-eyebrow {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--tr-terra);
  margin-bottom: 0.2rem;
}

.tr-eyebrow::before {
  content: "";
  display: inline-block;
  width: 20px;
  height: 2px;
  background-color: var(--tr-terra);
  vertical-align: middle;
  margin-right: 8px;
  margin-bottom: 2px;
}

/* Controls card (left column) */
.st-key-tr-controls {
  background-color: var(--tr-card);
  border: 1px solid var(--tr-border);
  border-radius: 12px;
  padding: 1.4rem 1.35rem 1.25rem 1.35rem;
}

.st-key-tr-controls [data-testid="stWidgetLabel"] label,
.st-key-tr-controls [data-testid="stWidgetLabel"] p {
  color: var(--tr-ink) !important;
  font-weight: 600 !important;
  font-size: 0.88rem !important;
}

/* Primary action button */
.st-key-tr-controls .stButton,
.st-key-tr-controls [data-testid="stButton"],
.st-key-tr-controls [data-testid="stElementContainer"]:has([data-testid="stButton"]) {
  width: 100% !important;
}

.st-key-tr-controls .stButton > button,
.st-key-tr-controls button[kind="secondary"],
.st-key-tr-controls button[kind="primary"] {
  width: 100% !important;
  max-width: 100% !important;
  display: flex !important;
  justify-content: center !important;
  background-color: var(--tr-terra) !important;
  color: #FCF9F4 !important;
  border: 1px solid var(--tr-terra) !important;
  border-radius: 8px !important;
  padding: 0.65rem 1.1rem !important;
  font-weight: 600 !important;
  font-size: 0.95rem !important;
  margin-top: 0.5rem;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.st-key-tr-controls button[kind="secondary"]:hover:not(:disabled),
.st-key-tr-controls button[kind="primary"]:hover:not(:disabled) {
  background-color: var(--tr-terra-dark) !important;
  border-color: var(--tr-terra-dark) !important;
}

.st-key-tr-controls button:disabled {
  background-color: var(--tr-tint) !important;
  color: var(--tr-faint) !important;
  border-color: var(--tr-border) !important;
  cursor: not-allowed !important;
}

/* Quiet footnote inside controls */
.st-key-tr-note {
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--tr-border);
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
  font-size: 0.74rem;
  color: var(--tr-faint);
  line-height: 1.5;
}

/* Empty state (before a run) */
.st-key-tr-empty {
  background-color: var(--tr-card);
  border: 1px solid var(--tr-border);
  border-radius: 12px;
  padding: 1.8rem 1.75rem 1.6rem 1.75rem;
}

.st-key-tr-empty-steps {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
  margin: 0.8rem 0 1.2rem 0;
}

.tr-step-box {
  background-color: var(--tr-cream);
  border: 1px solid var(--tr-border);
  border-radius: 9px;
  padding: 1rem 0.95rem;
}

.tr-step-num {
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
  font-size: 0.72rem;
  color: var(--tr-terra);
  font-weight: 700;
  letter-spacing: 0.06em;
  margin-bottom: 0.35rem;
}

.tr-step-title {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.05rem;
  color: var(--tr-ink);
  margin-bottom: 0.25rem;
}

.tr-step-desc {
  font-size: 0.85rem;
  color: var(--tr-muted);
  line-height: 1.4;
}

/* Running banner */
.st-key-tr-running {
  background-color: var(--tr-card);
  border: 1px solid var(--tr-terra);
  border-radius: 12px;
  padding: 1.6rem 1.6rem;
}

.tr-running-title {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.35rem;
  color: var(--tr-ink);
  margin-bottom: 0.3rem;
}

.tr-running-desc {
  font-size: 0.94rem;
  color: var(--tr-muted);
  margin: 0;
}

/* Verdict cards: colour + word + icon */
.st-key-verdict-high-risk,
.st-key-verdict-review,
.st-key-verdict-incomplete,
.st-key-verdict-clean {
  border-radius: 12px;
  padding: 1.25rem 1.4rem 1.15rem 1.4rem;
  margin-bottom: 1.1rem;
  border-width: 1px;
  border-style: solid;
  border-left-width: 5px;
}

.st-key-verdict-high-risk {
  background-color: var(--tr-red-bg);
  border-color: var(--tr-red-border);
  border-left-color: var(--tr-red-ink);
}

.st-key-verdict-review {
  background-color: var(--tr-amber-bg);
  border-color: var(--tr-amber-border);
  border-left-color: var(--tr-amber-ink);
}

.st-key-verdict-incomplete {
  background-color: var(--tr-inc-bg);
  border-color: var(--tr-inc-border);
  border-left-color: var(--tr-inc-ink);
}

.st-key-verdict-clean {
  background-color: var(--tr-blue-bg);
  border-color: var(--tr-blue-border);
  border-left-color: var(--tr-blue-ink);
}

/* Flatten Streamlit alert chrome inside verdict card so the card is one surface */
.st-key-verdict-high-risk [data-testid="stAlert"],
.st-key-verdict-review [data-testid="stAlert"],
.st-key-verdict-incomplete [data-testid="stAlert"],
.st-key-verdict-clean [data-testid="stAlert"],
.st-key-verdict-high-risk [data-testid="stAlertContainer"],
.st-key-verdict-review [data-testid="stAlertContainer"],
.st-key-verdict-incomplete [data-testid="stAlertContainer"],
.st-key-verdict-clean [data-testid="stAlertContainer"],
.st-key-verdict-high-risk [data-testid^="stAlertContent"],
.st-key-verdict-review [data-testid^="stAlertContent"],
.st-key-verdict-incomplete [data-testid^="stAlertContent"],
.st-key-verdict-clean [data-testid^="stAlertContent"] {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
  margin: 0 !important;
}

.st-key-verdict-high-risk [data-testid="stAlert"],
.st-key-verdict-review [data-testid="stAlert"],
.st-key-verdict-incomplete [data-testid="stAlert"],
.st-key-verdict-clean [data-testid="stAlert"] {
  margin-bottom: 0.35rem !important;
}

.st-key-verdict-high-risk [data-testid="stAlert"] p,
.st-key-verdict-high-risk [data-testid="stAlert"] svg {
  color: var(--tr-red-ink) !important;
  fill: var(--tr-red-ink) !important;
}

.st-key-verdict-review [data-testid="stAlert"] p,
.st-key-verdict-review [data-testid="stAlert"] svg {
  color: var(--tr-amber-ink) !important;
  fill: var(--tr-amber-ink) !important;
}

.st-key-verdict-incomplete [data-testid="stAlert"] p,
.st-key-verdict-incomplete [data-testid="stAlert"] svg {
  color: var(--tr-inc-ink) !important;
  fill: var(--tr-inc-ink) !important;
}

.st-key-verdict-clean [data-testid="stAlert"] p,
.st-key-verdict-clean [data-testid="stAlert"] svg {
  color: var(--tr-blue-ink) !important;
  fill: var(--tr-blue-ink) !important;
}

.st-key-verdict-high-risk [data-testid="stAlert"] p,
.st-key-verdict-review [data-testid="stAlert"] p,
.st-key-verdict-incomplete [data-testid="stAlert"] p,
.st-key-verdict-clean [data-testid="stAlert"] p {
  font-family: Georgia, "Times New Roman", serif !important;
  font-size: 1.55rem !important;
  font-weight: 400 !important;
  letter-spacing: 0.01em;
  line-height: 1.25 !important;
}

.st-key-verdict-high-risk [data-testid="stAlert"] p::before {
  content: "▲";
  display: inline-block;
  margin-right: 0.5rem;
  font-family: "Segoe UI Symbol", system-ui, sans-serif;
  font-size: 1.15rem;
  vertical-align: 0.08em;
}

.st-key-verdict-review [data-testid="stAlert"] p::before {
  content: "◆";
  display: inline-block;
  margin-right: 0.5rem;
  font-family: "Segoe UI Symbol", system-ui, sans-serif;
  font-size: 1.15rem;
  vertical-align: 0.08em;
}

.st-key-verdict-incomplete [data-testid="stAlert"] p::before {
  content: "◐";
  display: inline-block;
  margin-right: 0.5rem;
  font-family: "Segoe UI Symbol", system-ui, sans-serif;
  font-size: 1.25rem;
  vertical-align: 0.02em;
}

.st-key-verdict-clean [data-testid="stAlert"] p::before {
  content: "○";
  display: inline-block;
  margin-right: 0.5rem;
  font-family: "Segoe UI Symbol", system-ui, sans-serif;
  font-size: 1.25rem;
  vertical-align: 0.02em;
}

.st-key-verdict-high-risk [data-testid="stText"],
.st-key-verdict-review [data-testid="stText"],
.st-key-verdict-incomplete [data-testid="stText"],
.st-key-verdict-clean [data-testid="stText"] {
  font-size: 0.96rem !important;
  color: var(--tr-ink) !important;
  margin-top: 0.1rem !important;
}

/* Metrics row cards */
.st-key-tr-metrics [data-testid="stMetric"] {
  background-color: var(--tr-card);
  border: 1px solid var(--tr-border);
  border-radius: 10px;
  padding: 0.85rem 0.95rem 0.75rem 0.95rem;
}

.st-key-tr-metrics [data-testid="stMetricLabel"] {
  color: var(--tr-muted) !important;
  font-size: 0.78rem !important;
  font-weight: 600 !important;
}

.st-key-tr-metrics [data-testid="stMetricValue"] {
  font-family: Georgia, "Times New Roman", serif !important;
  font-size: 1.75rem !important;
  color: var(--tr-ink) !important;
}

/* Subtle warning notice for partial runs below metrics */
.st-key-tr-partial [data-testid="stAlert"],
.st-key-tr-partial [data-testid="stAlertContainer"] {
  background-color: var(--tr-inc-bg) !important;
  border: 1px solid var(--tr-inc-border) !important;
  border-radius: 8px !important;
  color: var(--tr-inc-ink) !important;
}

.st-key-tr-partial [data-testid="stAlert"] {
  border: none !important;
  background: transparent !important;
}

.st-key-tr-partial [data-testid="stAlertContainer"] p,
.st-key-tr-partial [data-testid="stAlertContainer"] svg {
  color: var(--tr-inc-ink) !important;
  fill: var(--tr-inc-ink) !important;
}

/* Timeline container */
.st-key-tr-timeline {
  background-color: var(--tr-card);
  border: 1px solid var(--tr-border);
  border-radius: 12px;
  padding: 1.15rem 1.25rem 1rem 1.25rem;
  margin-top: 0.65rem;
  margin-bottom: 1rem;
}

.st-key-tr-timeline [data-testid="stDataFrame"] {
  border: 1px solid var(--tr-border);
  border-radius: 8px;
  overflow: hidden;
}

.tr-legend {
  font-size: 0.78rem;
  color: var(--tr-muted);
  margin-top: 0.45rem;
}

.tr-swatch-file,
.tr-swatch-net {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 2px;
  vertical-align: middle;
  margin-right: 4px;
  margin-left: 10px;
  border: 1px solid var(--tr-border);
}

.tr-swatch-file {
  background-color: var(--tr-red-bg);
  border-color: var(--tr-red-border);
  margin-left: 0;
}

.tr-swatch-net {
  background-color: var(--tr-amber-bg);
  border-color: var(--tr-amber-border);
}

/* Expanders & download button */
[data-testid="stExpander"] {
  background-color: var(--tr-card);
  border: 1px solid var(--tr-border) !important;
  border-radius: 10px !important;
  margin-bottom: 0.55rem;
}

[data-testid="stExpander"] summary {
  color: var(--tr-ink) !important;
  font-weight: 600 !important;
}

[data-testid="stDownloadButton"] button {
  background-color: var(--tr-card) !important;
  color: var(--tr-ink) !important;
  border: 1px solid var(--tr-border) !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}

[data-testid="stDownloadButton"] button:hover {
  border-color: var(--tr-terra) !important;
  color: var(--tr-terra) !important;
}

/* Narrow / phone width: stack columns cleanly */
@media (max-width: 900px) {
  .block-container {
    padding-top: 4.25rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
  }

  .st-key-tr-header h1 {
    font-size: 2rem !important;
  }

  [data-testid="stHorizontalBlock"] {
    flex-direction: column !important;
    gap: 1rem !important;
  }

  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    width: 100% !important;
    flex: 1 1 100% !important;
    min-width: 100% !important;
  }

  .st-key-tr-empty-steps {
    grid-template-columns: 1fr;
  }

  /* Keep the 4 metric tiles in a neat 2x2 grid on phones */
  .st-key-tr-metrics [data-testid="stHorizontalBlock"] {
    display: grid !important;
    grid-template-columns: repeat(2, 1fr) !important;
    gap: 0.65rem !important;
  }

  .st-key-tr-metrics [data-testid="stColumn"] {
    width: auto !important;
    min-width: 0 !important;
  }
}

/* Hide Streamlit footer chrome cleanly */
footer {
  visibility: hidden;
}
</style>
"""

EMPTY_STEPS_HTML = """
<div class="tr-eyebrow">Ready to run</div>
<div class="st-key-tr-empty-steps">
  <div class="tr-step-box">
    <div class="tr-step-num">01</div>
    <div class="tr-step-title">Pick</div>
    <div class="tr-step-desc">Choose an npm project or a command from the sample folder.</div>
  </div>
  <div class="tr-step-box">
    <div class="tr-step-num">02</div>
    <div class="tr-step-title">Run</div>
    <div class="tr-step-desc">Press Run in TrapRoom to start a closed container with no network.</div>
  </div>
  <div class="tr-step-box">
    <div class="tr-step-num">03</div>
    <div class="tr-step-title">Read the result</div>
    <div class="tr-step-desc">Check the verdict card, counts, timeline, and saved evidence.</div>
  </div>
</div>
"""

RUNNING_HTML = """
<div class="tr-eyebrow">Running</div>
<div class="tr-running-title">Running inside the sandbox...</div>
<p class="tr-running-desc">Wait for the container to finish. The button stays locked so you do not start two runs at once. A run stops after 60 seconds.</p>
"""

TIMELINE_LEGEND_HTML = """
<div class="tr-legend">
  <span class="tr-swatch-file"></span>Decoy file opened
  <span class="tr-swatch-net"></span>Network connection tried
</div>
"""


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


def inside_folder(real, limit):
    """True when the real path is the limit folder or inside it."""
    low = os.path.normcase(real)
    own = os.path.normcase(limit)
    return low == own or low.startswith(own + os.sep)


def sample_choices(mode, root=None):
    """Short names for the dropdown. Skip links that leave the sample folder."""
    base = os.path.realpath(root or SAMPLE_DIR)
    if not os.path.isdir(base):
        return []
    try:
        entries = sorted(os.listdir(base), key=str.lower)
    except OSError:
        return []
    names = []
    for name in entries:
        if name.startswith("."):
            continue
        full = os.path.join(base, name)
        if not inside_folder(os.path.realpath(full), base):
            continue
        if mode == "npm":
            pkg = os.path.join(full, "package.json")
            if not os.path.isdir(full) or not os.path.isfile(pkg):
                continue
            if not inside_folder(os.path.realpath(pkg), base):
                continue
            names.append(name)
        else:
            if os.path.isfile(full) and name.lower().endswith(".js"):
                names.append(name)
    return names


def sample_folders(root=None):
    """Folder dropdown: "sample" plus the folders directly inside it."""
    base = os.path.realpath(root or SAMPLE_DIR)
    names = [SAMPLE_FOLDER]
    if not os.path.isdir(base):
        return names
    try:
        entries = sorted(os.listdir(base), key=str.lower)
    except OSError:
        return names
    for name in entries:
        if name.startswith(".") or name == SAMPLE_FOLDER:
            continue
        full = os.path.join(base, name)
        if not os.path.isdir(full):
            continue
        if not inside_folder(os.path.realpath(full), base):
            continue
        names.append(name)
    return names


def js_choices(folder):
    """Script names directly in a folder. Links that leave the sample folder are skipped."""
    if not os.path.isdir(folder):
        return []
    try:
        entries = sorted(os.listdir(folder), key=str.lower)
    except OSError:
        return []
    names = []
    for name in entries:
        if name.startswith(".") or not name.lower().endswith(".js"):
            continue
        full = os.path.join(folder, name)
        if not os.path.isfile(full):
            continue
        if not inside_folder(os.path.realpath(full), SAMPLE_ROOT):
            continue
        names.append(name)
    return names


def command_reason(command_text):
    """Why a command text must not run, or None when it is allowed."""
    try:
        words = shlex.split(command_text, posix=True)
    except ValueError:
        return "The command has a quote that is not closed."
    if not words:
        return "Give a command to run."
    return None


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
        text = "Docker stopped with code " + str(done.returncode) + "."
        rows = [row for row in (done.stderr or "").splitlines() if row.strip()]
        if rows:
            text += "\n" + cut("\n".join(rows[-3:]), 600)
        return done.stdout, text, False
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


def verdict_style(label):
    """Container key for each fixed verdict label."""
    if label == "HIGH RISK":
        return "verdict-high-risk"
    if label == "REVIEW":
        return "verdict-review"
    if label == "NO BAD BEHAVIOUR SEEN":
        return "verdict-clean"
    return "verdict-incomplete"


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


def style_timeline_row(row):
    """Highlight decoy file reads and network connection attempts using static colors."""
    kind = str(row.get("Type", "")).strip().lower()
    if kind == "file":
        return ["background-color: #F8E9E7; color: #5E1D17; font-weight: 600;"] * len(row)
    if kind == "network":
        return ["background-color: #FBF1E0; color: #6B4209; font-weight: 600;"] * len(row)
    return ["background-color: #FCF9F4; color: #1F1B18;"] * len(row)


def render_verdict_card(label, level, summary, next_step, tail=""):
    """Render the top verdict card with fixed colour, word, and CSS icon."""
    card_key = verdict_style(label)
    with st.container(key=card_key):
        if level == "error":
            st.error(label)
        elif level == "warning":
            st.warning(label)
        else:
            st.info(label)
        st.text(summary)
        if next_step:
            st.text(next_step)
        if tail:
            st.text("Last lines of stderr:")
            st.text(tail)


def show_report(report, raw_json):
    label, level = verdict_label(cut(report.get("verdict"), 500))
    failed = report.get("failed_steps") or []
    if failed and level == "info":
        label, level = "INCOMPLETE", "warning"

    if label == "HIGH RISK":
        summary = "Opened decoy files and tried to connect out."
        next_step = "Do not run this project on your computer. Review Show evidence below."
    elif label == "REVIEW":
        summary = "One sign was seen."
        next_step = "Open Show evidence and check what triggered this sign."
    elif label == "INCOMPLETE":
        summary = reason_line(report)
        next_step = "This is not a clean result. Review failed steps or untraced parts below."
    else:
        summary = "This does not mean safe."
        next_step = "TrapRoom only watched four system calls during a short run."

    tail = stderr_tail(report) if failed else ""
    render_verdict_card(label, level, summary, next_step, tail=tail)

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

    with st.container(key="tr-metrics"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Decoy files", files)
        c2.metric("Connections", nets)
        c3.metric("Project programs", progs)
        c4.metric("Seconds", "{0:.1f}".format(seconds))

    if report.get("incomplete"):
        with st.container(key="tr-partial"):
            st.warning("This run is INCOMPLETE. Signs may be missing.")

    with st.container(key="tr-timeline"):
        st.subheader("Timeline")
        if npm_progs:
            st.text(
                "npm's own programs: " + str(npm_progs)
                + ". They are hidden from the timeline."
            )
        show_npm = False
        if report.get("mode") == "npm":
            show_npm = st.checkbox("Show npm's own programs in the timeline", value=False)
        visible = [
            e for e in events
            if show_npm or not (e.get("type") == "program" and e.get("source") == "npm")
        ]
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
            df = pd.DataFrame(rows, columns=["Time", "Step", "Type", "Target"])
            styled = df.style.apply(style_timeline_row, axis=1)
            st.dataframe(styled, hide_index=True, width="stretch")
            if any(r["Type"] in ("file", "network") for r in rows):
                st.markdown(TIMELINE_LEGEND_HTML, unsafe_allow_html=True)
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
    st.set_page_config(page_title="TrapRoom", layout="wide")
    st.markdown(STATIC_CSS, unsafe_allow_html=True)

    if not check_loopback():
        st.error("TrapRoom only serves on 127.0.0.1. Stop the server and start it again.")
        st.stop()

    with st.container(key="tr-header"):
        st.title("TrapRoom")
        st.text("See what a hidden install script really does.")

    left_col, right_col = st.columns([1.0, 1.85], gap="large")

    with left_col:
        with st.container(key="tr-controls"):
            st.markdown('<div class="tr-eyebrow">Sandbox controls</div>', unsafe_allow_html=True)
            mode_label = st.radio(
                "What do you run?", ["npm project", "command"],
                key="mode",
            )
            mode = "npm" if mode_label == "npm project" else "command"
            folder = None
            command = ""
            picked = ""
            can_run = False
            if mode == "npm":
                projects = sample_choices("npm")
                if projects:
                    default = DEFAULT_NPM if DEFAULT_NPM in projects else projects[0]
                    picked = st.selectbox(
                        "Sample folder", projects,
                        index=projects.index(default), key="npm_folder",
                    )
                    folder = os.path.join(SAMPLE_DIR, picked)
                    can_run = True
                else:
                    st.text("No sample found in prototype/sample.")
            else:
                folders = sample_folders()
                picked_folder = st.selectbox(
                    "Folder", folders, index=0, key="cmd_folder",
                )
                folder = (SAMPLE_DIR if picked_folder == SAMPLE_FOLDER
                          else os.path.join(SAMPLE_DIR, picked_folder))
                if st.session_state.get("_cmd_folder_seen") != folder:
                    st.session_state["_cmd_folder_seen"] = folder
                    st.session_state.pop("cmd_choice", None)
                    st.session_state.pop("cmd_custom", None)
                scripts = js_choices(folder)
                options = ["node " + name for name in scripts] + [CUSTOM_COMMAND]
                default_cmd = "node " + DEFAULT_COMMAND_FILE
                default_index = options.index(default_cmd) if default_cmd in options else 0
                picked = st.selectbox(
                    "Command", options, index=default_index, key="cmd_choice",
                )
                if picked == CUSTOM_COMMAND:
                    command = st.text_input(
                        "Custom command", key="cmd_custom",
                        placeholder="node clean.js",
                    ).strip()
                else:
                    command = picked
                can_run = True

            # A new pick makes the old result stale. Clear it so the page never shows
            # a report for another folder or command.
            sig = (mode, folder, picked, command if picked == CUSTOM_COMMAND else "")
            if st.session_state.get("pick_sig") != sig:
                st.session_state["pick_sig"] = sig
                st.session_state["result"] = None
                st.session_state["error"] = None
                st.session_state["timed_out"] = False

            button_slot = st.empty()
            submitted = button_slot.button("Run in TrapRoom", disabled=not can_run, key="run_btn")

            st.markdown(
                '<div class="st-key-tr-note">'
                'network: none · user: dev<br>'
                'read-only mount · 60 s limit'
                '</div>',
                unsafe_allow_html=True,
            )

    with right_col:
        result_slot = st.empty()

        if submitted and folder:
            button_slot.button("Running in sandbox...", disabled=True, key="run_btn_busy")
            with result_slot.container(key="tr-running"):
                st.markdown(RUNNING_HTML, unsafe_allow_html=True)

            reason = command_reason(command) if mode == "command" else None
            if reason is None:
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

            st.rerun()

        error = st.session_state.get("error")
        result = st.session_state.get("result")
        with result_slot.container():
            if error:
                next_step = "This is not a clean result. Fix the issue or try another sample."
                if st.session_state.get("timed_out"):
                    next_step = (
                        "The host stopped the container after " + str(HOST_TIMEOUT)
                        + " seconds. This is not a clean result."
                    )
                render_verdict_card("INCOMPLETE", "warning", cut(error), next_step)
            elif result:
                report, raw_json = result
                show_report(report, raw_json)
            else:
                with st.container(key="tr-empty"):
                    st.markdown(EMPTY_STEPS_HTML, unsafe_allow_html=True)
                    st.text("No run yet. Pick a folder and press Run in TrapRoom.")


if __name__ == "__main__":
    main()
