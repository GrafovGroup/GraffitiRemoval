#!/usr/bin/env python3
"""Change an isolated copy and confirm the exact scope of page, template and data edits."""
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def change(path, original, replacement):
    text = path.read_text(encoding='utf8')
    if original not in text:
        raise ValueError('Missing expected source text in ' + str(path))
    path.write_bytes(text.replace(original, replacement, 1).encode('utf8'))


def test(project):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / 'standalone'
        work.mkdir()
        for sub in ('public', 'pages', 'templates'):
            shutil.copytree(project / sub, work / sub)
        shutil.copyfile(project / 'project.py', work / 'project.py')
        single = work / 'pages/toronto/pressure-washing'
        templates = work / 'templates'
        change(single / 'head.html', '<title>', '<title>TEST-TITLE ')
        change(single / 'body.html', '</h1>', ' TEST-HEADING</h1>')
        change(single / 'schema.json', '"name": "', '"name": "TEST-SCHEMA ')
        change(single / 'page.json', '/fr/toronto/lavage-a-pression', '/fr?test=TEST-LOCALE')
        change(templates / 'en/navigation.html', '>Methods<', '>TEST-NAV<')
        change(templates / 'fr-menu.json', '"name": "', '"name": "TEST-MENU ')
        change(templates / 'en/cities/toronto/facts.html', 'Labour rate', 'TEST-CITY')
        change(templates / 'en/methods-and-sectors/pressure-washing.html', '</p>', ' TEST-METHOD</p>')
        change(templates / 'en/quote.html', 'Send Request', 'TEST-QUOTE')
        change(templates / 'fr/calculator.html', '</h3>', ' TEST-ESTIMATE</h3>')
        change(templates / 'layout.html', '<head>', '<head>\n<meta name="TEST-SHELL" content="1">')
        change(work / 'public/interface.css', 'offline-map', 'TEST-STYLE')
        subprocess.run([sys.executable, '-I', str(work / 'project.py'), 'build', 'output'],
                       cwd=work, check=True, stdout=subprocess.PIPE)
        result = work / 'output'
        if 'TEST-STYLE' not in (result / 'interface.css').read_text(encoding='utf8'):
            raise ValueError('Local CSS change missing')
        counts = Counter()
        files = sorted((work / 'pages').rglob('page.json'))
        for source in files:
            page = source.parent.relative_to(work / 'pages')
            fields = json.loads(source.read_text(encoding='utf8'))
            dest = result / page / 'index.html'
            if fields.get('status') == 404:
                dest = result / ('fr/404.html' if page.name == 'fr' else '404.html')
            output = dest.read_text(encoding='utf8')
            partials = fields['components']
            match = (source.parent == single)
            expectations = {
                'TITLE': match, 'HEADING': match, 'SCHEMA': match, 'LOCALE': 2 if match else 0,
                'NAV': partials['navigation'] == 'en/navigation',
                'MENU': fields['menu'] == 'fr-menu',
                'CITY': partials.get('facts') == 'en/cities/toronto/facts',
                'METHOD': partials.get('overview') == 'en/methods-and-sectors/pressure-washing',
                'QUOTE': partials.get('quote') == 'en/quote',
                'ESTIMATE': partials.get('calculator') == 'fr/calculator',
                'SHELL': True
            }
            for key, expected in expectations.items():
                actual = output.count('TEST-' + key)
                if actual != expected:
                    raise ValueError((page, key, expected, actual))
                if actual:
                    counts[key] += 1
        if len(counts) != len(expectations) or counts['CITY'] < 2 or counts['METHOD'] < 2:
            raise ValueError('Insufficient shared template coverage')
        print(json.dumps({'html_documents_examined': len(files), 'documents_changed_by_edit': dict(counts),
                          'css_change_confirmed': True}, indent=2))


if __name__ == '__main__':
    test(Path(sys.argv[1]))
