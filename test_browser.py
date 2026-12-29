"""Click the page in a real Chrome window and check what it shows.

The clicks and the typed text go through Chrome DevTools as real input events,
so the page gets the same events a person makes. The page must be running on
http://127.0.0.1:8501.

Run: .venv/Scripts/python.exe test_browser.py [--headless]
"""
import asyncio
import sys
import urllib.request

from cdp import Chrome, SELECT_BOX, TEXT_INPUT

URL = "http://127.0.0.1:8501"
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok:
        fails.append(name)


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


async def click_text(page, tag, text):
    """Click an element of `tag` whose text is exactly `text`."""
    found = await page._click_spot(
        "[...document.querySelectorAll('" + tag + "')]"
        ".find(e => e.innerText.trim() === " + quoted(text) + ")"
    )
    return found


async def open_expander(page, title, tries=2):
    """Click an expander header, and check that it opened."""
    header = (
        "(() => [...document.querySelectorAll('details')]"
        ".find(d => d.querySelector('summary')"
        ".innerText.trim().includes(" + quoted(title) + ")))()"
    )
    want_open = (
        "[...document.querySelectorAll('details')]"
        ".some(d => d.open && d.innerText.includes(" + quoted(title) + "))"
    )
    for _ in range(tries):
        await page._click_spot(header)
        if await page.wait_js(want_open, timeout=10):
            return True
        await asyncio.sleep(1)
    return False


async def count(page, testid):
    return await page.evaluate(
        "document.querySelectorAll('div[data-testid=" + quoted(testid) + "]').length"
    )


async def wait_count(page, testid, want, timeout=40):
    """Wait until the page holds `want` elements with this test id."""
    end = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < end:
        if await count(page, testid) == want:
            return True
        await asyncio.sleep(0.5)
    return False


async def wait_all_text(page, needs, timeout=90):
    """Wait until every text in `needs` is on the page."""
    end = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < end:
        body = await page.body()
        if all(need in body for need in needs):
            return body
        await asyncio.sleep(0.5)
    return await page.body()


async def box_value(page, index=0):
    return await page.evaluate(
        "(() => { const b = [...document.querySelectorAll('" + SELECT_BOX + "')]["
        + str(index) + "]; return b ? b.value : ''; })()"
    )


async def pick_from(page, index, want, tries=2):
    """Open a dropdown, click the option, and check the box shows it."""
    for _ in range(tries):
        await page.open_dropdown(index)
        await page.wait_js(
            "document.querySelectorAll('[role=\"option\"]').length > 0", timeout=20)
        await page.pick_option(want)
        end = asyncio.get_running_loop().time() + 20
        while asyncio.get_running_loop().time() < end:
            if await box_value(page, index) == want:
                await asyncio.sleep(2)
                return True
            await asyncio.sleep(0.5)
        await asyncio.sleep(2)
    return False


async def run_until(page, want, tries=3, each=45):
    """Click Run and wait for `want`. Click again when the page missed it."""
    clicked = False
    for _ in range(tries):
        clicked = await click_text(page, "button", "Run in TrapRoom") or clicked
        if await page.wait_text(want, timeout=each):
            return clicked
        # The page may have been busy when the click landed. Try once more.
        await asyncio.sleep(2)
    return clicked


