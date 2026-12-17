"""Use every sitemap path, all recorded quote choices and a cross-section of local and article aliases."""

from pathlib import Path
import re

p = Path("site/sitemap.xml")
urls = {u or "/" for u in re.findall("<loc>https://graffitiremoval.ca(.*?)</loc>", p.read_text())}
urls.update(Path("archive/seeds/quote.txt").read_text().splitlines())
urls.update("/fr/blogue/" + u.split("/")[-1] for u in sorted(urls) if u.startswith("/blog/"))
for stem in ("/toronto", "/montreal", "/st-johns", "/whitehorse"):
    for slug in (
        "pressure-washing",
        "lavage-a-pression",
        "heritage-building-removal",
        "enlevement-batiments-patrimoniaux",
        "commercial-graffiti-removal",
        "enlevement-graffiti-commercial",
    ):
        for lang in ("", "/fr"):
            urls.add(lang + stem + "/" + slug)
Path("docs/screen-sample.txt").write_text("".join(k + "\n" for k in sorted(urls)))
print(len(urls))
