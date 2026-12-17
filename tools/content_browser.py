"""Search the standalone inventory in Chrome with remote loads blocked."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def test(out):
    file = out.resolve() / "docs/lookup.html"
    audit = json.loads((out / "docs/content-audit.json").read_text())
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        for w, h in [(1440, 900), (390, 844), (320, 680)]:
            errors = []
            page = browser.new_page(viewport={"width": w, "height": h}, service_workers="block")
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def route(r):
                if r.request.url == file.as_uri():
                    return r.continue_()
                errors.append(r.request.url)
                r.abort()

            page.route("**/*", route)
            page.goto(file.as_uri())

            def overflow():
                assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")

            def search(txt):
                page.fill("#search", txt)
                page.wait_for_timeout(220)

            def n():
                return page.evaluate("found.length")

            assert n() == audit["pages"]["paths"]
            overflow()
            page.click("#next")
            assert page.evaluate("offset") > 0
            page.click("#prev")
            page.select_option("#language", "fr")
            page.select_option("#kind", "city")
            search("enlevement quebec")
            assert n() > 0 and page.evaluate('found.some(r=>r[0]==="/fr/quebec-city")')
            page.locator("summary").first.click()
            assert len(page.locator("pre").first.inner_text()) > 300
            overflow()
            page.click("#clear")
            page.select_option("#state", "In sitemap")
            assert n() == audit["sitemap"]["paths"]
            page.click("#clear")
            page.select_option("#state", "Noindex")
            assert n() == audit["pages"]["noindex"]
            page.click("#clear")
            page.select_option("#state", "Alternate URL")
            assert n() == audit["tables"]["aliases"]
            page.click("#clear")
            if audit["query_count"]:
                page.click("#queryMode")
                assert n() == audit["query_count"]
                search("method=laser")
                assert n() >= 2
                assert "jobType=" in page.locator("article a").first.get_attribute("href")
                overflow()
                page.click("#clear")
            page.click("#assetMode")
            assert n() == audit["catalogue_responses"]
            search("favicon.svg")
            assert n() > 0
            overflow()
            page.click("#clear")
            page.select_option("#kind", "image/webp")
            assert n() > 0
            page.click("#clear")
            page.select_option("#state", "404")
            assert n() > 0
            search("ZZZ_NONEXISTENT_XXX")
            assert n() == 0
            assert not errors, errors
            results.append(dict(viewport=[w, h], network_attempts=0, errors=0, overflow=False))
            page.close()
        browser.close()
    return dict(
        result="passed",
        viewports=results,
        checks=[
            "navigation",
            "English/French inventory",
            "French accents",
            "body text",
            "sitemap",
            "noindex",
            "alias filtering",
            "calculator queries",
            "favicon",
            "WebP",
            "status",
            "empty set",
            "reset",
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, default=ROOT, nargs="?")
    print(json.dumps(test(p.parse_args().out), indent=2))
