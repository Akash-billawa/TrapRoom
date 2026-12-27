"""Check the TrapRoom page with Streamlit's AppTest. Runs the real container."""
import os
import sys

from streamlit.testing.v1 import AppTest

APP = os.path.join("ui", "app.py")
SAMPLE = os.path.abspath(os.path.join("prototype", "sample"))
HOME = os.path.expanduser("~")
fails = []


def texts(at):
    return "\n".join(element.value for element in at.text)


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
check("npm programs hidden", "npm's own programs" in texts(at)
      and "/usr/local/bin/npm" not in texts(at),
      texts(at).splitlines()[0] if texts(at) else "no text")
at.checkbox[0].check()
at.run()
check("npm programs shown", "/usr/local/bin/npm" in texts(at),
      "timeline after tick: " + str(texts(at).count("/usr/local/bin/npm")) + " npm lines")
restore(old)

# 4. Bad command sample
at, old = fresh()
at.run()
at.radio[0].set_value("command")
at.text_input[0].set_value(SAMPLE)
at.text_input[1].set_value("node steal.js")
at.button[0].click()
at.run()
out = shown(at)
check("bad run", "HIGH RISK" in out and "192.0.2.1 port 4444" in out,
      out.replace("\n", " | ")[:160])
restore(old)

# 5. Docker error
at, old = fresh(TRAPROOM_IMAGE="traproom:no-such-image")
at.run()
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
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
at.text_input[0].set_value(SAMPLE)
at.text_input[1].set_value("node slow.js")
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
at.text_input[0].set_value(os.path.join(SAMPLE, "npm_clean"))
at.button[0].click()
at.run()
out = shown(at)
check("invalid json", "INCOMPLETE" in out and "valid JSON" in out,
      out.replace("\n", " | ")[:160])
restore(old)

print("\nFAILURES: " + str(len(fails)) + (" -> " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
