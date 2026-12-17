#!/usr/bin/env python3
"""Extract an editable and network-independent project from the archived responses."""
import argparse
from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ORIGIN = 'https://graffitiremoval.ca'
SCRIPT = re.compile(r'<script\b([^>]*)>(.*?)</script>', re.S)
IMAGE = re.compile(r'/_next/image\?url=[\w.%~-]+(?:&amp;|&)w=\d+(?:&amp;|&)q=\d+')
SWITCH = re.compile(r'href="([^"]+)">(FR|EN|Français|English)</a>')
MAP = re.compile(r'<iframe src="https://maps.google.com/[^"]*" width="100%" height="(\d+px)" [^>]*title="Map of ([^"]*)"></iframe>')
SECTION = re.compile(r'<section (?:(?!<section).)*?</section>', re.S)
LAYOUT = """<!DOCTYPE html>
<html lang="{{language}}">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-src 'none'; worker-src 'none'; object-src 'none'">
{{head}}
<link rel="stylesheet" href="/interface.css">
<script id="nav-menu" type="application/json">{{menu}}</script>
<script defer src="/interface.js"></script>
</head>
{{body_tag}}
{{body}}
</body>
</html>
"""


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    path.write_bytes(data.encode('utf8'))


def records(name):
    return map(json.loads, (ROOT / 'archive' / (name + '.jsonl')).read_text(encoding='utf8').splitlines())


def assets(entries, draft):
    browser = {r['url']: r for r in records('representations') if r['mode'] == 'browser'}
    # A publishable copy may omit two photo families. Keep each requested path
    # in the output, substituting only an explicitly mapped, captured body.
    alternatives = json.loads((HERE / 'media.json').read_text(encoding='utf8'))
    substitutes = 0
    files, images = {}, {}
    for path, entry in entries.items():
        if entry['status'] != 200:
            continue
        if entry['kind'] == 'asset' and entry['path'].startswith('site/') and not path.endswith('.js'):
            dest = path.replace('/_next/static/', '/static/')
        elif entry['kind'] == 'variant':
            if entry['url'] in browser:
                entry = browser[entry['url']]
            elif not draft:
                raise ValueError('Missing browser image ' + path)
            query = parse_qs(urlsplit(path).query)
            picture = query['url'][0]
            extension = {'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/png': '.png',
                         'image/avif': '.avif'}[entry['mime']]
            if not picture.startswith('/images/') or query['q'] != ['75']:
                raise ValueError(path)
            dest = '/resized/' + query['w'][0] + picture.rsplit('.', 1)[0] + extension
            images[path] = dest
        else:
            continue
        if dest in files or not re.fullmatch(r'/[a-zA-Z0-9_./~-]+', dest) or '..' in dest:
            raise ValueError('Invalid or repeated asset path ' + dest)
        source = entry['path']
        if source in alternatives and not (ROOT / source).is_file():
            source = alternatives[source]
            if not re.fullmatch(r'archive/(?:browser|webp|variants)/[a-f0-9]{24}\.(?:jpg|avif|webp)', source):
                raise ValueError('Invalid alternate capture ' + source)
            substitutes += 1
        files[dest] = ROOT / source
    if substitutes:
        print('Using', substitutes, 'alternate image files from media.json. Restore original bodies for full fidelity.')
    return files, images


def flight(original):
    return ''.join(json.loads(t)[1] for t in re.findall(
        r'self\.__next_f\.push\((\[1,.*?\])\)</script>', original, re.S))


def not_found(tree):
    """Render just the simple public notFound component, without running the Next.js client."""
    if isinstance(tree, str):
        return html.escape(tree, quote=False)
    if not tree or tree[0] != '$':
        return ''.join(not_found(item) for item in tree)
    _, tag, _, props = tree
    if tag.startswith('$L') and 'href' in props:
        tag = 'a'
    if tag not in ('main', 'p', 'div', 'h1', 'a'):
        raise ValueError(tag)
    attrs = ''.join(' ' + k.replace('className', 'class') + '="' + html.escape(v) + '"'
                    for k, v in props.items() if k in ('href', 'className'))
    if tag == 'main':
        attrs += ' id="main-content"'
    return '<' + tag + attrs + '>' + not_found(props['children']) + '</' + tag + '>'


