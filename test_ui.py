"""Check the TrapRoom page with Streamlit's AppTest. Runs the real container."""
import os
import sys

from streamlit.testing.v1 import AppTest

APP = os.path.join("ui", "app.py")
SAMPLE = os.path.abspath(os.path.join("prototype", "sample"))
HOME = os.path.expanduser("~")
fails = []


def texts(at):
    parts = [element.value for element in at.text]
    for element in at.dataframe:
        frame = element.value
        for row in frame.itertuples(index=False):
            parts.append("  ".join(str(cell) for cell in row))
    return "\n".join(parts)


def shown(at):
    parts = [texts(at)]
    for group in (at.error, at.warning, at.info, at.success):
        parts += [element.value for element in group]
    return "\n".join(parts)


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok:
        fails.append(name)


def fresh(**env):
    old = dict(os.environ)
    os.environ["STREAMLIT_SERVER_ADDRESS"] = "127.0.0.1"
    os.environ.update({k: str(v) for k, v in env.items()})
    at = AppTest.from_file(APP, default_timeout=180)
    return at, old


def restore(old):
    os.environ.clear()
    os.environ.update(old)


# 1. Page loads with no run
at, old = fresh()
at.run()
check("load", not at.exception, "no exception, shows: " + shown(at).strip()[:80])
check("npm mode has one box", len(at.text_input) == 1,
      str(len(at.text_input)) + " text inputs in npm mode")
restore(old)

# 1b. Command box only in command mode, with its own defaults
at, old = fresh()
at.run()
check("npm default folder", at.text_input[0].value == os.path.join(SAMPLE, "npm_clean"),
      at.text_input[0].value)
at.radio[0].set_value("command")
at.run()
check("command mode has two boxes", len(at.text_input) == 2,
      str(len(at.text_input)) + " text inputs in command mode")
check("command default folder", at.text_input[0].value == SAMPLE,
      at.text_input[0].value)
check("command default command", at.text_input[1].value == "node clean.js",
      at.text_input[1].value)
restore(old)

# 1c. "node <file>" with a file that is not in the folder: no container
marker = os.path.abspath("called.marker")
if os.path.exists(marker):
    os.remove(marker)
stub = os.path.abspath("stub_marker.py").replace("\\", "/")
with open(stub, "w") as f:
    f.write("import sys\n")
    f.write("open(r'" + marker.replace("\\", "\\\\") + "', 'w').write('1')\n")
    f.write("sys.exit(1)\n")
at, old = fresh(TRAPROOM_DOCKER=sys.executable.replace("\\", "/") + " " + stub)
at.run()
at.radio[0].set_value("command")
at.run()
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
at.text_input[1].set_value("node index.js")
at.button[0].click()
at.run()
out = shown(at)
check("file not found shown", "File not found" in out and "index.js" in out,
      out.replace("\n", " | ")[:140])
check("file not found is INCOMPLETE", "INCOMPLETE" in out
      and "NO BAD BEHAVIOUR SEEN" not in out, "verdict box seen")
check("file not found starts no container", not os.path.exists(marker),
      "marker file made: " + str(os.path.exists(marker)))
restore(old)
os.remove(stub)
if os.path.exists(marker):
    os.remove(marker)

# 1d. A failing command shows the last lines of stderr
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
at.text_input[0].set_value(SAMPLE)
at.text_input[1].set_value("node fail.js")
at.button[0].click()
at.run()
out = shown(at)
check("failed run is INCOMPLETE", "INCOMPLETE" in out
      and "NO BAD BEHAVIOUR SEEN" not in out, out.replace("\n", " | ")[:120])
check("stderr tail shown", "Last lines of stderr:" in texts(at)
      and "sample failed: the job did not finish" in texts(at),
      texts(at).replace("\n", " | ")[:160])
check("failed step in words", "Step run failed (exit code 3)" in texts(at),
      texts(at).replace("\n", " | ")[:160])
check("no raw step dict", "{'step':" not in texts(at), "raw dict gone")
check("no npm checkbox in command mode", len(at.checkbox) == 0,
      str(len(at.checkbox)) + " checkboxes")
