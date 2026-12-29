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


# 1. Page loads with no run. npm folder is a dropdown, not a text box.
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

# 1b. Command mode: folder dropdown and command dropdown, no text box yet
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
check("command mode has two dropdowns",
      len(at.selectbox) == 2 and len(at.text_input) == 0,
      str(len(at.selectbox)) + " dropdowns, " + str(len(at.text_input)) + " text inputs")
check("command folder default is sample", at.selectbox[0].value == "sample",
      str(at.selectbox[0].value))
folder_opts = list(at.selectbox[0].options)
check("command lists sample and its folders",
      "sample" in folder_opts and "interview_task" in folder_opts
      and "npm_clean" in folder_opts
      and not any(o.endswith(".js") for o in folder_opts),
      "options: " + ", ".join(folder_opts))
check("command default is node clean.js", at.selectbox[1].value == "node clean.js",
      str(at.selectbox[1].value))
cmd_opts = list(at.selectbox[1].options)
check("command lists node <file> plus Custom command",
      "node clean.js" in cmd_opts and "node fail.js" in cmd_opts
      and "Custom command" in cmd_opts
      and all(o == "Custom command" or (o.startswith("node ") and o.endswith(".js")
                                          and "/" not in o) for o in cmd_opts)
      and not any(o == "node npm_clean" for o in cmd_opts),
      "options: " + ", ".join(cmd_opts))
restore(old)

# 1b2. A folder change updates the command dropdown
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "npm_server_only")
at.run()
check("folder change updates command options",
      list(at.selectbox[1].options) == ["node server.js", "Custom command"],
      "options: " + ", ".join(at.selectbox[1].options))
check("folder change picks the file in that folder", at.selectbox[1].value == "node server.js",
      str(at.selectbox[1].value))
pick(at, "sample")
at.run()
check("folder back to sample restores clean.js", at.selectbox[1].value == "node clean.js",
      str(at.selectbox[1].value))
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
check("sample itself is allowed", app.bad_path_reason(SAMPLE) is None, "sample allowed")
check("missing file is named",
      app.missing_local_file(SAMPLE, "node index.js") == "index.js"
      and app.missing_local_file(SAMPLE, "node clean.js") is None,
      "missing_local_file works")
check("empty command is refused",
      app.command_reason("   ") is not None and "Give a command" in app.command_reason("   "),
      str(app.command_reason("   ")))
check("open quote is refused",
      app.command_reason('node "oops') is not None
      and "quote" in app.command_reason('node "oops'),
      str(app.command_reason('node "oops')))
check("plain command is allowed",
      app.command_reason("node clean.js") is None, "node clean.js allowed")
restore(old)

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
        folder_names = app.sample_folders(root=root)
        check("folder dropdown skips outside junction",
              folder_names == ["sample", "good"], str(folder_names))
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

# 1e. A new project and a new script appear after a page refresh
new_proj = os.path.join(SAMPLE, "_zz_ui_refresh_test")
new_file = os.path.join(SAMPLE, "_zz_ui_refresh_test.js")
try:
    if os.path.exists(new_proj):
        shutil.rmtree(new_proj)
    os.makedirs(new_proj)
    with open(os.path.join(new_proj, "package.json"), "w") as f:
        f.write('{"name": "zz", "version": "1.0.0"}\n')
    with open(new_file, "w") as f:
        f.write("1;\n")
    at, old = fresh()
    at.run()
    check("new project appears after refresh",
          "_zz_ui_refresh_test" in list(at.selectbox[0].options),
          "options: " + ", ".join(at.selectbox[0].options))
    check("default stays interview_task", at.selectbox[0].value == "interview_task",
          str(at.selectbox[0].value))
    at.radio[0].set_value("command")
    at.run()
    check("new folder appears in command folder list",
          "_zz_ui_refresh_test" in list(at.selectbox[0].options),
          "options: " + ", ".join(at.selectbox[0].options))
    check("new script appears after refresh",
          "node _zz_ui_refresh_test.js" in list(at.selectbox[1].options),
          "options: " + ", ".join(at.selectbox[1].options))
    restore(old)
finally:
    shutil.rmtree(new_proj, ignore_errors=True)
    if os.path.exists(new_file):
        os.remove(new_file)

# 1f. A failing command shows the last lines of stderr
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "node fail.js")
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

# 1g. Custom command: text box appears, bad commands are INCOMPLETE, good one runs
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "Custom command")
at.run()
check("custom command shows one text box",
      len(at.text_input) == 1 and len(at.selectbox) == 2,
      str(len(at.text_input)) + " text inputs, " + str(len(at.selectbox)) + " dropdowns")