async def main(headless):
    try:
        urllib.request.urlopen(URL, timeout=5)
    except Exception as err:
        print("FAIL page is not running on " + URL + ": " + str(err))
        return 2

    async with Chrome(URL, headless=headless, size="1280,1500") as page:
        loaded = await page.wait_text("Run a sample in the sandbox and read what it did.",
                                      timeout=60)
        check("page loads in Chrome", loaded, "title and lede are on the page")
        if not loaded:
            return 1
        ready = await wait_count(page, "stSelectbox", 1)
        check("npm mode has one dropdown", ready,
              str(await count(page, "stSelectbox")) + " dropdowns")
        check("npm folder default is interview_task",
              await box_value(page, 0) == "interview_task", await box_value(page, 0))
        # Give the page time to finish its first script run.
        await asyncio.sleep(5)

        shown = await run_until(page, "HIGH RISK")
        check("run button is clickable", shown, "real mouse click accepted")
        check("npm run shows HIGH RISK", shown, "verdict box found")
        body = await wait_all_text(page, [
            "Decoy files", "Connections", "Seconds", "Timeline", "postinstall",
            "Show evidence", "Download report (JSON)", "wallet.json",
        ])
        check("npm run shows the counts",
              "Decoy files" in body and "Connections" in body and "Seconds" in body,
              "metrics row found")
        tables = await count(page, "stDataFrame")
        check("npm run shows the timeline table",
              "Timeline" in body and tables == 1,
              str(tables) + " table(s), timeline heading found")
        check("npm run keeps the sample output behind evidence",
              "Show evidence" in body and "Download report (JSON)" in body,
              "expanders and download button found")
        opened = await open_expander(page, "Show evidence")
        evidence = await wait_all_text(page, ["raw report", "postinstall"])
        check("evidence opens on click", opened and "raw report" in evidence,
              "expander opened, raw report found")

        switched = await click_text(page, "label", "command")
        check("mode switch is clickable", switched, "radio label clicked")
        ready = await wait_count(page, "stSelectbox", 2)
        await asyncio.sleep(4)
        check("command mode shows two dropdowns", ready,
              str(await count(page, "stSelectbox")) + " dropdowns")
        check("command folder default is sample", await box_value(page, 0) == "sample",
              await box_value(page, 0))
        check("command default is node clean.js", await box_value(page, 1) == "node clean.js",
              await box_value(page, 1))

        picked = await pick_from(page, 1, "node steal.js")
        cleared = await page.wait_text("No run yet. Pick a folder and press Run in TrapRoom.",
                                       timeout=30)
        check("command dropdown picks a file", picked, "clicked node steal.js")
        check("a new pick clears the old result", cleared, "no old report on the page")

        shown = await run_until(page, "HIGH RISK")
        check("bad command shows HIGH RISK", shown, "verdict box found")
        opened = await open_expander(page, "Show evidence")
        body = await wait_all_text(page, ["raw report", "192.0.2.1 port 4444"])
        check("bad command shows the address in the evidence",
              opened and "192.0.2.1 port 4444" in body,
              "network target found in the raw report")

        await pick_from(page, 1, "node clean.js")
        await page.wait_text("No run yet. Pick a folder and press Run in TrapRoom.", timeout=30)
        gone = await page.wait_text("192.0.2.1 port 4444", timeout=30, gone=True)
        body = await page.body()
        check("changing the command clears the result",
              gone and "No run yet" in body and "HIGH RISK" not in body, "old report gone")

        await pick_from(page, 1, "Custom command")
        ready = await wait_count(page, "stTextInput", 1)
        check("custom command shows a text box", ready,
              str(await count(page, "stTextInput")) + " text inputs")

        typed = await page._click_spot("document.querySelectorAll('" + TEXT_INPUT + "')[0]")
        if typed:
            await page.type_text("node -e 1")
        await asyncio.sleep(2)
        check("text goes into the custom command box", typed, "real keys typed")
        check("typed text is in the box",
              await page.evaluate(
                  "document.querySelectorAll('" + TEXT_INPUT + "')[0].value") == "node -e 1",
              str(await page.evaluate(
                  "document.querySelectorAll('" + TEXT_INPUT + "')[0].value")))

        shown = await run_until(page, "NO BAD BEHAVIOUR SEEN")
        body = await page.body()
        check("custom command runs in the container", shown, "clean label found")
        check("clean run keeps the honest line", "This does not mean safe." in body,
              "honest line found")
        check("no error box on the page",
              "This is not a clean result." not in body, "no INCOMPLETE text")

        await page.screenshot("results/ui_browser_last.png")
        print("wrote results/ui_browser_last.png")

    print("\nFAILURES: " + str(len(fails)) + ((" -> " + ", ".join(fails)) if fails else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    headless = "--headless" in sys.argv
    raise SystemExit(asyncio.run(main(headless)))
