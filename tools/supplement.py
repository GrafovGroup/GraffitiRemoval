"""Enumerate additional public discovery, route, calculator and optimizer requests."""

from pathlib import Path
from urllib.parse import quote, urlsplit
from collections import defaultdict
from capture import records
from lxml import html
import re

seeds = defaultdict(set)
for path in """fr/robots.txt fr/sitemap.xml fr/llms.txt sitemap-index.xml sitemap.txt image-sitemap.xml en en-ca fr-ca sitemap.xml.gz sitemap-0.xml sitemap-pages.xml sitemap-cities.xml blog/feed.xml feed humans.txt index.htm services fr/services locations fr/emplacements quote fr/soumission service-areas fr/zones-de-service guides fr/guides fr/produits/lavage-a-pression products/pressure-washing industries/commercial-graffiti-removal fr/secteurs/enlevement-graffiti-commercial cities/toronto fr/villes/toronto locations/toronto fr/emplacements/toronto toronto/graffiti-removal-cost fr/toronto/cout-enlevement-graffiti northwestern-territories northwest-territories nunavut fr/northwest-territories fr/nunavut embed/calculator free-cost-calculator fr/calculateur-de-couts cost-estimator contact-us about-us liens news testimonials contact/ fr/nous-joindre/ toronto/ fr/toronto/ toronto/pressure-washing/ fr/toronto/lavage-a-pression/ products/ pressure-washing/ blog/ fr/blogue/ alberta/ graffiti-removal-cost/""".split():
    seeds["discovery"].add("/" + path)
for path in [
    "/toronto",
    "/fr",
    "/contact",
    "/toronto/pressure-washing",
    "/fr/toronto/lavage-a-pression",
    "/sitemap.xml",
    "/robots.txt",
    "/llms.txt",
]:
    for host in [
        "http://graffitiremoval.ca",
        "http://www.graffitiremoval.ca",
        "https://www.graffitiremoval.ca",
    ]:
        seeds["host-cases"].add(host + path)
for path in ["/contact", "/fr/nous-joindre"]:
    tree = html.fromstring(Path("site" + path + "/index.html").read_text())
    for val in tree.xpath('//select[@id="jobType"]/option/@value'):
        if val:
            seeds["quote"].add(path + "?jobType=" + val)
    seeds["quote"].add(
        path
        + "?jobType=emergency-removal&surface=stone&method=laser&sqft=125&province=BC&estimate=%241%2C800-%244%2C500&emergency=1"
    )
    seeds["quote"].add(
        path
        + "?jobType=emergency-removal&surface=stone&method=paint-over&sqft=125&province=BC&estimate=%24225-%24900&emergency=1"
    )
    seeds["quote"].add(
        path
        + "?jobType=one-time-removal&surface=brick&method=chemical&sqft=20&province=ON&estimate=%24150-%24176"
    )
seeds["quote"].add(
    "/fr/nous-joindre?jobType=emergency-removal&surface=stone&method=laser&sqft=125&province=BC&estimate=%241%C2%A0800-%244%C2%A0500&emergency=1"
)
bundle = "\n".join(p.read_text() for p in Path("site/_next/static/chunks").glob("*.js"))
for p in Path("archive/observations/404").glob("*.html"):
    bundle += "\n" + p.read_text(errors="ignore")
for v in re.findall(r"(?:/_next/)?static/(?:chunks|media)/[a-zA-Z0-9_.~-]+\.(?:js|css|woff2)", bundle):
    seeds["bundles"].add("/_next/" + v.replace("/_next/", ""))
cfg = re.search(r"deviceSizes:\[([0-9,]+)\],imageSizes:\[([0-9,]+)\],qualities:\[([0-9]+)\]", bundle)
for d in records().values():
    if (
        d["kind"] == "asset"
        and d["mime"] in ("image/jpeg", "image/webp", "image/png")
        and d["path"].startswith("site/images/")
    ):
        for w in (cfg[1] + "," + cfg[2]).split(","):
            seeds["widths"].add(
                "/_next/image?url=" + quote(urlsplit(d["url"]).path, safe="") + "&w=" + w + "&q=" + cfg[3]
            )
for key, group in seeds.items():
    p = Path("archive/seeds") / (key + ".txt")
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text("".join(x + "\n" for x in sorted(group)))
    print(p, len(group))
