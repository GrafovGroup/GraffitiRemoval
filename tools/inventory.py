"""Generate first-party URL/asset inventory, verify image decoding, and reconcile discovery."""

from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit, parse_qs, urljoin
from concurrent.futures import ThreadPoolExecutor
import csv, json, gzip, hashlib
from PIL import Image
from fontTools.ttLib import TTFont
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://graffitiremoval.ca"


def entries(name):
    return list(map(json.loads, (ROOT / "archive" / name).open(encoding="utf8")))


def write(name, rows):
    with (ROOT / "docs" / name).open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def base(d):
    return {k: d.get(k, "") for k in ("url", "mime", "size", "path", "sha256")}


def image(d):
    u = urlsplit(d["url"])
    q = parse_qs(u.query)
    src = q["url"][0] if q else u.path
    mode = d.get("mode", "default" if q else "source")
    blob = ROOT / d["path"]
    assert blob.stat().st_size == d["size"] and sha(blob.read_bytes()) == d["sha256"]
    if d["mime"] == "image/svg+xml":
        el = etree.fromstring(blob.read_bytes(), etree.XMLParser(resolve_entities=False, no_network=True))
        assert el.tag.endswith("svg")
        w, h = [el.get(k) for k in ("width", "height")]
        fmt = "SVG"
        view = el.get("viewBox", "")
    else:
        with Image.open(blob) as im:
            im.load()
            w, h = im.size
            fmt = im.format
            view = ""
            assert w > 0 and h > 0 and d["mime"] == "image/" + fmt.lower(), (blob, d["mime"], fmt)
    return dict(
        source=src,
        representation=mode,
        requested_width=q.get("w", [""])[0],
        quality=q.get("q", [""])[0],
        width=w,
        height=h,
        viewBox=view,
        decoded=fmt,
        **base(d),
    )


def media(rows, reps):
    images = [d for d in rows if d["kind"] in ("asset", "variant") and d["mime"].startswith("image/")] + [
        d for d in reps if d["mode"] != "flight"
    ]
    with ThreadPoolExecutor(3) as pool:
        inventory = list(pool.map(image, images))
    inventory.sort(key=lambda r: (r["source"], int(r["requested_width"] or 0), r["representation"]))
    write("images.csv", inventory)
    fonts = []
    for d in rows:
        if d["kind"] == "asset" and d["mime"] == "font/woff2":
            with TTFont(ROOT / d["path"]) as f:
                assert f.flavor == "woff2" and f.getBestCmap()
                fonts.append(
                    dict(
                        family=f["name"].getDebugName(1),
                        style=f["name"].getDebugName(2),
                        full_name=f["name"].getDebugName(4),
                        codepoints=len(f.getBestCmap()),
                        glyphs=len(f.getGlyphOrder()),
                        variable_axes=" / ".join(
                            "%s %g-%g" % (a.axisTag, a.minValue, a.maxValue) for a in f["fvar"].axes
                        )
                        if "fvar" in f
                        else "",
                        **base(d),
                    )
                )
    write("fonts.csv", fonts)
    variants = [d for d in inventory if d["representation"] != "source"]
    counts = Counter(r["source"] for r in variants)
    assert all(x == 45 for x in counts.values()), counts
    return dict(
        images=len(images),
        format_counts=dict(Counter(i["decoded"] for i in inventory)),
        unique_image_bodies=len({i["sha256"] for i in inventory}),
        originals=sum(i["representation"] == "source" for i in inventory),
        resized_sources=len(counts),
        original_digests=len({i["sha256"] for i in inventory if i["representation"] == "source"}),
        widths=sorted({int(i["requested_width"]) for i in variants}),
        fonts=len(fonts),
        families=sorted({i["family"] for i in fonts}),
    )


