"""Render only the licensed-media substitutions from a clean public export, leaving original references alone."""

import argparse, asyncio, hashlib, io, json
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
from visual import REF, ROOT, ORIGIN, SETTLE
from visual_compare import FLAGS, screenshot
from verify import verify_manifest


async def run(args):
    assert args.base.startswith("http://127.0.0.1:")
    hashes = verify_manifest(args.export, ROOT / "docs/github-export.sha256", True)
    private = {line.split("  ", 1)[1] for line in (ROOT / "docs/local-only.sha256").read_text().splitlines()}
    ref = json.loads((REF / "index.json").read_text())
    rows = [r for r in ref if "recovery/reference/" + r["image"] in private]
    assert len(rows) == 220
    args.out.mkdir(parents=True, exist_ok=True)
    queue = asyncio.Queue()
    for r in sorted(rows, key=lambda x: (x["device"], x["language"], x["image"])):
        queue.put_nowait(r)
    manifest = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(channel="chrome", args=FLAGS)

        async def worker():
            prev = None
            ctx = None
            while not queue.empty():
                try:
                    r = queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
                key = r["device"], r["language"]
                if key != prev:
                    if prev:
                        await ctx.close()
                    mobile = key[0] == "mobile"
                    w, h = r["viewport"]
                    ctx = await b.new_context(
                        viewport={"width": w, "height": h},
                        device_scale_factor=1,
                        locale=key[1] + "-CA",
                        timezone_id="America/Toronto",
                        service_workers="block",
                        is_mobile=mobile,
                        has_touch=mobile,
                        reduced_motion="reduce",
                    )

                    async def guard(route):
                        if route.request.method == "GET" and route.request.url.startswith(args.base + "/"):
                            return await route.continue_()
                        return await route.abort()

                    await ctx.route("**/*", guard)
                    page = await ctx.new_page()
                    prev = key
                name = Path(r["image"]).name
                route = r["url"].removeprefix(ORIGIN)
                dest = args.out / name
                if not dest.exists():
                    resp = await page.goto(args.base + route, timeout=60000)
                    assert (
                        resp.status == 200
                        and hashlib.sha256(await resp.body()).hexdigest()
                        == hashes[route.lstrip("/") + "/index.html"]
                    )
                    await page.wait_for_timeout(200)
                    state = await page.evaluate(SETTLE)
                    assert not state["problems"] and not state["hidden"], state
                    raw, _ = await screenshot(page, w)
                    dest.write_bytes(raw)
                raw = dest.read_bytes()
                with Image.open(io.BytesIO(raw)) as im:
                    assert im.size == (r["width"], r["height"]), (name, im.size, r["width"], r["height"])
                manifest.append(
                    dict(
                        image="public/" + name,
                        original=r["image"],
                        route=route,
                        sha256=hashlib.sha256(raw).hexdigest(),
                        source="Local reconstruction using replacement photography",
                        browser=b.version,
                    )
                )
                if len(manifest) % 10 == 0:
                    print(len(manifest), "of", len(rows), flush=True)
            if prev:
                await ctx.close()

        await asyncio.gather(*(worker() for _ in range(args.jobs)))
        (args.out / "manifest.json").write_text(
            json.dumps(sorted(manifest, key=lambda d: d["image"]), indent=2) + "\n"
        )
        try:
            await asyncio.wait_for(b.close(), timeout=10)
        except asyncio.TimeoutError:
            print("Browser shutdown timed out after saving results")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("export", type=Path)
    ap.add_argument("base")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", type=Path, default=REF / "public")
    asyncio.run(run(ap.parse_args()))
