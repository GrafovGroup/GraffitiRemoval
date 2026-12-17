#!/usr/bin/env python3
"""WebKit regression test for the offline project. No machine-external requests are allowed.

Run from a copy with editable/dist built and a local Playwright WebKit installation.
  python3 tools/webkit.py
  python3 tools/webkit.py --project OTHER_PROJECT --sample
Supply PLAYWRIGHT_BROWSERS_PATH if the local browser is in a separate cache.
"""
import argparse
import asyncio
import csv
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
SIZES = ((1440, 960), (390, 844))
FIRST = [
    "/", "/fr", "/contact", "/fr/nous-joindre", "/graffiti-removal-cost", "/fr/cout-enlevement-graffiti",
    "/faq", "/fr/faq", "/toronto", "/fr/toronto", "/toronto/pressure-washing", "/fr/toronto/lavage-a-pression",
    "/products", "/fr/produits", "/cities", "/fr/villes", "/blog", "/fr/blogue",
    "/blog/graffiti-removal-methods-compared", "/fr/blogue/graffiti-removal-methods-compared",
    "/ontario", "/fr/ontario", "/pressure-washing", "/fr/lavage-a-pression",
    "/fr/toronto/pressure-washing", "/toronto/enlevement-graffiti-commercial",
]

INSPECT = r"""async ({width, exercise}) => {
 const all = (selector,node=document) => [...node.querySelectorAll(selector)];
 const one = (selector,node=document) => node.querySelector(selector);
 const issues = [];
 const expect = (ok, name) => { if (!ok) issues.push(name) };
 const isMobile = width < 500;
 const images=Array.from(document.images);
 for (const img of images) img.loading='eager';
 await Promise.all(images.map(async img=>{
   try { await img.decode(); } catch(e) { issues.push('decode '+img.currentSrc.replace(location.origin,'')); }
   expect(img.complete && img.naturalWidth > 0, 'empty image');
 }));
 await document.fonts.ready;
 const fonts=[...document.fonts];
 expect(fonts.some(f=>f.status==='loaded'), 'no font loaded');
 for(const f of fonts.filter(f=>f.status==='error')) issues.push('font '+f.family);
 const root=document.documentElement;
 const rectWidth=root.clientWidth;
 expect(innerWidth===width,'unexpected viewport '+innerWidth);
 expect(root.scrollWidth<=width+1,'horizontal page overflow '+root.scrollWidth);
 expect(document.querySelectorAll('main h1').length===1, 'main heading count');
 expect(one('script[src="/interface.js"]') && one('header.fixed') && one('main') && one('footer'),'missing shell');
 const height=root.scrollHeight;
 const alerts=[];
 for(const n of all('h1,h2,h3,main p,main li,main label,main input,main textarea,main select,main button,main blockquote,main th,main td,footer p')) {
   if(n.offsetWidth<3 || n.closest('[hidden],[inert]')) continue;
   const r=n.getBoundingClientRect();
   if(r.left>=-2 && r.right<=rectWidth+2)continue;
   let scrollable=false;
   for(let e=n.parentElement;e && e!==document.body;e=e.parentElement){
     if(['scroll','auto'].includes(getComputedStyle(e).overflowX) && e.scrollWidth>e.clientWidth){scrollable=true; break;}
   }
   if(!scrollable && alerts.length<3)alerts.push(n.tagName+' '+Math.round(r.left)+'..'+Math.round(r.right)+' '+n.textContent.trim().slice(0,40));
 }
 if(alerts.length)issues.push('overflow '+alerts.join(' | '));
 const schema=all('script[type="application/ld+json"]');
 for(const n of schema) JSON.parse(n.textContent);
 const external=all('a[href]').filter(a=>!['tel:','mailto:'].includes(a.protocol) && a.origin!==location.origin);
 expect(!external.length, 'non-local anchors');
 const links=Array.from(document.links).filter(a=>a.origin===location.origin);
 const destinations=new Set(links.map(a=>a.pathname));
 for(const a of links){
   if(a.hash && a.pathname===location.pathname) expect(document.getElementById(decodeURIComponent(a.hash.slice(1))), 'fragment '+a.hash);
 }
 const lang=root.lang;
 const alts=Object.fromEntries(all('link[hreflang]').map(n=>[n.hreflang,new URL(n.href).pathname]));
 const alternate=one('link[hreflang="'+(lang.startsWith('en')?'fr':'en')+'-CA"]');
 const switches=all('header.fixed a').filter(a=>['FR','EN','Français','English'].includes(a.textContent.trim()));
 expect(switches.length===2 && switches.every(a=>a.pathname===new URL(alternate.href).pathname),'language controls');
 const answers=all('main button[aria-expanded]');
 for(const control of answers){
   const original=control.getAttribute('aria-expanded');
   control.click();
   expect(control.getAttribute('aria-expanded')!==original && control.nextElementSibling.textContent.trim().length>0, 'accordion did not toggle');
   control.click();
   expect(control.getAttribute('aria-expanded')===original,'accordion did not restore');
 }
 let menus=0;
 if(exercise) {
   if(isMobile) {
     const toggle=one('header.fixed button[aria-label="Open menu"]');
     expect(toggle?.offsetWidth>0,'missing mobile menu control');
     toggle.click();
     expect(toggle.getAttribute('aria-expanded')==='true' && document.body.style.overflow==='hidden','mobile menu did not open');
     document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));
     expect(toggle.getAttribute('aria-expanded')==='false' && !document.body.style.overflow,'mobile menu did not close');
     menus++;
   } else {
     const controls=all('header.fixed button[aria-controls="header-dropdown"]');
     expect(controls.length===3, 'desktop menu count');
     for(const toggle of controls) {
       expect(toggle.offsetWidth>0, 'hidden menu trigger');
       toggle.click();
       const panel=one('#header-dropdown');
       expect(toggle.getAttribute('aria-expanded')==='true' && panel?.offsetWidth>0 && panel.querySelectorAll('a').length>0,'desktop menu did not open');
       for(const a of all('a',panel)) {
         expect(a.origin===location.origin,'external menu target');
         destinations.add(a.pathname);
       }
       document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));
       expect(!one('#header-dropdown'),'desktop menu did not close');
       menus++;
     }
   }
 }
 let calculator=0, form=0;
 const area=one('main input[type="number"]');
 if(area) {
   const box=area.closest('.not-prose');
   const [surface,method,province]=all('select',box);
   surface.value='stone';method.value='laser';province.value='BC';area.value='125';
   one('input[type="checkbox"]',box).checked=true;
   area.dispatchEvent(new Event('input',{bubbles:true}));
   const url=new URL(one('a[href*="jobType="]',box).href), q=url.searchParams;
   expect(url.origin===location.origin && q.get('jobType')==='emergency-removal' && q.get('emergency')==='1' &&
          q.get('estimate')?.replace(/[\s,]/g,'')==='$1800-$4500','calculator handoff');
   calculator++;
 }
 const quote=one('form');
 if(quote) {
   const job=one('#jobType',quote), email=one('#email',quote), message=one('#message',quote);
   const q=new URLSearchParams(location.search);
   if(q.has('jobType'))expect(job.value===q.get('jobType'),'job prefill');
   if(q.has('estimate'))expect(message.value.includes(q.get('estimate')),'estimate prefill');
   email.value='invalid';
   email.dispatchEvent(new FocusEvent('blur'));
   expect(email.getAttribute('aria-invalid')==='true','email validation');
   email.value='offline@example.invalid';
   email.dispatchEvent(new Event('input',{bubbles:true}));
   expect(!email.hasAttribute('aria-invalid'),'email error not cleared');
   form++;
 }
 return {issues,lang,title:document.title,alts,description:one('meta[name="description"]')?.content,
         robots:one('meta[name="robots"]')?.content,h1:one('main h1')?.textContent || '',canonical:one('link[rel=canonical]')?.href,
         schemas:schema.length,images:images.length,fonts:fonts.filter(f=>f.status==='loaded').length,links:links.length,
         destinations:[...destinations],height,answers:answers.length,menus,calculator,form};
}"""