def inventory():
    raw = entries("responses.jsonl")
    www = entries("www.jsonl")
    probes = entries("probes.jsonl")
    reps = entries("representations.jsonl") + entries("webp.jsonl")
    byurl = {d["url"]: d for d in raw}
    urls = {}
    for d in raw + www + probes:
        u = d["url"]
        r = urlsplit(u)
        if u in urls:
            assert d["sha256"] == urls[u]["sha256"] and d["status"] == urls[u]["status"]
            continue
        loc = d.get("location", "")
        if loc:
            loc = urljoin(u, loc)
        kind = d.get("kind", "www")
        sources = " | ".join(d.get("sources", [])) or (
            "www comparison" if kind == "www" else "slash comparison"
        )
        urls[u] = dict(
            url=u,
            host=r.netloc,
            role=kind,
            status=d["status"],
            location=loc,
            final_url=d.get("final_url", loc or u),
            language=d.get("language", ""),
            source=sources,
            retrieved=d["retrieved"],
            **{k: d[k] for k in ("mime", "size", "path", "sha256")},
        )
    for u, entry in urls.items():
        seen = set()
        t = u
        while t in urls and urls[t]["location"]:
            assert t not in seen, t
            seen.add(t)
            t = urls[t]["location"]
        entry["final_url"] = t
        entry["final_status"] = urls.get(t, {}).get("status", "")
    write("url-map.csv", [urls[u] for u in sorted(urls)])
    write("redirects.csv", [urls[u] for u in sorted(urls) if urls[u]["location"]])
    write(
        "missing.csv",
        [urls[u] for u in sorted(urls) if urls[u]["role"] in ("error", "soft404") or urls[u]["status"] >= 400],
    )
    write(
        "asset-map.csv",
        [
            dict(category=d.get("mode", d.get("kind")), **base(d))
            for d in raw + reps
            if d.get("kind") in ("asset", "variant") or d.get("mode")
        ],
    )
    media_counts = media(raw, reps)
    sources = Counter()
    found = set()
    linkerrors = set()
    self_errors = set()
    sitemap = set()
    for key in ("apex", "www"):
        with gzip.open(ROOT / ("archive/sources-" + key + ".csv.gz"), "rt", encoding="utf8") as f:
            for row in csv.DictReader(f):
                u = row["url"]
                found.add(u)
                if row["source"] == ORIGIN + "/sitemap.xml" and row["discovery"] == "discovery":
                    sitemap.add(u)
                if row["discovery"] in (
                    "a-href",
                    "img-src",
                    "srcset",
                    "imagesrcset",
                    "script-src",
                    "css",
                    "link-href",
                    "preload-header",
                ) and (urls[u]["final_status"] != 200 or urls[urls[u]["final_url"]]["role"] == "soft404"):
                    if u == row["source"] and byurl[u]["kind"] == "soft404":
                        self_errors.add(u)
                    elif u != ORIGIN + "/_next/static/chunks/%23n":
                        linkerrors.add(u)  # %23n is an escaped filter fragment inside a data URL.

                sources[row["discovery"]] += 1
    assert set(byurl) == found, (set(byurl) - found, found - set(byurl))
    assert all(byurl[u]["kind"] == "page" for u in sitemap)
    external = Counter()
    for row in csv.DictReader((ROOT / "archive/outbound.csv").open()):
        external[(row["url"], row["discovery"])] += 1
    write("external.csv", [dict(url=u, via=t, pages=count) for (u, t), count in sorted(external.items())])
    totals = dict(
        main=len(raw),
        types=dict(Counter(d["kind"] for d in raw)),
        status=dict(Counter(d["status"] for d in raw)),
        page_languages=dict(Counter(d["language"] for d in raw if d["kind"] == "page")),
        asset_types=dict(Counter(d["mime"] for d in raw if d["kind"] == "asset")),
        sitemap=len(sitemap),
        slash_additional=len(probes),
        www_comparisons=len(www),
        www_identical=sum(d["match"] for d in www),
        all_distinct_urls=len(urls),
        url_types=dict(Counter(d["role"] for d in urls.values())),
        representations=dict(Counter(d["mode"] for d in reps)),
        first_party_observations=len(urls) + len(reps),
        redirects=sum(bool(d["location"]) for d in urls.values()),
        redirect_failures=[u for u, d in urls.items() if d["location"] and d["final_status"] != 200],
        source_edges=dict(sources),
        failed_linked_urls=sorted(linkerrors),
        soft_error_self_links=sorted(self_errors),
        false_positive_css_filter=ORIGIN + "/_next/static/chunks/%23n",
        **media_counts,
    )
    (ROOT / "docs/inventory.json").write_text(json.dumps(totals, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(totals, ensure_ascii=False))


if __name__ == "__main__":
    inventory()
