#!/usr/bin/env python3
"""Hydrate original HTML using captured assets in a disposable, network-blocked Chrome context."""

import argparse, asyncio, collections, csv, hashlib, json
from pathlib import Path
from urllib.parse import urlsplit, urldefrag
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://graffitiremoval.ca"
BOX = "https://replay.invalid"
DATA = ROOT / "archive"
ALTERNATIVES = json.loads((ROOT / "recovery/media.json").read_text())


def records():
    return {
        r["url"][len(ORIGIN) :]: r
        for r in map(json.loads, (DATA / "responses.jsonl").open())
        if r["url"].startswith(ORIGIN + "/")
    }


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


async def isolate(browser, allrows, blocked, missing, export=None, width=1440):
    ctx = await browser.new_context(
        service_workers="block",
        viewport=dict(width=width, height=960 if width > 500 else 844),
        locale="en-CA",
        timezone_id="America/Toronto",
        reduced_motion="reduce",
    )

    async def guard(route):
        req = route.request
        u = urlsplit(req.url)
        if (
            not req.url.startswith(BOX + "/")
            or req.method != "GET"
            or u.path.startswith(("/admin", "/api"))
            or req.resource_type
            not in {"document", "script", "image", "media", "font", "stylesheet", "manifest", "other"}
            or "_rsc=" in u.query
            or req.headers.get("purpose") == "prefetch"
            or "next-router-prefetch" in req.headers
        ):
            blocked[req.resource_type] += 1
            return await route.abort()
        path = req.url[len(BOX) :]
        if export is not None:
            f = export / u.path.lstrip("/")
            if f.is_dir():
                f = f / "index.html"
            if f.resolve().is_relative_to(export.resolve()) and f.is_file():
                return await route.fulfill(path=f)
        else:
            item = allrows.get(path)
            if item and item["status"] == 200:
                p = ROOT / item["path"]
                if item["path"] in ALTERNATIVES and not p.is_file():
                    p = ROOT / ALTERNATIVES[item["path"]]
                if not p.resolve().is_relative_to(ROOT):
                    raise ValueError("Path outside repository")
                mime = item["mime"]
                return await route.fulfill(
                    path=p,
                    content_type=mime
                    + (
                        "; charset=utf-8" if mime in ("text/html", "text/css", "application/javascript") else ""
                    ),
                )
        missing.add(path)
        return await route.abort()

    await ctx.route("**/*", guard)
    return ctx


FLAGS = [
    "--disable-background-networking",
    "--proxy-server=http://127.0.0.1:1",
    "--host-resolver-rules=MAP * ~NOTFOUND",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
]


async def replay(args):
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    blocked = collections.Counter()
    missing = set()
    errors = []
    links = set()
    source = records()
    jobs = collections.deque(sorted(p for p, d in source.items() if d["kind"] in ("page", "query")))
    if args.limit:
        jobs = collections.deque(list(jobs)[: args.limit])
    done = set()
    if args.resume and (out / "partial.jsonl").exists():
        for r in map(json.loads, (out / "partial.jsonl").open()):
            if digest((out / r["file"]).read_bytes()) == r["sha256"]:
                rows.append(r)
                done.add(r["url"][len(ORIGIN) :])
        jobs = collections.deque(p for p in jobs if p not in done)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="chrome", args=FLAGS)
        ctx = await isolate(browser, source, blocked, missing)

        async def worker():
            page = await ctx.new_page()
            page.on("pageerror", lambda err: errors.append((page.url, str(err)[:240])))
            while jobs:
                p = jobs.popleft()
                await page.goto(BOX + p, timeout=30000)
                await page.wait_for_function(
                    'Array.isArray(self.__next_f) && document.querySelector("main h1") && Object.keys(document.querySelector("header")).some(x=>x.startsWith("__react"))',
                    timeout=12000,
                )
                await page.wait_for_timeout(2450 if p in ("/", "/fr") else 85)
                markup = await page.content()
                info = await page.evaluate("""()=>({title:document.title,lang:document.documentElement.lang,
                    links:[...document.links].map(a=>a.getAttribute('href')),
                    job:document.querySelector('#jobType')?.value||'', message:document.querySelector('textarea')?.value||''})""")
                dst = out / (digest(p.encode())[:24] + ".html.txt")
                raw = markup.encode()
                dst.write_bytes(raw)
                links.update(urldefrag(u).url for u in info["links"] if u.startswith("/"))
                row = dict(
                    url=ORIGIN + p,
                    file=dst.name,
                    sha256=digest(dst.read_bytes()),
                    html_sha256=digest(raw),
                    bytes=len(raw),
                    title=info["title"],
                    language=info["lang"],
                    links=len(info["links"]),
                    job=info["job"],
                    message=info["message"],
                )
                rows.append(row)
                with (out / "partial.jsonl").open("a") as log:
                    log.write(json.dumps(row) + "\n")
                if len(rows) % 100 == 0:
                    print(len(rows), "rendered", len(missing), "unresolved", len(errors), "errors", flush=True)

        await asyncio.gather(*(worker() for _ in range(args.jobs)))
        version = browser.version
        await ctx.close()
        try:
            await asyncio.wait_for(browser.close(), timeout=12)
        except asyncio.TimeoutError:
            print("Chrome close timed out after all checks.", flush=True)
    with (out / "manifest.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["url"]))
    summary = dict(
        browser=version,
        viewport=[1440, 960],
        urls=len(rows),
        missing=sorted(missing),
        unrecorded_links=sorted(links - set(source)),
        page_errors=errors,
        blocked=dict(blocked),
    )
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(str(summary)[:1000])
    (out / "partial.jsonl").unlink()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--limit", type=int)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--jobs", type=int, default=5)
    asyncio.run(replay(p.parse_args()))
