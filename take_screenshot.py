"""Take a screenshot of the running page with Chrome DevTools. Clicks Run first.

Args: OUT [MODE] [FOLDER] [COMMAND]
  npm mode:      FOLDER is the sample folder to pick.
  command mode:  FOLDER is the folder dropdown value; COMMAND is the command value.
"""
import asyncio
import sys

from cdp import Chrome

CHROME_URL = "http://127.0.0.1:8501"
OUT = sys.argv[1] if len(sys.argv) > 1 else "results/ui_page.png"
MODE = sys.argv[2] if len(sys.argv) > 2 else ""
FOLDER = sys.argv[3] if len(sys.argv) > 3 else ""
COMMAND = sys.argv[4] if len(sys.argv) > 4 else ""


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


async def pick_file(page, want):
    await page.open_dropdown(1)
    await asyncio.sleep(1.5)
    print("command pick:", await page.pick_option(want))
    await asyncio.sleep(4)


async def main():
    async with Chrome(CHROME_URL, headless=True, size="1280,1400") as page:
        await asyncio.sleep(12)
        if MODE:
            await page._click_spot(
                "[...document.querySelectorAll('label')]"
                ".find(e => e.innerText.trim() === " + quoted(MODE) + ")"
            )
            print("mode:", MODE)
            await asyncio.sleep(4)
        if MODE == "command":
            await page.open_dropdown(0)
            await asyncio.sleep(1.5)
            print("folder pick:", await page.pick_option(FOLDER))
            await asyncio.sleep(4)
            await pick_file(page, COMMAND)
        elif FOLDER:
            await page.open_dropdown(0)
            await asyncio.sleep(1.5)
            print("folder pick:", await page.pick_option(FOLDER))
            await asyncio.sleep(3)
        clicked = await page._click_spot(
            "[...document.querySelectorAll('button')]"
            ".find(b => b.innerText.includes('Run in TrapRoom'))"
        )
        print("click:", clicked)
        await asyncio.sleep(25)
        print("page text:", (await page.body())[:600].replace("\n", " | "))
        print("wrote", await page.screenshot(OUT))


asyncio.run(main())