restore(old)

# 2. Refused paths
for label, path, want in [
    ("home folder", HOME, "your home folder"),
    ("home parent", os.path.dirname(HOME), "holds your home folder"),
    ("drive root", os.path.splitdrive(HOME)[0] + os.sep, "drive root"),
    ("home .ssh", os.path.join(HOME, ".ssh"), "inside"),
    ("outside sample", os.path.abspath("ui"), "inside"),
]:
    at, old = fresh()
    at.run()
    at.text_input[0].set_value(path)
    at.button[0].click()
    at.run()
    out = shown(at)
    check("refuse " + label, want in out and "INCOMPLETE" in out,
          path + " -> " + out.replace("\n", " | ")[:140])
    restore(old)

# 3. Clean npm sample
at, old = fresh()
at.run()
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
at.button[0].click()
at.run()
out = shown(at)
check("clean run", "NO BAD BEHAVIOUR SEEN" in out and not at.error,
      out.replace("\n", " | ")[:120])
check("clean line kept", "This does not mean safe." in texts(at), texts(at)[:80])
check("verdict shown once", texts(at).count("VERDICT:") == 0,
      "old verdict line removed")
check("npm programs hidden", "npm's own programs" in texts(at)
      and "/usr/local/bin/npm" not in texts(at),
      texts(at).splitlines()[0] if texts(at) else "no text")
check("timeline has plus times", "+0.00 s" in texts(at), "found +0.00 s")
check("timeline table", len(at.dataframe) == 1
      and list(at.dataframe[0].value.columns) == ["Time", "Step", "Type", "Target"],
      "columns: " + str(list(at.dataframe[0].value.columns)) if len(at.dataframe) else "no table")
at.checkbox[0].check()
at.run()
check("npm programs shown", "/usr/local/bin/npm" in texts(at),
      "timeline after tick: " + str(texts(at).count("/usr/local/bin/npm")) + " npm lines")
restore(old)

# 4. Bad command sample
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
at.text_input[0].set_value(SAMPLE)
at.text_input[1].set_value("node steal.js")
at.button[0].click()
at.run()
out = shown(at)
check("bad run", "HIGH RISK" in out and "192.0.2.1 port 4444" in out,
      out.replace("\n", " | ")[:160])
check("bad line", "Opened decoy files and tried to connect out." in texts(at),
      texts(at)[:80])
restore(old)

# 5. Duration has one decimal
at, old = fresh()
at.run()
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
at.button[0].click()
at.run()
seconds = [m.value for m in at.metric if m.label == "Seconds"]
check("duration one decimal", bool(seconds) and len(seconds[0].split(".")[-1]) == 1,
      "Seconds metric: " + str(seconds))
restore(old)

# 6. Docker error
at, old = fresh(TRAPROOM_IMAGE="traproom:no-such-image")
at.run()
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
at.button[0].click()
at.run()
out = shown(at)
check("docker error", "INCOMPLETE" in out and "Docker stopped with code" in out,
      out.replace("\n", " | ")[:160])
restore(old)

# 7. Host timeout
at, old = fresh(TRAPROOM_HOST_TIMEOUT="2")
at.run()
at.radio[0].set_value("command")
at.run()
at.text_input[0].set_value(SAMPLE)
at.text_input[1].set_value("node slow.js")
at.button[0].click()
at.run()
out = shown(at)
check("host timeout", "INCOMPLETE" in out and "did not answer in time" in out,
      out.replace("\n", " | ")[:160])
restore(old)

# 8. Invalid JSON from the container
stub = os.path.abspath("stub_docker.py").replace("\\", "/")
with open(stub, "w") as f:
    f.write("print('this is not json')\n")
at, old = fresh(
    TRAPROOM_DOCKER=sys.executable.replace("\\", "/") + " " + stub
)
at.run()
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
at.button[0].click()
at.run()
out = shown(at)
check("invalid json", "INCOMPLETE" in out and "valid JSON" in out,
      out.replace("\n", " | ")[:160])
restore(old)
os.remove(stub)

print("\nFAILURES: " + str(len(fails)) + (" -> " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
