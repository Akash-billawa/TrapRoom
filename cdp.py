"""Small Chrome DevTools helper for the page tests and the screenshots.

It starts Chrome with a debugging port, then sends real mouse clicks and key
text over the DevTools protocol, so the page gets the same events a person
makes.
"""
import asyncio
import base64
import json
import shutil
import subprocess
import tempfile
import time
import urllib.request

import websockets

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

SELECT_BOX = 'div[data-testid="stSelectbox"] input'
TEXT_INPUT = 'div[data-testid="stTextInput"] input'


class Page:
    """One open page in a running Chrome."""

    def __init__(self, ws):
        self._ws = ws
        self._id = 0

    async def send(self, method, **params):
        self._id += 1
        await self._ws.send(json.dumps({"id": self._id, "method": method, "params": params}))
        while True:
            msg = json.loads(await self._ws.recv())
            if msg.get("id") == self._id:
                return msg

    async def evaluate(self, js):
        done = await self.send("Runtime.evaluate", returnJsonValue=True, expression=js)
        return done.get("result", {}).get("result", {}).get("value")

    async def body(self):
        return await self.evaluate("document.body.innerText") or ""

    async def wait_text(self, want, timeout=40, gone=False):
        """Wait until the page text holds `want` (or loses it)."""
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            here = want in await self.body()
            if here != gone:
                return True
            await asyncio.sleep(0.5)
        return False

    async def wait_js(self, js, timeout=40):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if await self.evaluate(js):
                return True
            await asyncio.sleep(0.5)
        return False

    async def click_at(self, x, y):
        for kind in ("mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", type=kind, x=x, y=y,
                            button="left", clickCount=1)

    async def rect(self, js, index=0):
        """Centre point of the element that the JS picks with INDEX."""
        spot = await self.evaluate(js.replace("INDEX", json.dumps(index)))
        if not spot:
            return None
        return json.loads(spot)

    async def click_js(self, js):
        """Click the element the JS hands back, with a real mouse event."""
        return await self._click_spot(js)

    async def _click_spot(self, js):
        """Scroll the element into view, then click its middle with the mouse."""
        found = await self.evaluate(
            "(() => { const el = " + js + "; if (!el) return false;"
            " el.scrollIntoView({block: 'center'}); return true; })()"
        )
        if not found:
            return False
        # Wait for a smooth scroll to stop, so the click hits the element.
        await asyncio.sleep(0.6)
        point = await self.rect(
            "(() => { const el = " + js + "; if (!el) return '';"
            " const r = el.getBoundingClientRect();"
            " return JSON.stringify({x: r.left + r.width / 2, y: r.top + r.height / 2}); })()"
        )
        if not point:
            return False
        hit = await self.evaluate(
            "(() => { const el = " + js + "; if (!el) return 'gone';"
            " const p = document.elementFromPoint(" + str(point["x"]) + ","
            " " + str(point["y"]) + ");"
            " if (!p) return 'nothing';"
            " return el === p || el.contains(p) || p.contains(el) ? 'hit' : 'other'; })()"
        )
        await self.click_at(point["x"], point["y"])
        return hit in ("hit", "other")

    async def pick_option(self, want):
        """Click an open dropdown option by its text."""
        found = await self._click_spot(
            "[...document.querySelectorAll('[role=\"option\"]')]"
            ".find(o => o.innerText.trim() === " + json.dumps(want) + ")"
        )
        return found

    async def open_dropdown(self, index=0):
        point = await self.rect(
            "(() => { const b = [...document.querySelectorAll('" + SELECT_BOX + "')][INDEX];"
            " if (!b) return ''; b.scrollIntoView({block: 'center'});"
            " const r = b.getBoundingClientRect();"
            " return JSON.stringify({x: r.left + r.width / 2, y: r.top + r.height / 2}); })()",
            index,
        )
        if not point:
            return False
        await self.click_at(point["x"], point["y"])
        return True

    async def type_text(self, text):
        await self.send("Input.insertText", text=text)

    async def screenshot(self, path):
        shot = await self.send("Page.captureScreenshot", format="png", captureBeyondViewport=True)
        with open(path, "wb") as handle:
            handle.write(base64.b64decode(shot["result"]["data"]))
        return path


class Chrome:
    """Context manager: starts Chrome, yields a Page, closes Chrome."""

    def __init__(self, url, port=9333, headless=True, size="1280,1400",
                 user_data=None):
        self.url = url
        self.port = port
        self.headless = headless
        self.size = size
        # A fresh profile each run, so Chrome never joins another window.
        self.user_data = user_data or tempfile.mkdtemp(prefix="traproom_chrome_")
        self.own_profile = user_data is None
        self.proc = None
        self.page = None
        self._ws_cm = None

    def _targets(self):
        return json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json"))

    def _match(self, targets):
        """The page target that already holds our URL, if there is one."""
        pages = [t for t in targets if t["type"] == "page"]
        for target in pages:
            if target.get("url", "").startswith(self.url):
                return target
        return pages[0] if pages else None

    async def __aenter__(self):
        args = [
            CHROME, "--disable-gpu", "--hide-scrollbars",
            f"--remote-debugging-port={self.port}", f"--window-size={self.size}",
            f"--user-data-dir={self.user_data}", self.url,
        ]
        if self.headless:
            args.insert(1, "--headless=new")
        self.proc = subprocess.Popen(args)
        target = None
        for _ in range(60):
            try:
                target = self._match(self._targets())
            except Exception:
                target = None
            if target:
                break
            await asyncio.sleep(0.5)
        if target is None:
            raise RuntimeError("Chrome did not open a page")
        self._ws_cm = websockets.connect(target["webSocketDebuggerUrl"],
                                         max_size=40_000_000)
        ws = await self._ws_cm.__aenter__()
        self.page = Page(ws)
        await self.page.send("Page.enable")
        await self.page.send("Runtime.enable")
        # Open the page only when Chrome started on a blank tab.
        if not str(target.get("url", "")).startswith(self.url):
            await self.page.send("Page.navigate", url=self.url)
        return self.page

    async def __aexit__(self, *exc):
        if self._ws_cm is not None:
            await self._ws_cm.__aexit__(*exc)
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self.own_profile:
            shutil.rmtree(self.user_data, ignore_errors=True)
