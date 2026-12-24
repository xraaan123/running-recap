"""Take the how-to pictures (help/<lang>-<n>.webp) from the app itself, with made-up data.

Run from the repo root after a visible change to the phone layout:
    python3 tools/make_help.py
Needs playwright (with Chromium) and Pillow.
"""
import asyncio, io, pathlib
from PIL import Image
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "help"
SIDE = 390  # square crop, in CSS pixels
RACE = "City Half Marathon"


async def shot(pg, name, target, pad=6, top=None):
    """Ring `target` and save a square around it."""
    await pg.evaluate(
        """([sel,pad])=>{document.querySelector('#ring')?.remove();const b=document.querySelector(sel).getBoundingClientRect(),d=document.createElement('div');d.id='ring';
        const r=Math.min(24,(b.height+2*pad)/2);d.style.cssText=`position:fixed;z-index:99;left:${b.left-pad}px;top:${b.top-pad}px;width:${b.width+2*pad}px;height:${b.height+2*pad}px;border:4px solid #fc4c02;border-radius:${r}px;box-sizing:border-box`;document.body.append(d)}""",
        [target, pad])
    b = await pg.evaluate("s=>{const b=document.querySelector(s).getBoundingClientRect();return[b.top,b.height]}", target)
    y = b[0] + b[1] / 2 - SIDE / 2 if top is None else top
    y = max(0, min(844 - SIDE, y))
    png = await pg.screenshot(clip={"x": 0, "y": y, "width": SIDE, "height": SIDE})
    Image.open(io.BytesIO(png)).convert("RGB").resize((760, 760), Image.LANCZOS).save(OUT / name, quality=80, method=6)
    await pg.evaluate("document.querySelector('#ring').remove()")


async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for lang in ("th", "en"):
            ctx = await br.new_context(viewport={"width": SIDE, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2,
                                       locale="th-TH" if lang == "th" else "en-US", reduced_motion="reduce")
            pg = await ctx.new_page()
            await pg.add_init_script("navigator.canShare=()=>true;navigator.share=async()=>{}")
            await pg.goto((ROOT / "index.html").as_uri())
            await pg.wait_for_timeout(1500)
            await pg.add_style_tag(content="#bgPage,#cap{display:none!important}#rl{max-height:138px!important}")
            await pg.evaluate("document.querySelector('#drop').scrollIntoView({block:'center'})")
            await pg.wait_for_timeout(400)
            await shot(pg, f"{lang}-1.webp", "#drop")
            await pg.tap("#tabs [data-tab=look]")
            await pg.tap("[data-look=card]")
            await pg.wait_for_timeout(900)
            await shot(pg, f"{lang}-2.webp", "#looks", top=200)
            await pg.tap("[data-look=poster]")
            await pg.tap("#tabs [data-tab=race]")
            await pg.wait_for_timeout(500)
            await pg.locator("#rn input").first.fill(RACE)
            await pg.evaluate("document.activeElement.blur()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("document.querySelector('#s-poster').style.position='static';const r=document.querySelector('#rl').getBoundingClientRect();scrollBy(0,r.top-120)")
            await pg.wait_for_timeout(400)
            await shot(pg, f"{lang}-3.webp", "#rl", top=100)
            await pg.evaluate("document.querySelector('#s-poster').style.position=''")
            await pg.tap("#tabs [data-tab=look]")
            await pg.wait_for_timeout(700)
            await shot(pg, f"{lang}-4.webp", "#sh", pad=5, top=44)
            await ctx.close()
        await br.close()


asyncio.run(main())