def load_routes():
    rows = {}
    for file in ("pages.csv", "query-content.csv"):
        with (ROOT / "docs" / file).open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                rows[row["path"]] = row
    listed = [k for k, row in rows.items() if row["sitemap"] == "1"]
    queries = [k for k in rows if "?" in k]
    sample = (ROOT / "docs/screen-sample.txt").read_text().splitlines()
    priority = list(dict.fromkeys(FIRST + queries + listed + sample))
    assert set(priority) <= set(rows)
    return rows, priority


def normalized(s):
    return re.sub(r"\s+", "", s)


async def test(base, args):
    rows, priority = load_routes()
    remaining = sorted(set(rows) - set(priority), key=lambda p: (rows[p]["en"], p))
    urls = priority if args.sample else priority + remaining
    if args.limit:
        urls = urls[:args.limit]
    site = args.project / 'dist'
    redirects = json.loads((site / "redirects.json").read_text())
    valid = set(rows) | set(redirects)
    exercised = set(priority)
    results, retries, errors = [], [], []
    requests = Counter()
    timestamp = time.monotonic()

    async with async_playwright() as pw:
        browser = await pw.webkit.launch(headless=True)
        print("WebKit", browser.version, "initial sample", len(priority), "planned per viewport", len(urls), flush=True)

        async def viewport(width, height):
            for pos in range(0, len(urls), 320):
                ctx = await browser.new_context(
                    viewport={"width": width, "height": height}, device_scale_factor=1,
                    is_mobile=width < 500, has_touch=width < 500, locale="en-CA",
                    reduced_motion="reduce", service_workers="block",
                )
                problems = []
                pending = set()

                async def reject(route):
                    problems.append("blocked external URL " + route.request.url)
                    requests["external_attempts"] += 1
                    await route.abort()

                await ctx.route(re.compile(r"^(?!" + re.escape(base) + r"/|data:|blob:)"), reject)
                page = await ctx.new_page()

                def sent(r):
                    pending.add(r)
                    requests[r.resource_type] += 1
                    if r.method != "GET":
                        problems.append("unexpected method " + r.method)
                    if not r.url.startswith((base + "/", "data:", "blob:")):
                        problems.append("nonlocal request " + r.url)

                def failed(r):
                    pending.discard(r)
                    problems.append("load failed " + r.url.removeprefix(base) + " " + str(r.failure))

                def response(r):
                    if r.status >= 400:
                        problems.append("HTTP " + str(r.status) + " " + r.url.removeprefix(base))

                def console(m):
                    if m.type == "error":
                        problems.append("console " + m.text[:240].replace(base, ""))

                page.on("request", sent)
                page.on("requestfinished", lambda r: pending.discard(r))
                page.on("requestfailed", failed)
                page.on("response", response)
                page.on("console", console)
                page.on("pageerror", lambda e: problems.append("script " + str(e)[:240].replace(base, "")))
                try:
                    for path in urls[pos:pos + 320]:
                        if args.seconds and time.monotonic() - timestamp > args.seconds:
                            return
                        expected = rows[path]
                        data = {}
                        for attempt in range(2):
                            problems.clear()
                            pending.clear()
                            if attempt:
                                await asyncio.sleep(0.16)
                            try:
                                res = await page.goto(base + path, wait_until="load", timeout=30000)
                                if not res or res.status != 200:
                                    problems.append("navigation failed")
                                data = await asyncio.wait_for(page.evaluate(INSPECT, {
                                    "width": width, "exercise": path in exercised,
                                }), timeout=25)
                                problems.extend(data.pop("issues"))
                                if data.pop("lang") != expected["lang"]:
                                    problems.append("language")
                                if normalized(data.pop("title")) != normalized(expected["title"]):
                                    problems.append("page title")
                                if data.pop("description") != expected["description"]:
                                    problems.append("description")
                                if data.pop("robots") != expected["robots"]:
                                    problems.append("robots")
                                if data.pop("alts") != {"en-CA": expected["en"], "fr-CA": expected["fr"],
                                                        "x-default": expected["x_default"]}:
                                    problems.append("alternate language metadata")
                                if normalized(data.pop("h1")) != normalized(expected["h1"]):
                                    problems.append("H1")
                                canonical = data.pop("canonical")
                                if not canonical or (urlsplit(canonical).path or "/") != expected["canonical"]:
                                    problems.append("canonical")
                                if data["schemas"] != len(expected["schema"].split(" | ")):
                                    problems.append("JSON-LD block count")
                                for dest in data.pop("destinations"):
                                    if dest not in valid:
                                        problems.append("unknown link " + dest)
                                before = time.monotonic()
                                while pending and time.monotonic() - before < 1.5:
                                    await asyncio.sleep(0.01)
                                if pending:
                                    problems.append("pending requests")
                            except Exception as exc:
                                problems.append("browser " + str(exc)[:320].replace(base, ""))
                            if not attempt and problems and all(
                                p.startswith("load failed") and re.search("cancel|abort", p, re.I) for p in problems
                            ):
                                retries.append(dict(viewport=width, path=path, initial=list(problems)))
                                continue
                            break
                        entry = dict(path=path, viewport=width, **data)
                        if problems:
                            entry["issues"] = list(problems)
                            if len(errors) < 8:
                                print("Issue", width, path, problems[:3], flush=True)
                            errors.append(entry)
                        results.append(entry)
                        if len(results) in (20,100) or len(results) % 400 == 0:
                            print(len(results), "pages", len(errors), "with issues",
                                  round(time.monotonic() - timestamp, 1), "s", flush=True)
                finally:
                    await ctx.close()

        if args.serial:
            for size in SIZES:
                await viewport(*size)
        else:
            await asyncio.gather(*(viewport(*size) for size in SIZES))
        version = browser.version
        await browser.close()

    totals = {
        field: sum(item.get(field, 0) for item in results)
        for field in ("schemas", "images", "fonts", "links", "answers", "menus", "calculator", "form")
    }
    coverage = {}
    for width, height in SIZES:
        seen = {x["path"] for x in results if x["viewport"] == width}
        coverage[f"{width}x{height}"] = dict(
            paths=sum("?" not in p for p in seen), queries=sum("?" in p for p in seen),
            sitemap=sum(rows[p]["sitemap"] == "1" for p in seen),
            canonical_paths=sum(rows[p]["canonical"] == p for p in seen),
            aliases=sum("?" not in p and rows[p]["canonical"] != p for p in seen),
            languages=dict(Counter(rows[p]["language"] for p in sorted(seen))),
            families=dict(Counter(rows[p]["family"] for p in sorted(seen))),
            complete=len(seen) == len(rows),
        )
    summary = dict(
        browser="Playwright WebKit " + version, coverage=coverage, tests=len(results),
        totals=totals, problems=len(errors), retried_cancellations=len(retries),
        requests=dict(requests), external_attempts=requests["external_attempts"],
        seconds=round(time.monotonic() - timestamp, 1),
        notes=[
            "Each browser context used one page. Tests used only the local Python preview on 127.0.0.1.",
            "Remote traffic was blocked. No quote was submitted. The form test uses a blur event and corrections.",
            "Compared language, title, description, H1, robots, canonical path, alternates and JSON-LD count to the public HTML inventories.",
            "Checked image decoding, fonts, content bounds, local targets, fragments, language controls and FAQ toggles.",
            "Exercised menus on the reference sample, sitemap pages and quote presets. Checked both calculators.",
            "WebKit mobile emulation uses touch, a mobile layout viewport and device scale 1. No physical iPhone was used.",
        ],
    )
    if not args.dry_run:
        args.out.write_text(json.dumps(dict(summary=summary,retries=retries,
            checks=sorted(results,key=lambda x:(x['path'],x['viewport']))),
            ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    if errors:
        raise SystemExit(1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", type=Path, default=ROOT / "editable")
    p.add_argument("--out", type=Path, default=ROOT / "docs/webkit.json")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--sample", action="store_true", help="Use priority routes only")
    p.add_argument("--serial", action="store_true", help="One tab total instead of one per viewport")
    p.add_argument("--limit", type=int)
    p.add_argument("--seconds", type=int, help="Optional wall-time budget for a measured subset")
    args=p.parse_args()
    server = subprocess.Popen(
        [sys.executable, "-B", str(args.project / "project.py"), "serve", "--port", "0"],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        line=server.stdout.readline()
        m=re.fullmatch(r"Preview at (http://127\.0\.0\.1:\d+)/ \(Ctrl\+C to stop\)\n",line)
        if not m:
            raise RuntimeError("Could not start the project loopback server")
        asyncio.run(test(m[1],args))
    finally:
        if server.poll() is None:
            server.terminate()
        server.wait()


if __name__ == "__main__":
    main()
