#!/usr/bin/env python3
"""Compare an unmodified export against the offline archive. Python 3.9+, no dependencies."""
from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, unquote, urlsplit, urljoin

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://graffitiremoval.ca'
SCRIPT = re.compile(r'<script\b([^>]*)>(.*?)</script>', re.S)
SEO = re.compile(r'<title>.*?</title>|<meta [^>]*>|<link rel="(?:canonical|alternate|icon|apple-touch-icon|manifest)"[^>]*>', re.S)
SWITCH = re.compile(r'href="([^"]+)">(?:FR|EN|Français|English)</a>')
IMAGE = re.compile(r'/_next/image\?url=[%\w.~_-]+(?:&amp;|&)w=\d+(?:&amp;|&)q=\d+')
ELEMENTS = re.compile(r'<(?:main|article|section|footer|a|p|h[1-6]|form|input|textarea|select|label|option|details|summary|button|table|th|tr|td|img|svg|link|video|source)\b[^>]*>')
TAGS = re.compile(r'<[^>]+>')


def require(ok, *items):
    if not ok:
        raise ValueError(items)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return map(json.loads, (ROOT / 'archive' / (name + '.jsonl')).read_text(encoding='utf8').splitlines())


def metadata(source):
    return [v for v in SEO.findall(source) if not v.startswith(('<meta char', '<meta name="next-size', '<meta http-equiv='))]


def visible(source):
    # Ignore React component comments, streaming placeholders and block indentation.
    text = TAGS.sub('', source)
    return re.sub(r'\s+', '', html.unescape(text))


def nav(source):
    payload = ''.join(json.loads(part)[1] for part in re.findall(
        r'self\.__next_f\.push\((\[1,.*?\])\)</script>', source, re.S))
    return json.JSONDecoder().raw_decode(payload.split('"navMenu":', 1)[1])[0]


def verify_assets(export, rows, tally):
    variants = {}
    browser = [r for r in read('representations') if r['mode'] == 'browser']
    alternatives = json.loads((ROOT / 'recovery/media.json').read_text(encoding='utf8'))
    missing = {path: alt for path, alt in alternatives.items() if not (ROOT / path).is_file()}
    if missing:
        # Check all absent captures, even JPEG and WebP alternatives that the
        # current AVIF-only static export does not need at runtime.
        inventory = {r['path']: r for r in [*rows.values(), *browser, *read('webp')]}
        for path, alt in missing.items():
            require(inventory[path]['mime'] == inventory[alt]['mime'], 'substitute type', path)
            require(sha(ROOT / alt) == inventory[alt]['sha256'], 'substitute digest', path, alt)
        tally['archive_media_substitutions'] = len(missing)

    def selected_digest(row):
        if row['path'] in missing:
            tally['export_media_substitutions'] += 1
            return inventory[missing[row['path']]]['sha256']
        return row['sha256']

    expected = {k.replace('/_next/static/', '/static/'): selected_digest(r) for k, r in rows.items()
                if r['kind'] == 'asset' and not k.endswith('.js') and r['path'].startswith('site/')}
    for item in browser:
        url = item['url'].removeprefix(ORIGIN)
        query = parse_qs(urlsplit(url).query)
        ext = {'image/avif': '.avif', 'image/webp': '.webp', 'image/jpeg': '.jpg', 'image/png': '.png'}[item['mime']]
        original = query['url'][0]
        require(original in expected, 'missing source image', original)
        dest = '/resized/' + query['w'][0] + str(Path(original).with_suffix(ext))
        require(dest not in expected and item['status'] == 200, 'duplicate or failed image', dest)
        expected[dest] = selected_digest(item)
        variants[url] = dest
    require(set(variants) == {p for p, r in rows.items() if r['kind'] == 'variant'}, 'image representation set')
    for path, digest in expected.items():
        require(sha(export / path[1:]) == digest, 'asset or discovery file hash', path)
    tally.update(browser_variants=len(variants), other_static_assets=len(expected) - len(variants))
    for name in ('interface.js', 'interface.css'):
        require(sha(export / name) == sha(ROOT / 'recovery' / name), 'local controls', name)
    require(list(export.rglob('*.js')) == [export / 'interface.js'], 'unexpected client runtime')
    for path in export.rglob('*.css'):
        for url in re.findall(r'url\([\'"]?([^\'")]+)', path.read_text(encoding='utf8')):
            if url.startswith(('data:', '#', '%23')):
                continue
            require(urljoin('/' + path.relative_to(export).as_posix(), url) in expected, 'CSS URL', path, url)
            tally['css_references'] += 1
    for icon in json.loads((export / 'manifest.webmanifest').read_text(encoding='utf8'))['icons']:
        require(icon['src'] in expected, 'manifest icon')
        tally['manifest_icons'] += 1
    return expected, variants