def pretty(block):
    # Keep inline runs intact, including the original whitespace in article tables.
    if 'not-prose' in block and 'type="number"' in block:
        return block.replace('<label ', '\n<label ').replace('<option ', '\n<option ') + '\n'
    return re.sub(r'(?=<(?:section|main|article|h[1-6]|p|nav|table|form|footer|label|header|option|ul|tr)\b|\{\{(?!switch))', '\n', block).strip() + '\n'


def component(section, locale_path, slug, cities):
    if section.startswith('<section class="relative bg-slate-900 py-24 md:py-32 overflow-hidden">'):
        return 'cta', 'cta'
    city = locale_path.split('/')[0]
    if city not in cities:
        return
    if section.startswith('<section class="bg-[var(--stone)]/30 py-24 md:py-32">'):
        return 'overview', 'methods-and-sectors/' + slug
    local = 'cities/' + city + '/'
    if section.startswith('<section class="bg-[var(--stone)] border-y border-[var(--line)]">'):
        return 'facts', local + 'facts'
    if section.startswith('<section class="bg-[var(--paper)] py-24 md:py-32">') and re.search(
            r'>(Included|Inclus)</span>', section[:500]):
        return 'included', local + 'included'
    if re.search(r'>(In this city|Dans cette ville)</span>', section[:500]):
        return 'methods', local + 'methods'
    if re.search(r'>(Nearby cities|Villes voisines)</span>', section[:500]):
        return 'nearby', local + 'nearby'


def page_data(original, route, images, store, draft):
    def image_path(match):
        url = html.unescape(match[0])
        if draft and url not in images:
            return parse_qs(urlsplit(url).query)['url'][0]
        return images[url]

    raw = flight(original)
    is_error = route in ('/404', '/fr/404')
    text = SCRIPT.sub(lambda m: m[0] if 'application/ld+json' in m[1] else '', original)
    text = re.sub(r'<link [^>]*as="script"[^>]*>|<meta name="next-size-adjust"[^>]*>|<!--.*?-->', '', text, flags=re.S)
    text = IMAGE.sub(image_path, text.replace('/_next/static/', '/static/'))
    lang = re.search(r'<html lang="([^"]+)">', text)[1]
    code = lang[:2]
    head = text.split('<head>', 1)[1].split('</head>', 1)[0].replace('<meta charSet="utf-8"/>', '')
    bodytag = re.search(r'<body[^>]*>', text)[0]
    navigation = re.search(r'<a href="#main-content".*?</header>', text, re.S)[0]
    footer = re.search(r'<footer class="bg-black.*?</footer>', text, re.S)[0]
    menu = json.JSONDecoder().raw_decode(raw.split('"navMenu":', 1)[1])[0]
    if not store(code + '-menu.json', menu):
        raise ValueError('Unexpected menu variation ' + route)
    data = dict(language=lang, menu=code + '-menu', components={}, values={})
    if is_error:
        tree = json.JSONDecoder().raw_decode(raw.split('"notFound":[', 1)[1])[0]
        main = not_found(tree)
        data['status'] = 404
        target = SWITCH.search(navigation)[1]
        slug = '404'
    else:
        # Resolve the real streamed content in S:0, including schema blocks before main.
        main = text.split('<div hidden id="S:0">', 1)[1].split('</main>', 1)[0] + '</main>'
        alternates = {k: urlsplit(v).path or '/' for k, v in re.findall(
            r'<link rel="alternate" hrefLang="(en|fr)-CA" href="([^"]+)"', head)}
        target = alternates['fr' if code == 'en' else 'en']
        slug = alternates[code].split('/')[-1]
    data['values']['switch'] = target
    navigation = SWITCH.sub(lambda m: 'href="{{switch}}">' + m[2] + '</a>', navigation)
    schemas = []

    def entity(m):
        schemas.append(json.loads(m[2]))
        return '{{entity%d}}' % (len(schemas) - 1)

    main = SCRIPT.sub(entity, main)
    description = 'Carte hors ligne' if code == 'fr' else 'Map offline'
    main = MAP.sub(lambda m: '<div role="img" class="offline-map" style="height:' + m[1] +
                   '" aria-label="' + m[2] + ' · ' + description + '"></div>', main)
    if '<iframe' in main or '/_next/' in main or '<template' in main:
        raise ValueError('Unresolved runtime dependency ' + route)

    def include(slot, name, block):
        name = code + '/' + name
        if not store(name + '.html', pretty(block)):
            # Some instances of a shared section carry genuine editorial variations.
            name += '-' + hashlib.sha256(block.encode()).hexdigest()[:10]
            store(name + '.html', pretty(block))
        if slot in data['components']:
            raise ValueError('Repeated component ' + route + ' ' + slot)
        data['components'][slot] = name
        return '{{' + slot + '}}'

    locale_path = route.removeprefix('/fr/') if code == 'fr' else route.lstrip('/')

    cities = {item['slug'] for group in menu['citiesByProvince'] for item in group['cities']}

    def section(m):
        key = component(m[0], locale_path, slug, cities)
        return include(*key, m[0]) if key else m[0]

    main = re.sub(r'<form\b.*?</form>', lambda m: include('quote', 'quote', m[0]), main, flags=re.S)
    main = re.sub(r'<div class="bg-\[var\(--stone\)\] border border-\[var\(--line\)\] rounded-sm p-8 md:p-12 my-12 not-prose">.*?</div>(?=<article)',
                  lambda m: include('calculator', 'calculator', m[0]), main, flags=re.S)
    main = SECTION.sub(section, main)
    body = include('navigation', 'navigation', navigation) + main + include('footer', 'footer', footer)
    return bodytag, {'body.html': pretty(body), 'schema.json': schemas, 'page.json': data,
                     'head.html': head.replace('><', '>\n<') + '\n'}


