"""Compare Chrome replay DOM with exported pages, ignoring formatting and checking intentional language destinations."""

from pathlib import Path
from urllib.parse import urlsplit
from lxml import html
import json, csv, re, hashlib, argparse, collections
from concurrent.futures import ThreadPoolExecutor


def normalize(s):
    return re.sub(r"\s+|\u200b|\u00ad", "", s or "")


def parse(text):
    d = html.fromstring(text)
    seo = [
        tuple(sorted(e.attrib.items()))
        for e in d.xpath('//meta[@name or @property]|//link[@rel="alternate" or @rel="canonical"]')
        if e.get("name") != "next-size-adjust"
    ]
    schemas = [json.loads(s) for s in d.xpath('//script[@type="application/ld+json"]/text()')]
    switch = {
        e: (e.get("href") or "").strip()
        for e in d.xpath("//header//a")
        if e.text_content().strip() in ("EN", "FR", "English", "Français")
    }
    for e in d.xpath("//script|//style|//noscript|//template|//*[@hidden]"):
        if e.getparent() is not None:
            e.drop_tree()
    body = normalize(d.find("body").text_content())
    headings = [(e.tag, normalize(e.text_content())) for e in d.xpath("//h1|//h2|//h3|//h4|//h5|//h6")]
    links = [
        (normalize(e.text_content()), (e.get("href") or "").strip()) for e in d.xpath("//a") if e not in switch
    ]
    return dict(
        body=body,
        headings=headings,
        links=links,
        lang=d.get("lang"),
        title=d.findtext("head/title"),
        metadata=sorted(seo),
        schemas=schemas,
    ), list(switch.values())


def compare(args, d):
    route = urlsplit(d["url"]).path
    body = (args.replay / d["file"]).read_bytes().decode("utf8")
    assert hashlib.sha256(body.encode()).hexdigest() == d["html_sha256"]
    a, s1 = parse(body)
    target = args.export / route.lstrip("/") / "index.html"
    b, s2 = parse(target.read_text(encoding="utf8"))
    diff = [k for k in a if a[k] != b[k]]
    if diff and args.debug:
        key = diff[0]
        x = str(a[key])
        y = str(b[key])
        i = next((i for i, (u, v) in enumerate(zip(x, y)) if u != v), min(len(x), len(y)))
        print(route, diff, i, repr(x[max(i - 18, 0) : i + 35]), repr(y[max(i - 18, 0) : i + 35]))
    return dict(
        url=d["url"],
        changed=" ".join(diff),
        text_sha256=hashlib.sha256(a["body"].encode()).hexdigest(),
        exported_text_sha256=hashlib.sha256(b["body"].encode()).hexdigest(),
        headings=len(a["headings"]),
        schemas=len(a["schemas"]),
        links=len(a["links"]),
        original_switch=" ".join(s1),
        local_switch=" ".join(s2),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("replay", type=Path)
    ap.add_argument("export", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()
    items = list(csv.DictReader((args.replay / "manifest.csv").open(encoding="utf8")))
    # Query-driven field values and additional form hints are checked separately in controls.py.
    items = [d for d in items if "?" not in d["url"]]
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(lambda r: compare(args, r), items))
    with args.output.open("w", encoding="utf8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    print(
        len(rows),
        "DOM comparisons",
        collections.Counter(r["changed"] for r in rows),
        "switches updated",
        sum(r["original_switch"] != r["local_switch"] for r in rows),
    )
    if any(r["changed"] for r in rows):
        raise SystemExit(1)