def inspect(export):
    tally = Counter()
    rows = {r['url'][len(ORIGIN):]: r for r in read('responses') if r['url'].startswith(ORIGIN + '/')}
    pages = {k for k, r in rows.items() if r['kind'] == 'page'}
    generated = {'/' + p.parent.relative_to(export).as_posix().strip('.'): p for p in export.rglob('index.html')}
    require(pages == set(generated), 'path set mismatch', pages ^ set(generated))
    assets, variants = verify_assets(export, rows, tally)
    redirects = json.loads((export / 'redirects.json').read_text(encoding='utf8'))
    require(set(redirects) == {k for k, r in rows.items() if r['kind'] == 'redirect'
                                and r['location'].startswith(ORIGIN + '/')}, 'same-origin redirect set')
    for route, (code, dest) in redirects.items():
        require(rows[route]['status'] == code and rows[route]['location'] == ORIGIN + dest, 'redirect', route)
        seen = {route}
        while dest in redirects:
            require(dest not in seen, 'redirect loop', route)
            seen.add(dest)
            dest = redirects[dest][1]
        require(urlsplit(dest).path in pages | set(assets), 'redirect to missing target', route, dest)
    tally['explicit_redirects'] = len(redirects)
    fragments, ids, menus = [], {}, {}
    for path, row in sorted(rows.items()):
        if row['kind'] not in ('page', 'query'):
            continue
        route = urlsplit(path).path
        original = (ROOT / row['path']).read_text(encoding='utf8')
        target = generated[route].read_text(encoding='utf8')
        require(metadata(original) == metadata(target), 'metadata', path)
        tally['metadata_tags'] += len(metadata(target))

        def schema(text):
            return [json.loads(v) for tag, v in SCRIPT.findall(text) if 'application/ld+json' in tag]

        require(schema(original) == schema(target), 'JSON-LD', path)
        tally['json_ld'] += len(schema(target))
        scripts = [(tag, v) for tag, v in SCRIPT.findall(target) if 'application/ld+json' not in tag]
        require([t for t, _ in scripts] == [' id="nav-menu" type="application/json"', ' defer src="/interface.js"'],
                'unexpected runtime', path)
        require('app.wtf.ca' not in target and '/_next/' not in target and '/api/' not in target
                and '<iframe' not in target and '{{switch}}' not in target, 'outgoing dependency', path)
        require("connect-src 'none'" in target and "form-action 'none'" in target, 'CSP', path)
        require('<html lang="' + row['language'] + '">' in target, 'locale', path)
        if row['language'] not in menus:
            menu = nav(original)
            menus[row['language']] = menu
            for item in menu['products'] + menu['industries'] + [
                    city for group in menu['citiesByProvince'] for city in group['cities']]:
                href = item['href']
                require(href in pages or href in redirects, 'dropdown destination', href)
                tally['menu_entries'] += 1
        require(json.loads(scripts[0][1]) == menus[row['language']], 'menu data', path)
        before = SCRIPT.sub('', original)
        before = re.sub(r'<template id="B:0"></template>.*?<template id="B:1"></template>', '', before, flags=re.S)
        after = SCRIPT.sub('', target)
        require(visible(before) == visible(after), 'server text changed', path)
        count = before.count('<iframe ')
        require(count == after.count('class="offline-map"'), 'map replacement count', path)
        for height, name in re.findall(r'<iframe [^>]*height="(\d+px)"[^>]*title="Map of ([^"]+)"', before):
            require('class="offline-map" style="height:' + height + '" aria-label="' + name + ' · ' in after,
                    'map dimensions or label', path)
        tally['maps_localized'] += count
        language = 'en' if row['language'].startswith('fr') else 'fr'
        alternate = re.search(r'hrefLang="' + language + r'-CA" href="([^"]+)"', before)[1]
        peer = urlsplit(alternate).path or '/'
        require(peer in pages and SWITCH.findall(after) == [peer, peer], 'language switches', path)
        tally['language_links_changed'] += sum(href != peer for href in SWITCH.findall(before))

        def compare_image(m):
            tally['responsive_references'] += 1
            return variants[html.unescape(m[0])]

        expected = IMAGE.sub(compare_image, before.replace('/_next/static/', '/static/'))
        expected = SWITCH.sub(lambda m: m[0].replace('href="' + m[1] + '"', 'href="' + peer + '"'), expected)
        wanted = [e for e in ELEMENTS.findall(expected) if 'as="script"' not in e]
        actual = [e for e in ELEMENTS.findall(after) if 'href="/interface.css"' not in e]
        if wanted != actual:
            mismatch = next(((a, b) for a, b in zip(wanted, actual) if a != b), ())
            raise ValueError(('changed element or attribute', path, len(wanted), len(actual), str(mismatch)[:550]))
        tally['compared_elements'] += len(actual)
        tally['image_elements'] += after.count('<img ')
        tally['forms'] += after.count('<form ')
        tally['calculators'] += after.count('type="number"')
        tally['faq_controls'] += after.count('aria-expanded=') - 4
        for ref in re.findall(r'(?:\ssrc="|\sposter="|url\([\'"]?)([^\s\'")]+)', after):
            if ref.startswith('data:'):
                continue
            if ref.startswith('#'):
                require('id="' + ref[1:] + '"' in target, 'SVG fragment', path, ref)
            else:
                require(ref.startswith('/') and urlsplit(ref).path in assets, 'media URL', path, ref)
        for link in re.findall(r'<link\b[^>]+>', after):
            if re.search(r'rel="(?:stylesheet|preload|icon|apple-touch-icon|manifest)"', link):
                for value in re.findall(r' href="([^"]*)"', link):
                    require(value == '/interface.css' or value in assets, 'link resource', path, value)
        ids[route] = set(re.findall(' id="([^"]+)"', after))
        for raw in re.findall(r'<a\b[^>]*?\shref="([^"]+)"', after):
            href = html.unescape(raw)
            if href.startswith(('tel:', 'mailto:')):
                tally['contact_links'] += 1
                continue
            require(href.startswith(('/', '#')) and not href.startswith('//'), 'outgoing link', path, href)
            url = urlsplit(urljoin(ORIGIN + route, href))
            require(url.path in pages or url.path in redirects, 'missing destination', path, href)
            if url.query:
                require(rows[href]['kind'] == 'query', 'unverified query', path, href)
            if url.fragment:
                fragments.append((route, url.path, unquote(url.fragment)))
            tally['internal_links'] += 1
        tally['quote_presets' if row['kind'] == 'query' else 'page_paths'] += 1
    for source, path, location in fragments:
        require(location in ids[path], 'fragment target', source, path, location)
    tally['fragment_checks'] = len(fragments)
    for route in ('/404', '/fr/404'):
        doc = (export / (route[1:] + '.html')).read_text(encoding='utf8')
        original = (ROOT / rows[route]['path']).read_text(encoding='utf8')
        require(metadata(doc) == metadata(original), 'error metadata', route)
        require('Page Not Found' in doc and 'app.wtf.ca' not in doc and '/_next/' not in doc, 'error document', route)
        require('id="main-content"' in doc and 'id="nav-menu"' in doc, 'error navigation', route)
        tally['error_documents'] += 1
    print(json.dumps(dict(tally), indent=2, sort_keys=True))


if __name__ == '__main__':
    inspect(Path(sys.argv[1]))