def extract(output, draft):
    if output.exists():
        raise SystemExit('Choose an unused project folder to protect your edits.')
    entries = {r['url'][len(ORIGIN):]: r for r in records('responses') if r['url'].startswith(ORIGIN + '/')}
    files, images = assets(entries, draft)
    redirects = {route: [row['status'], row['location'][len(ORIGIN):]]
                 for route, row in sorted(entries.items()) if row['kind'] == 'redirect'
                 and row['location'].startswith(ORIGIN + '/')}
    put(output / 'public/redirects.json', redirects)
    for path, source in files.items():
        destination = output / 'public' / path[1:]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    for name in ('interface.js', 'interface.css'):
        shutil.copyfile(HERE / name, output / 'public' / name)
    shutil.copyfile(HERE / 'project.py', output / 'project.py')
    shutil.copyfile(HERE / 'PROJECT.md.in', output / 'README.md')
    components = {}

    def store(name, content):
        if name not in components:
            components[name] = content
            put(output / 'templates' / name, content)
        return components[name] == content

    count = Counter()
    switches = {}
    for route, row in sorted(entries.items()):
        error = route in ('/404', '/fr/404')
        if row['kind'] != 'page' and not error:
            continue
        if not re.fullmatch(r'/[a-zA-Z0-9/-]*', route) or '//' in route:
            raise ValueError('Unexpected path ' + route)
        source = (ROOT / row['path']).read_text(encoding='utf8')
        tag, parts = page_data(source, route, images, store, draft)
        if not store('layout.html', LAYOUT.replace('{{body_tag}}', tag)):
            raise ValueError('Unexpected body attributes ' + route)
        folder = ('_error/' + ('fr' if route == '/fr/404' else 'en')) if error else route[1:]
        for name, value in parts.items():
            put(output / 'pages' / folder / name, value)
        if not error:
            count[parts['page.json']['language']] += 1
            switches[route] = parts['page.json']['values']['switch']
    if not draft:
        missing = set(switches.values()) - switches.keys()
        if missing:
            raise ValueError('Unresolved translated pages ' + str(missing))
    print('Editable project', dict(count), len(components), 'templates and menus,', len(files), 'assets,',
          len(redirects), 'same-origin redirects')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--draft', action='store_true', help='Allow an incomplete capture during acquisition only')
    args = parser.parse_args()
    extract(args.directory, args.draft)
