"""Check every gallery reference and open both source and replacement views offline."""

import json, asyncio, hashlib
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "recovery/reference"


def read(path):
    return json.loads((REF / path).read_text(encoding="utf8"))


def inspect():
    originals = {}
    for report in ("verification/full-pages.json", "verification/states.json"):
        for row in read(report)["results"]:
            originals[row["image"]] = row["originalSHA256"]
    alternatives = {r["original"]: r for r in read("public/manifest.json")}
    optional = {
        p: s
        for s, p in (line.split("  ", 1) for line in (ROOT / "docs/local-only.sha256").read_text().splitlines())
    }
    assert len(originals) == 822 and len(alternatives) == 220
    full = 0
    for row in read("index.json"):
        key = row["image"]
        dom = "-".join(row[k] for k in ("example", "language", "device")) + ".html.txt"
        assert (ROOT / "archive/rendered" / dom).stat().st_size > 0
        candidates = []
        if key in alternatives:
            r = alternatives[key]
            assert r["route"] == row["url"].removeprefix("https://graffitiremoval.ca")
            assert r["image"] == key.replace("images/", "public/") and r["sha256"] != originals[key]
            assert originals[key] == optional["recovery/reference/" + key]
            candidates.append((REF / r["image"], r["sha256"]))
        if (REF / key).exists():
            candidates.append((REF / key, originals[key]))
            full += 1
        assert candidates
        for p, expected in candidates:
            assert hashlib.sha256(p.read_bytes()).hexdigest() == expected
            with Image.open(p) as im:
                assert im.format == "JPEG" and im.size == (row["width"], row["height"])
                im.verify()
    assert full in (602, 822)
    return full


async def test():
    full = inspect()
    checks = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel="chrome",
            args=[
                "--disable-background-networking",
                "--proxy-server=http://127.0.0.1:1",
                "--host-resolver-rules=MAP * ~NOTFOUND",
            ],
        )
        for w, h in [(1440, 960), (390, 844)]:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, service_workers="block")
            errors = []
            page = await ctx.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))

            async def guard(route):
                if route.request.url.startswith("file:"):
                    return await route.continue_()
                errors.append(route.request.url)
                return await route.abort()

            await ctx.route("**/*", guard)
            for name in ["home-en-desktop", "abbotsford-fr-mobile", "abbotsford-en-desktop", "home-fr-mobile"]:
                await page.goto((REF / "index.html").as_uri() + "#" + name)
                await page.wait_for_function(
                    'name=>{const a=document.getElementById("shot");return a.complete && a.naturalWidth && a.src.endsWith(name+".jpg")}',
                    arg=name,
                    timeout=14000,
                )
                image, caption, href, wide = await page.evaluate(
                    "()=>['shot','info','image'].map((s,i)=>{let e=document.getElementById(s);return [e.src,e.textContent,e.href][i]}).concat(document.documentElement.scrollWidth>innerWidth+1)"
                )
                alt = name.startswith("abbotsford") and full == 602
                assert (
                    image == href
                    and ("/public/" in image) == alt
                    and ("replacement photography" in caption) == alt
                    and not wide
                ), (image, caption, href, wide)
                checks.append([w, name, "substitute" if alt else "original"])
            assert not errors, errors
            await ctx.close()
        result = {
            "chrome": browser.version,
            "originals": full,
            "substitute_images_verified": 220,
            "links": 822,
            "views": checks,
            "errors": [],
        }
        print(json.dumps(result, indent=2), flush=True)
        await asyncio.wait_for(browser.close(), timeout=15)


if __name__ == "__main__":
    asyncio.run(test())
