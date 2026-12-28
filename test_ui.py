"""Check the TrapRoom page with Streamlit's AppTest. Runs the real container."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

from streamlit.testing.v1 import AppTest

APP = os.path.join("ui", "app.py")
SAMPLE = os.path.abspath(os.path.join("prototype", "sample"))
HOME = os.path.expanduser("~")
fails = []


def load_app():
    """Import the page module without running main()."""
    old = dict(os.environ)
    os.environ["STREAMLIT_SERVER_ADDRESS"] = "127.0.0.1"
    spec = importlib.util.spec_from_file_location("traproom_app", APP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    os.environ.clear()
    os.environ.update(old)
    return module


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


def pick(at, name):
    for box in at.selectbox:
        if name in list(box.options):
            box.set_value(name)
            return True
    return False


# 1. Page loads with no run. Folder is a dropdown, not a text box.
at, old = fresh()
at.run()
check("load", not at.exception, "no exception, shows: " + shown(at).strip()[:80])
check("npm mode has one dropdown", len(at.selectbox) == 1 and len(at.text_input) == 0,
      str(len(at.selectbox)) + " dropdowns, " + str(len(at.text_input)) + " text inputs")
check("npm default is interview_task", at.selectbox[0].value == "interview_task",
      str(at.selectbox[0].value))
opts = list(at.selectbox[0].options)
check("npm lists projects with package.json",
      "interview_task" in opts and "npm_clean" in opts
      and not any(os.sep in o or "/" in o for o in opts),
      "options: " + ", ".join(opts))
restore(old)

# 1b. Command mode: one dropdown of .js files, default clean.js
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
check("command mode has one dropdown", len(at.selectbox) == 1 and len(at.text_input) == 0,
      str(len(at.selectbox)) + " dropdowns, " + str(len(at.text_input)) + " text inputs")
check("command default is clean.js", at.selectbox[0].value == "clean.js",
      str(at.selectbox[0].value))
cmd_opts = list(at.selectbox[0].options)
check("command lists only .js files directly in sample",
      "clean.js" in cmd_opts and "fail.js" in cmd_opts and "npm_clean" not in cmd_opts
      and all(o.endswith(".js") and "/" not in o for o in cmd_opts),
      "options: " + ", ".join(cmd_opts))
restore(old)

# 1c. Path checks still refuse bad folders, and missing files are named
app = load_app()
for label, path, want in [
    ("home folder", HOME, "your home folder"),
    ("home parent", os.path.dirname(HOME), "holds your home folder"),
    ("drive root", os.path.splitdrive(HOME)[0] + os.sep, "drive root"),
    ("home .ssh", os.path.join(HOME, ".ssh"), "inside"),
    ("outside sample", os.path.abspath("ui"), "inside"),
]:
    got = app.bad_path_reason(path)
    check("refuse " + label, got is not None and want in got,
          path + " -> " + str(got))
check("sample folder is allowed", app.bad_path_reason(os.path.join(SAMPLE, "npm_clean")) is None,
      "npm_clean allowed")
check("missing file is named",
      app.missing_local_file(SAMPLE, "node index.js") == "index.js"
      and app.missing_local_file(SAMPLE, "node clean.js") is None,
      "missing_local_file works")

# 1d. Links and junctions that point outside the sample folder are skipped
tmp = tempfile.mkdtemp(prefix="traproom_link_")
try:
    root = os.path.join(tmp, "sample")
    outside = os.path.join(tmp, "outside")
    os.makedirs(os.path.join(root, "good"))
    os.makedirs(outside)
    for folder in (os.path.join(root, "good"), outside):
        with open(os.path.join(folder, "package.json"), "w") as f:
            f.write('{"name": "x"}\n')
    with open(os.path.join(root, "good.js"), "w") as f:
        f.write("1;\n")
    with open(os.path.join(outside, "secret.js"), "w") as f:
        f.write("1;\n")
    link = os.path.join(root, "escape")
    made = False
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", link, outside],
            capture_output=True, text=True,
        )
        made = result.returncode == 0
    else:
        try:
            os.symlink(outside, link)
            made = True
        except OSError:
            made = False
    check("outside link fixture made", made, "junction in temp folder")
    if made:
        npm_names = app.sample_choices("npm", root=root)
        check("npm skips outside junction", npm_names == ["good"], str(npm_names))
    if made and os.name != "nt":
        file_link = os.path.join(root, "escape.js")
        os.symlink(os.path.join(outside, "secret.js"), file_link)
        js_names = app.sample_choices("command", root=root)
        check("command skips outside file link", js_names == ["good.js"], str(js_names))
    elif made:
        # A file symlink needs extra rights on Windows. Check the filter on a
        # plain fixture at least: only direct .js files are listed.
        js_names = app.sample_choices("command", root=root)
        check("command lists direct .js only", "good.js" in js_names and "good" not in js_names,
              str(js_names))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# 1e. A new project appears in the dropdown after a page refresh
new_proj = os.path.join(SAMPLE, "_zz_ui_refresh_test")
try:
    if os.path.exists(new_proj):
        shutil.rmtree(new_proj)
    os.makedirs(new_proj)
    with open(os.path.join(new_proj, "package.json"), "w") as f:
        f.write('{"name": "zz", "version": "1.0.0"}\n')
    at, old = fresh()
    at.run()
    check("new project appears after refresh",
          "_zz_ui_refresh_test" in list(at.selectbox[0].options),
          "options: " + ", ".join(at.selectbox[0].options))
    check("default stays interview_task", at.selectbox[0].value == "interview_task",
          str(at.selectbox[0].value))
    restore(old)
finally:
    shutil.rmtree(new_proj, ignore_errors=True)

# 1f. A failing command shows the last lines of stderr
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "fail.js")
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

# 2. Clean npm sample
at, old = fresh()
at.run()
pick(at, "npm_clean")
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

# 3. Bad command sample
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "steal.js")
at.button[0].click()
at.run()
out = shown(at)
check("bad run", "HIGH RISK" in out and "192.0.2.1 port 4444" in out,
      out.replace("\n", " | ")[:160])
check("bad line", "Opened decoy files and tried to connect out." in texts(at),
      texts(at)[:80])
restore(old)

# 4. Duration has one decimal
at, old = fresh()
at.run()
pick(at, "npm_clean")
at.button[0].click()
at.run()
seconds = [m.value for m in at.metric if m.label == "Seconds"]
check("duration one decimal", bool(seconds) and len(seconds[0].split(".")[-1]) == 1,
      "Seconds metric: " + str(seconds))
restore(old)

# 5. Docker error
at, old = fresh(TRAPROOM_IMAGE="traproom:no-such-image")
at.run()
pick(at, "npm_clean")
at.button[0].click()
at.run()
out = shown(at)
check("docker error", "INCOMPLETE" in out and "Docker stopped with code" in out,
      out.replace("\n", " | ")[:160])
restore(old)

# 6. Host timeout
at, old = fresh(TRAPROOM_HOST_TIMEOUT="2")
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "slow.js")
at.button[0].click()
at.run()
out = shown(at)
check("host timeout", "INCOMPLETE" in out and "did not answer in time" in out,
      out.replace("\n", " | ")[:160])
restore(old)

# 7. Invalid JSON from the container
stub = os.path.abspath("stub_docker.py").replace("\\", "/")
with open(stub, "w") as f:
    f.write("print('this is not json')\n")
at, old = fresh(
    TRAPROOM_DOCKER=sys.executable.replace("\\", "/") + " " + stub
)
at.run()
pick(at, "npm_clean")
at.button[0].click()
at.run()
out = shown(at)
check("invalid json", "INCOMPLETE" in out and "valid JSON" in out,
      out.replace("\n", " | ")[:160])
restore(old)
os.remove(stub)

print("\nFAILURES: " + str(len(fails)) + (" -> " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
