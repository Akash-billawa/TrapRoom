"""Take a screenshot of the running page with Chrome DevTools. Clicks Run first."""
import asyncio, base64, json, subprocess, sys, time, urllib.request

import websockets

MODE_JS = """
(() => {
  const mode = MODE;
  if (mode) {
    const label = [...document.querySelectorAll('label')]
      .find(x => x.innerText.trim() === mode);
    if (label) label.click();
  }
  return 'mode set';
})()
"""

FORM_JS = """
(() => {
  const folder = FOLDER, command = COMMAND;
  const put = (el, v) => {
    const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,
      'value').set;
    set.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const inputs = [...document.querySelectorAll('div[data-testid="stTextInput"] input')];
  if (folder && inputs[0]) put(inputs[0], folder);
  if (command && inputs[1]) put(inputs[1], command);
  return 'form set';
})()
"""

CLICK_JS = """
(() => {
  const b = [...document.querySelectorAll('button')]
    .find(x => x.innerText.includes('Run in TrapRoom'));
  if (!b) return 'no button';
  b.click();
  return 'clicked';
})()
"""

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
URL = "http://127.0.0.1:8501"
OUT = sys.argv[1] if len(sys.argv) > 1 else "results/ui_page.png"
MODE = sys.argv[2] if len(sys.argv) > 2 else ""
FOLDER = sys.argv[3] if len(sys.argv) > 3 else ""
COMMAND = sys.argv[4] if len(sys.argv) > 4 else ""
PORT = 9333


def http(path):
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}"))


async def main():
    chrome = subprocess.Popen([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--remote-debugging-port={PORT}", "--window-size=1280,1400",
        f"--user-data-dir=C:\\TrapRoom\\.chrome-tmp", URL,
    ])
    try:
        for _ in range(40):
            try:
                targets = http("/json")
                if targets:
                    break
            except Exception:
                pass
            time.sleep(0.5)
        page = [t for t in targets if t["type"] == "page"][0]
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=40_000_000) as ws:
            counter = 0

            async def send(method, **params):
                nonlocal counter
                counter += 1
                await ws.send(json.dumps({"id": counter, "method": method, "params": params}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get("id") == counter:
                        return msg

            await send("Page.enable")
            await send("Runtime.enable")
            await asyncio.sleep(12)
            await send("Runtime.evaluate", returnJsonValue=True,
                       expression=MODE_JS.replace("MODE", json.dumps(MODE)))
            await asyncio.sleep(3)
            await send("Runtime.evaluate", returnJsonValue=True,
                       expression=FORM_JS.replace("FOLDER", json.dumps(FOLDER))
                       .replace("COMMAND", json.dumps(COMMAND)))
            await asyncio.sleep(3)
            clicked = await send("Runtime.evaluate", returnJsonValue=True,
                                 expression=CLICK_JS)
            print("click:", clicked.get("result", {}).get("result", {}).get("value"))
            await asyncio.sleep(25)
            body = await send("Runtime.evaluate", returnJsonValue=True,
                               expression="document.body.innerText.slice(0, 600)")
            print("page text:", body.get("result", {}).get("result", {}).get("value"))
            shot = await send("Page.captureScreenshot", format="png", captureBeyondViewport=True)
            data = shot["result"]["data"]
            with open(OUT, "wb") as f:
                f.write(base64.b64decode(data))
            print("wrote", OUT)
    finally:
        chrome.terminate()


asyncio.run(main())
