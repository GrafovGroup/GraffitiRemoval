"""Compare captured React controls with the local implementation. Everything served from disk, no outgoing traffic."""

import argparse, asyncio, collections, hashlib, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
from replay import records, BOX, FLAGS, isolate

CALC = r"""async (quick)=>{
 const [surface,method,province]=document.querySelectorAll('main select'),
 area=document.querySelector('main input[type=number]'),rush=document.querySelector('main input[type=checkbox]'),
 set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set,
 link=document.querySelector('main a[href*="jobType"]'),out=[];
 const change=async (el,opt)=>{el.value=opt.value;el.dispatchEvent(new Event('change',{bubbles:true}));await Promise.resolve()};
 const areas=quick?[20,999]:[1,20,77,100,999,10000];
 for(const s of surface.options){
  await change(surface,s);
  for(const m of method.options){
   await change(method,m);
   for(const p of province.options){
    if(quick&&!['ON','QC'].includes(p.value))continue;
    await change(province,p);
    for(const urgent of [false,true]){
     if(rush.checked!==urgent)rush.click();await Promise.resolve();
     for(const a of areas){
      set.call(area,a);area.dispatchEvent(new Event('input',{bubbles:true}));await Promise.resolve();
      const href=link.getAttribute('href'),q=new URL(href,location.href).searchParams;
      if(+q.get('sqft')!==a||q.get('province')!==p.value||q.get('method')!==m.value||q.get('surface')!==s.value||!!q.get('emergency')!==urgent)throw Error('Stale '+href);
      out.push([s.value,m.value,p.value,urgent,a,href,[...link.previousElementSibling.children].map(e=>e.textContent.replace(/\s+/g,' ').trim())]);
     }
    }
   }
  }
 }
 if(out.length!==8*6*(quick?2:10)*2*areas.length)throw Error('Incomplete calculator');
 return out;
}"""
FAQ = """async()=>{
 const data=[];
 for(const b of document.querySelectorAll('main button[aria-expanded]')){
   if(b.getAttribute('aria-expanded')==='false') b.click();
   await Promise.resolve();
   if(b.getAttribute('aria-expanded')!=='true'||!b.nextElementSibling.textContent.trim())throw Error('FAQ failed');
   data.push([b.textContent.trim(),b.nextElementSibling.textContent.trim()]);
   b.click();await Promise.resolve();
   if(b.getAttribute('aria-expanded')!=='false')throw Error('FAQ close failed');
 }
 if(!data.length)throw Error('No FAQs');
 return data
}"""
PRESET = """()=>({jobType:document.querySelector('#jobType').value,message:document.querySelector('textarea').value,fields:[...document.querySelector('form').elements].map(e=>[e.tagName,e.name,e.type,e.required,e.pattern,e.minLength,e.maxLength,e.placeholder,e.autocomplete,e.options?[...e.options].map(o=>o.value):[]])})"""


async def exercise(browser, rows, dist, quick):
    blocked = collections.Counter()
    missing = set()
    errors = []
    result = {}
    ctx = await isolate(browser, rows, blocked, missing, dist)
    page = await ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))

    async def visit(path):
        await page.goto(BOX + path, timeout=35000)
        if dist is None:
            await page.wait_for_function(
                'Object.keys(document.querySelector("header")).some(x=>x.startsWith("__react"))'
            )
        await page.wait_for_timeout(190)

    for path in ["/graffiti-removal-cost", "/fr/cout-enlevement-graffiti"]:
        await visit(path)
        result["calculator " + path] = await page.evaluate(CALC, quick)
        print("Calculator", path, len(result["calculator " + path]), flush=True)
    for path in [
        "/faq",
        "/fr/faq",
        "/",
        "/fr",
        "/toronto/pressure-washing",
        "/fr/toronto/lavage-a-pression",
        "/toronto/commercial-graffiti-removal",
        "/fr/toronto/enlevement-graffiti-commercial",
    ]:
        await visit(path)
        result["answers " + path] = await page.evaluate(FAQ)
        if path in ("/", "/fr"):
            for i in range(3):
                b = page.locator("header button[aria-controls]").nth(i)
                await b.evaluate("b=>b.click()")
                await page.locator("#header-dropdown").wait_for(timeout=3000)
                result["menu " + path + " " + str(i)] = await page.locator("#header-dropdown a").evaluate_all(
                    'aa=>aa.map(a=>[a.getAttribute("href"),a.textContent.trim()])'
                )
                await b.evaluate("b=>b.click()")
                await page.locator("#header-dropdown").wait_for(state="hidden", timeout=3000)
    for path in sorted(
        p for p, d in rows.items() if d["kind"] == "query" or p in ("/contact", "/fr/nous-joindre")
    ):
        await visit(path)
        result["form " + path] = await page.evaluate(PRESET)
    await ctx.close()
    return result, dict(missing=sorted(missing), blocked=blocked, errors=errors)


async def run(args):
    rows = records()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="chrome", args=FLAGS)
        source, old = await exercise(browser, rows, None, args.quick)
        if args.source:
            print(str(old)[:500])
            return
        mirror, new = await exercise(browser, rows, args.export, args.quick)
        version = browser.version
        try:
            await asyncio.wait_for(browser.close(), timeout=12)
        except asyncio.TimeoutError:
            print("Chrome close timed out after all checks.", flush=True)
    report = dict(browser=version, original=old, offline=new, checks={})
    bad = 0
    for key, actual in mirror.items():
        expected = source[key]

        def sha(x):
            return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

        item = report["checks"][key] = dict(
            samples=len(actual) if isinstance(actual, list) else 1,
            original=sha(expected),
            offline=sha(actual),
            matched=expected == actual,
        )
        if expected != actual:
            bad += 1
            print(
                key,
                str(next(((a, b) for a, b in zip(expected, actual) if a != b), [expected, actual]))[:650]
                if isinstance(actual, list)
                else str([expected, actual])[:450],
            )
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(len(source), "comparisons,", bad, "mismatches", old, new)
    if bad or any((old["missing"], old["errors"], new["missing"], new["errors"], new["blocked"])):
        sys.exit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("export", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--source", action="store_true")
    p.add_argument("--quick", action="store_true")
    asyncio.run(run(p.parse_args()))
