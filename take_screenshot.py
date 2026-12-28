"""Take a screenshot of the running page with Chrome DevTools. Clicks Run first.

Args: OUT [MODE] [FOLDER] [COMMAND]
  npm mode:      FOLDER is the sample folder to pick.
  command mode:  FOLDER is the folder dropdown value; COMMAND is the command value.
"""
import asyncio, base64, json, subprocess, sys, time, urllib.request

import websockets

MODE_JS = """
(() => {
  const label = [...document.querySelectorAll('label')]
    .find(x => x.innerText.trim() === MODE);
  if (label) label.click();
  return 'mode set';
})()
"""

RECT_JS = """
(() => {
  const boxes = [...document.querySelectorAll('div[data-testid="stSelectbox"] input')];
  const box = boxes[INDEX];
  if (!box) return '';
  box.scrollIntoView({block: 'center'});
  const r = box.getBoundingClientRect();
  return JSON.stringify({x: r.left + r.width / 2, y: r.top + r.height / 2});
})()
"""

OPTION_JS = """
(() => {
  const all = [...document.querySelectorAll('[role="option"]')];
  const hit = all.find(o => o.innerText.trim() === WANT);
  if (hit) { hit.click(); return 'picked ' + WANT; }
  return 'option not found: ' + WANT + ' (options: ' + all.map(o => o.innerText.trim()).join(' | ') + ')';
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
        targets = []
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

            async def evaluate(js):
                done = await send("Runtime.evaluate", returnJsonValue=True, expression=js)
                return done.get("result", {}).get("result", {}).get("value")

            async def pick(index, want):
                if not want:
                    return
                spot = await evaluate(RECT_JS.replace("INDEX", json.dumps(index)))
                if spot:
                    point = json.loads(spot)
                    for kind in ("mousePressed", "mouseReleased"):
                        await send("Input.dispatchMouseEvent", type=kind, x=point["x"], y=point["y"],
                                   button="left", clickCount=1)
                    await asyncio.sleep(1.5)
                    print("open", index, ": clicked box")
                else:
                    print("open", index, ": no dropdown")
                print("pick", index, ":", await evaluate(OPTION_JS.replace("WANT", json.dumps(want))))
                await asyncio.sleep(4)

            await send("Page.enable")
            await send("Runtime.enable")
            await asyncio.sleep(12)
            if MODE:
                print("mode:", await evaluate(MODE_JS.replace("MODE", json.dumps(MODE))))
                await asyncio.sleep(4)
            if MODE == "command":
                await pick(0, FOLDER)
                await pick(1, COMMAND)
            else:
                await pick(0, FOLDER)
            print("click:", await evaluate(CLICK_JS))
            await asyncio.sleep(25)
            print("page text:", (await evaluate("document.body.innerText.slice(0, 600)") or "")[:600])
            shot = await send("Page.captureScreenshot", format="png", captureBeyondViewport=True)
            data = shot["result"]["data"]
            with open(OUT, "wb") as f:
                f.write(base64.b64decode(data))
            print("wrote", OUT)
    finally:
        chrome.terminate()


asyncio.run(main())