at.button[0].click()
at.run()
out = shown(at)
check("empty custom command is INCOMPLETE",
      "INCOMPLETE" in out and "Give a command to run." in out,
      out.replace("\n", " | ")[:140])
at.text_input[0].set_value('node "oops')
at.run()
at.button[0].click()
at.run()
out = shown(at)
check("bad quote custom command is INCOMPLETE",
      "INCOMPLETE" in out and "quote that is not closed" in out,
      out.replace("\n", " | ")[:140])
at.text_input[0].set_value("node nope.js")
at.run()
at.button[0].click()
at.run()
out = shown(at)
check("missing file in custom command is INCOMPLETE",
      "INCOMPLETE" in out and "File not found: nope.js" in out,
      out.replace("\n", " | ")[:140])
at.text_input[0].set_value("node -e 1")
at.run()
at.button[0].click()
at.run()
out = shown(at)
clean_labels = [item.value for item in at.info]
check("custom command runs in the container",
      "NO BAD BEHAVIOUR SEEN" in clean_labels and not at.error and not at.warning
      and "steps run: run" in texts(at),
      out.replace("\n", " | ")[:140])
at.text_input[0].set_value("not_a_real_command")
at.run()
at.button[0].click()
at.run()
out = shown(at)
check("wrong custom command is INCOMPLETE",
      "INCOMPLETE" in out and "NO BAD BEHAVIOUR SEEN" not in out
      and "Docker stopped with code" in out
      and "No trace recorded" in out,
      out.replace("\n", " | ")[:160])
at.selectbox[1].set_value("node clean.js")
at.run()
out = shown(at)
check("changing command dropdown clears the old result",
      "No run yet" in out and "INCOMPLETE" not in out
      and "NO BAD BEHAVIOUR SEEN" not in out and len(at.text_input) == 0,
      out.replace("\n", " | ")[:140])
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
at.selectbox[0].set_value("interview_task")
at.run()
out = shown(at)
check("changing npm folder clears the old result",
      "No run yet" in out and "NO BAD BEHAVIOUR SEEN" not in out
      and "This does not mean safe." not in texts(at),
      out.replace("\n", " | ")[:140])
restore(old)

# 3. Bad command sample
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
pick(at, "node steal.js")
at.button[0].click()
at.run()
out = shown(at)
check("bad run", "HIGH RISK" in out and "192.0.2.1 port 4444" in out,
      out.replace("\n", " | ")[:160])
check("bad line", "Opened decoy files and tried to connect out." in texts(at),
      texts(at)[:80])
restore(old)

# 3b. The dark sample: both signs, three decoy files, two servers
at, old = fresh()
at.run()
pick(at, "interview_task_dark")
at.button[0].click()
at.run()
out = shown(at)
metrics = {item.label: item.value for item in at.metric}
check("dark sample is HIGH RISK",
      [item.value for item in at.error] == ["HIGH RISK"] and not at.warning,
      out.replace("\n", " | ")[:120])
check("dark sample shows 3 decoy files", metrics.get("Decoy files") == "3", str(metrics))
check("dark sample shows 2 connections", metrics.get("Connections") == "2", str(metrics))
rows = at.dataframe[0].value.values.tolist() if len(at.dataframe) else []
check("dark sample timeline has both servers",
      any("192.0.2.9 port 443" in str(row) for row in rows)
      and any("198.51.100.7 port 4444" in str(row) for row in rows),
      str(rows))
check("dark sample decoys in timeline",
      any(".ssh/id_rsa" in str(row) for row in rows)
      and any("wallet.json" in str(row) for row in rows),
      str(rows))
restore(old)

# 3c. The dark sample in command mode: no direct .js file, custom command works
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.run()
check("dark folder in command list", "interview_task_dark" in list(at.selectbox[0].options),
      ", ".join(at.selectbox[0].options))
pick(at, "interview_task_dark")
at.run()
check("dark folder offers only Custom command",
      list(at.selectbox[1].options) == ["Custom command"],
      ", ".join(at.selectbox[1].options))
at.text_input[0].set_value("node scripts/verify-env.js")
at.run()
at.button[0].click()
at.run()
out = shown(at)
check("dark custom command is HIGH RISK",
      "HIGH RISK" in out and "198.51.100.7 port 4444" in out,
      out.replace("\n", " | ")[:140])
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
pick(at, "node slow.js")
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
