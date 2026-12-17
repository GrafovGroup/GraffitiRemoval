"""Bounded route candidates inferred from the published sitemap, bilingual alternates and city navigation."""

from pathlib import Path
import re, itertools


def routes(source):
    paths = [
        v.removeprefix("https://graffitiremoval.ca") or "/"
        for v in re.findall("<loc>([^<]+)</loc>", Path(source).read_text())
    ]
    cities = paths[paths.index("/toronto") : paths.index("/graffiti-removal-cost") : 2]
    services = paths[paths.index("/pressure-washing") : paths.index("/alberta")]
    assert len(cities) == 50 and len(services) == 40
    for group in (services[::2], services[1::2]):
        for city, label in itertools.product(cities, group):
            slug = label.removeprefix("/fr")
            for pref in ("", "/fr"):
                yield pref + city + slug, "city × method/industry × locale × slug"
    for path in paths[: paths.index("/toronto/laser-removal")]:
        if path not in ("/", "/fr"):
            yield (path[3:] if path.startswith("/fr/") else "/fr" + path), "opposite locale"
        if "/blog/" in path or "/blogue/" in path:
            for base in ("/blog/", "/fr/blogue/", "/fr/blog/", "/blogue/"):
                yield base + path.split("/")[-1], "blog aliases"


if __name__ == "__main__":
    import sys

    print(*dict(routes(sys.argv[1])), sep="\n")
