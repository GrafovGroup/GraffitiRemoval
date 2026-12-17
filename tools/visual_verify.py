#!/usr/bin/env python3
"""Cross-check all source and local screenshot results, source digests and local HTML bytes."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit
from visual import REF,ORIGIN

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def summarize(export,verify):
    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))
    index=read(REF/'index.json')
    lookup={r['image']:r for r in index}
    meta=read(verify/'coverage.json')
    comparison=read(verify/'full-pages.json')
    states=read(verify/'states.json')
    original=read(verify/'breakpoints-original.json')
    local=read(verify/'breakpoints-local.json')
    if original['pages']!=local['pages'] or original['widths']!=local['widths']:
        raise ValueError('Breakpoint plan mismatch')
    for evidence in [local,original]:
        if evidence['missing'] or evidence['issues']:raise ValueError('Missing asset or script error during breakpoint audit')
        if len(evidence['pages'])*len(evidence['widths'])!=len(evidence['rows']):raise ValueError('Missing measurement')
    if meta['liveCaptureIssues'] or states['issues'] or comparison['rowsWithIssues']:raise ValueError('Check browser reports')
    if len(lookup)!=len(index):raise ValueError('Duplicate source capture')
    checked=set()
    rows=comparison['results']+states['results']
    for entry in rows:
        image=entry['image']
        src=lookup[image]
        if image in checked:raise ValueError('Duplicate comparison '+image)
        checked.add(image)
        if entry['originalSHA256']!=digest(REF/image):raise ValueError('Image hash mismatch '+image)
        route=src['url'].removeprefix(ORIGIN)
        if route!=entry['path'] or src['status']!=entry['status']:raise ValueError('Wrong local URL or status '+image)
        path=urlsplit(route).path
        if src['status']==404:
            file=export/('fr/404.html' if path.startswith('/fr/') else '404.html')
        else:
            file=export/path.lstrip('/')/'index.html'
        if not file.resolve().is_relative_to(export.resolve()):raise ValueError('Invalid export path')
        if digest(file)!=entry['localHTMLSHA256']:raise ValueError('Local HTML mismatch '+image)
    if checked!=lookup.keys():raise ValueError('Not all screenshots covered')
    counts=Counter((r['group'],r['language'],bool(r['state'])) for r in index)
    return dict(compared=len(rows),sourceJPEGsChecked=len(checked),localHTMLHashesChecked=len(rows),
                sourceURLCount=len(set(r['url'] for r in index)),sitemapCount=meta['gallerySitemapURLs'],
                liveBrowser=meta['chrome'],localBrowser=comparison['browser'],
                pageShapes=meta['layoutGroups'],imagesByGroup=[
                    dict(group=group,englishPages=counts[group,'en',False],frenchPages=counts[group,'fr',False],
                         englishStates=counts[group,'en',True],frenchStates=counts[group,'fr',True])
                    for group in sorted({r['group'] for r in index})],
                sourceResponseDigestsWithoutAMatch=sorted(meta['sourceDigests']['unmatched']),
                allCaptures=dict(byteIdentical=sum(x['equalJPEG'] for x in rows),
                    sameDimensions=sum(not x['differentAreaPixels'] for x in rows),
                    medianMeanChannelError=median(x['meanChannelError'] for x in rows),
                    medianPercentOver10=median(x['percentOver10'] for x in rows),
                    maxPercentOver10=max(x['percentOver10'] for x in rows),
                    underOnePercentOver10=sum(x['percentOver10']<1 for x in rows),
                    inspect=[r['image'] for r in rows if r['differentAreaPixels'] or r['percentOver10']>=1]),
                breakpointMeasurements=len(local['rows']),
                originalHeaderOverhangs=original['headerOverhang'],localHeaderOverhangs=local['headerOverhang'],
                localPageOverflows=local['overflow'],
                rebuildFiles={p:digest(export/p) for p in ('interface.css','interface.js')})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('export',type=Path)
    p.add_argument('--reports',type=Path,default=REF/'verification')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    result=summarize(args.export,args.reports)
    if args.out is None and (args.reports/'summary.json').is_file():
        expected=json.loads((args.reports/'summary.json').read_text(encoding='utf-8'))
        if result!=expected:raise ValueError('Summary, assets or reports have changed since verification')
    if args.out:
        args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(result)
