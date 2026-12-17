#!/usr/bin/env python3
"""Drive only the exported files. Chrome and the Playwright Python package required."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
import json
from playwright.sync_api import sync_playwright

ORIGIN = 'https://reconstruction.invalid'


def require(value, *details):
    if not value:
        raise AssertionError(details)


def exercise(root):
    root = root.resolve()
    stats = Counter()
    issues = []

    def local(route):
        req = route.request
        url = urlsplit(req.url)
        path = root / url.path.lstrip('/')
        if path.is_dir():
            path = path / 'index.html'
        if (req.method == 'GET' and req.url.startswith(ORIGIN + '/') and path.is_file()
                and path.resolve().is_relative_to(root)):
            stats['local_gets'] += 1
            return route.fulfill(path=path)
        issues.append([req.method, url.hostname, url.path])
        route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=[
            '--disable-background-networking', '--host-resolver-rules=MAP * ~NOTFOUND',
            '--proxy-server=http://127.0.0.1:1'])
        context = browser.new_context(viewport=dict(width=390, height=844), locale='en-CA',
                                      is_mobile=True, has_touch=True, service_workers='block')
        context.route('**/*', local)
        page = context.new_page()
        page.set_default_timeout(5000)
        page.on('pageerror', lambda error: issues.append(str(error)))
        page.on('console', lambda msg: issues.append(msg.text) if msg.type == 'error' else None)
        for path, local_city, peer in (('/contact', '/toronto', '/fr/toronto'),
                                        ('/fr/nous-joindre', '/fr/toronto', '/toronto')):
            page.goto(ORIGIN + local_city)
            lang = page.locator('html').get_attribute('lang')
            phone = page.locator('header a[href^="tel"]').first.get_attribute('href')
            toggle = page.locator('header button:not([aria-controls])')
            overlay = page.locator('header.fixed > div:last-child')

            def menu(show):
                toggle.tap()
                page.wait_for_function('''show => {
                  const el=document.querySelector('header.fixed > div:last-child');
                  return getComputedStyle(el).opacity===(show?'1':'0') &&
                         (document.body.style.overflow==='hidden')===show;
                }''', arg=show)
                require(toggle.get_attribute('aria-expanded') == str(show).lower(), 'toggle', lang)
                stats['mobile_toggles'] += 1

            menu(True)
            require(overlay.locator('nav a').count() == 7, 'mobile nav', lang)
            menu(False)
            menu(True)
            overlay.locator('a[href="' + peer + '"]').tap()
            page.wait_for_url(ORIGIN + peer)
            require(page.locator('html').get_attribute('lang') != lang, 'translation', peer)
            stats['translated_page_visits'] += 1
            page.goto(ORIGIN + local_city)
            page.evaluate('window.scrollTo({top:700,behavior:"instant"})')
            dock = page.locator('body > .fixed.bottom-0')
            dock.wait_for()
            require(dock.locator('a').first.get_attribute('href') == phone, 'call dock', lang)
            require('bg-white/95' in page.locator('header.fixed').get_attribute('class'), 'header', lang)
            dock.locator('a:last-child').tap()
            page.wait_for_url(ORIGIN + path)
            stats['mobile_quote_visits'] += 1

            # Only local events are synthesized. Never click Submit or invoke a native form post.
            def validate(fields):
                outcome = page.evaluate('''() => {
                  const e = new Event('submit', {bubbles:true, cancelable:true});
                  const form = document.querySelector('form');
                  return {
                    blocked: !form.dispatchEvent(e),
                    errors: [...form.querySelectorAll('[aria-invalid=true]')].map(el =>
                       [el.id, document.getElementById(el.getAttribute('aria-describedby')).textContent]),
                    focused: document.activeElement.id,
                    summary: form.querySelector('[role=alert]').textContent,
                    result: form.querySelector('[role=status]')?.textContent
                  };
                }''')
                require(outcome['blocked'], 'event not cancelled', lang)
                require([e[0] for e in outcome['errors']] == fields, 'validation', lang, fields, outcome)
                if fields:
                    require(outcome['focused'] == fields[0] and outcome['summary'] and not outcome.get('result'),
                            'error summary or focus', lang, outcome)
                    stats['invalid_states'] += 1
                else:
                    require(not outcome['summary'] and outcome['result'].startswith(
                        'Aperçu hors ligne' if lang.startswith('fr') else 'Offline preview'), 'local result', lang)
                    stats['valid_states'] += 1

            validate(['jobType', 'name', 'email', 'city', 'message'])
            page.select_option('#jobType', 'emergency-removal')
            require(page.locator('form a[href^="tel"]').get_attribute('href') == phone, 'emergency tel', lang)
            page.select_option('#jobType', 'municipal-rfp')
            require(page.locator('form a[href^="tel"]').count() == 0, 'stale emergency tel', lang)
            page.select_option('#propertyType', 'municipal')
            page.select_option('#timeline', 'flexible')
            page.fill('#name', '  ')
            page.fill('#city', '   ')
            page.fill('#email', 'example@invalid')
            page.locator('#email').blur()
            require(page.locator('#email-error').count() == 1, 'email blur', lang)
            page.fill('#phone', '+123')
            page.fill('#message', '   123456789  ')
            validate(['name', 'email', 'phone', 'city', 'message'])
            page.fill('#name', 'Example Test')
            page.fill('#city', 'Test city')
            page.fill('#email', 'example@example.invalid')
            page.fill('#message', '0123456789')
            for number in ('+1234567', '+1234567890123456', '416555019', '24165550100'):
                page.fill('#phone', number)
                validate(['phone'])
            for number in ('+12345678', '+123456789012345', '(416) 555-0100', '14165550100', ''):
                page.fill('#phone', number)
                validate([])
            require(page.evaluate('!localStorage.length && !sessionStorage.length && !document.cookie'), 'storage')
            stats['empty_storage'] += 1

        version = browser.version
        context.close()
        browser.close()
    require(not issues, 'outbound/missing requests or script failures', issues[:10])
    return dict(chrome=version, checks=dict(stats), issues=issues)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    print(json.dumps(exercise(parser.parse_args().export), indent=2))
