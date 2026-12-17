#!/usr/bin/env python3
"""Measure both sides of each compiled CSS breakpoint by replaying the original on disk."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
from playwright.async_api import async_playwright
from replay import BOX, FLAGS, isolate, records

WIDTHS = [320,360,390,639,640,767,768,960,1023,1024,1100,1200,1279,1280,1366,1440,1600]
ROUTES = ['/', '/fr', '/contact', '/fr/nous-joindre', '/toronto', '/fr/toronto',
          '/graffiti-removal-cost','/fr/cout-enlevement-graffiti',
          '/toronto/pressure-washing','/fr/toronto/lavage-a-pression',
          '/blog/graffiti-removal-methods-compared','/fr/blogue/methodes-enlevement-graffiti-comparees']
MEASURE = """async () => {
 await document.fonts.ready
 await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))
 const get=q=>document.querySelector(q)
 const visible=x=>x && x.getBoundingClientRect().height>0 && x.getBoundingClientRect().width>0
 const box=x=>{
   const rect=x.getBoundingClientRect(),s=getComputedStyle(x)
   return {left:rect.left,right:rect.right,height:rect.height,fontSize:s.fontSize,
    lineHeight:s.lineHeight,padding:s.padding,gap:s.gap,
    ...(s.display=='grid'?{gridTemplateColumns:s.gridTemplateColumns}:{})}
 }
 const sel=['header','header>div:first-child','header button[aria-label]:not([aria-controls])','header nav',
     'header a[href^="tel"]','header nav + div','main h1','main h1 span','main h2','main section',
     'main section:nth-of-type(2)','main table','main .grid','main form','main input[type=number]',
     'footer .grid','footer > div']
 const nav=[...get('header>div>div').children].filter(visible)
 const rects=nav.map(x=>x.getBoundingClientRect())
 const overhang=Math.max(0,...rects.map(r=>r.right-innerWidth))
 const overlap=rects.some((r,i)=>i>0 && r.left<rects[i-1].right-1)
 const comps=Object.fromEntries(sel.filter(q=>visible(get(q))).map(q=>[q,box(get(q))]))
 return {width:innerWidth, height:innerHeight, pageWidth:document.documentElement.scrollWidth,
     headerOverhang:overhang,headerOverlap:overlap,
     nav:visible(get('header nav'))?'wide':'compact',components:comps}
}"""

async def run(args):
    sources=records()
    blocked=Counter()
    missing=set()
    errors=[]
    rows=[]
    pw=await async_playwright().start()
    try:
        browser=await pw.chromium.launch(channel='chrome',args=FLAGS)
        version=browser.version
        ctx=await isolate(browser,sources,blocked,missing,args.export)
        page=await ctx.new_page()
        page.on('pageerror',lambda err:errors.append([page.url.removeprefix(BOX),str(err)]))
        for route in ROUTES:
            await page.goto(BOX+route,wait_until='load')
            await page.wait_for_timeout(1100 if route in ('/','/fr') else 145)
            for w in WIDTHS:
                await page.set_viewport_size(dict(width=w,height=900))
                row=await page.evaluate(MEASURE)
                row['path']=route
                rows.append(row)
                if row['pageWidth']>w or row['headerOverhang'] or row['headerOverlap']:
                    print(route,w,row['pageWidth'],row['headerOverhang'],row['headerOverlap'],flush=True)
        report=dict(source='Independent export' if args.export else 'Original HTML, CSS and scripts replayed from disk',
                    chrome=version,issues=errors,missing=sorted(missing),blockedRequests=blocked,
                    widths=WIDTHS,pages=ROUTES,measurements=len(rows),
                    overflow=sum(r['pageWidth']>r['width'] for r in rows),
                    headerOverhang=sum(r['headerOverhang']>0 for r in rows),
                    headerOverlap=sum(r['headerOverlap'] for r in rows),rows=rows)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        print({k:v for k,v in report.items() if k not in ('rows','pages')},flush=True)
        await ctx.close()
        try:
            await asyncio.wait_for(browser.close(),timeout=10)
        except asyncio.TimeoutError:
            print('Timed out waiting for Chrome shutdown acknowledgement',flush=True)
    finally:
        try:
            await asyncio.wait_for(pw.stop(),timeout=10)
        except asyncio.TimeoutError:
            print('Playwright driver shutdown acknowledgement timed out',flush=True)
    if missing or errors:raise SystemExit(1)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',type=Path,help='Optionally measure a built export instead of the original site.')
    parser.add_argument('--out',type=Path,required=True)
    asyncio.run(run(parser.parse_args()))
