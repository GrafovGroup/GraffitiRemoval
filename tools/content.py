#!/usr/bin/env python3
"""Rebuild the content catalogue from local files. Does not fetch pages or execute captured scripts."""

import argparse
import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

from lxml import html
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://graffitiremoval.ca"
BOOK = "archive/content/"
BLOCK = set(
    "address article aside blockquote br button caption dd details div dl dt fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr label li main nav ol option p pre section summary table tbody td text th thead tr ul".split()
)
MARK = {"h" + str(i): "#" * i + " " for i in range(1, 7)}
MARK.update(li="- ", summary="Q. ")
HEADING = "//h1|//h2|//h3|//h4|//h5|//h6|//*[@role='heading']"


def first(seq, default=""):
    return seq[0] if seq else default


def compact(s):
    return " ".join(s.split())


def text(node):
    return compact(node.text_content())


def lines(node, markdown=False):
    """Keep punctuation in prose. Separate labels and blocks. Preserve hidden and fallback text."""
    seq = []

    def visit(n):
        if not isinstance(n.tag, str):
            return
        if n.tag in BLOCK:
            seq.extend(["\n", MARK.get(n.tag, "")])
        elif (
            n.tag in ("a", "span")
            and n.getprevious() is not None
            and n.getprevious().tag in ("a", "span")
            and not (n.text or "").startswith(".")
        ):
            seq.append(" ")
        if markdown and n.tag == "table":
            for i, row in enumerate(n.xpath(".//tr")):
                cells = [table_cell(x).replace("|", "\\|") for x in row.xpath("./th|./td")]
                seq.append("| " + " | ".join(cells) + " |\n")
                if not i:
                    seq.append("|" + "---|" * len(cells) + "\n")
            return
        link = markdown and n.tag == "a" and n.get("href")
        if link:
            dest = "http://127.0.0.1:8797" + link if link.startswith("/") else link
            label = compact(lines(n)).replace("←", "← ").replace("## ", "")
            seq.append("[" + label + "](" + dest + ")")
            return
        if n.text:
            seq.append(n.text)
        for ch in n:
            visit(ch)
            if ch.tail:
                seq.append(ch.tail)
        if n.tag in BLOCK:
            seq.append("\n")

    visit(node)
    clean = [t for t in map(compact, "".join(seq).splitlines()) if t]
    if not markdown:
        return "\n".join(clean)
    return "\n\n".join(clean).replace("|\n\n|", "|\n|").replace("BYGraffitiRemoval.ca", "BY GraffitiRemoval.ca")


def short(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def pathof(url):
    return re.sub(r"^https?://(?:www\.)?graffitiremoval\.ca(?=/|$)", "", url) or ("/" if url else "")


def language(p):
    return "fr" if p == "/fr" or p.startswith("/fr/") else "en"


def key(o, collection):
    uid = sha(short(o))[:16]
    assert collection.setdefault(uid, o) == o
    return uid


def schema_type(obj):
    t = obj["@type"]
    return "+".join(t) if isinstance(t, list) else t


def sitemap():
    return {
        pathof(u.findtext("{*}loc")): {a.tag.split("}")[-1]: a.text for a in u}
        for u in ET.parse(ROOT / "site/sitemap.xml").getroot()
    }


def classify(sm):
    """The first section of the sitemap is paired in English/French, before the individual local listings."""
    paths = list(sm)
    markers = {
        "/": "home",
        "/about": "about",
        "/privacy": "legal",
        "/products": "directory",
        "/contact": "contact",
        "/faq": "faq",
        "/blog": "directory",
        "/pressure-washing": "method",
        "/commercial-graffiti-removal": "sector",
        "/alberta": "province",
        "/toronto": "city",
        "/graffiti-removal-cost": "keyword",
        "/blog/graffiti-removal-methods-compared": "article",
    }
    kinds = {}
    paired = {}
    for a, b in zip(paths[::2], paths[1::2]):
        if a.count("/") > 1 and not a.startswith("/blog/"):
            break
        assert language(a) == "en" and language(b) == "fr"
        if a in markers:
            k = markers[a]
        paired[a] = b
        paired[b] = a
        kinds[a] = kinds[b] = k
    for path, typ in list(kinds.items()):
        if typ in ("method", "sector", "keyword") and language(path) == "en":
            kinds["/fr" + path] = typ
            kinds[paired[path].removeprefix("/fr")] = typ
        if typ == "article" and language(path) == "en":
            for prefix in ("/blog/", "/fr/blogue/", "/fr/blog/", "/blogue/"):
                for x in (path, paired[path]):
                    kinds[prefix + x.split("/")[-1]] = typ

    def kind(p):
        if p in kinds:
            return kinds[p]
        prefix, item = p.rsplit("/", 1)
        if kinds.get(prefix) == "city":
            return "local-" + kinds.get(("/fr/" if language(p) == "fr" else "/") + item, "other")
        return "other"

    return kind, paired


def flight(raw, shared):
    """Read visible navigation and FAQ component data. Decode UTF-8 byte-counted text references."""
    s = "".join(json.loads(m)[1] for m in re.findall(r"self\.__next_f\.push\((\[1,.*?\])\)</script>", raw, re.S))
    stream = s.encode()
    strings = {
        m[1].decode(): stream[m.end() : m.end() + int(m[2], 16)].decode()
        for m in re.finditer(rb"([0-9a-f]+):T([0-9a-f]+),", stream)
    }

    def decode(obj):
        if isinstance(obj, list):
            return [decode(v) for v in obj]
        if isinstance(obj, dict):
            return {k: decode(v) for k, v in obj.items()}
        if isinstance(obj, str):
            if obj.startswith("$$"):
                return obj[1:]
            if re.fullmatch(r"\$[0-9a-f]+", obj):
                return strings[obj[1:]]
        return obj

    def fields(name):
        return [decode(json.JSONDecoder().raw_decode(s, m.end())[0]) for m in re.finditer('"' + name + '":', s)]

    nav = fields("navMenu")
    faq = [x for group in fields("faqs") for x in group]
    assert len(nav) <= 1
    return key(nav[0], shared["menus"]) if nav else "", faq


def anchors(node):
    return [
        {"href": x.get("href"), "label": lines(x).replace("\n", " "), "rel": x.get("rel", "")}
        for x in node.xpath("descendant-or-self::a[@href]")
    ]


def controls(node):
    return [
        {"tag": x.tag, "label": text(x), "attributes": dict(x.attrib)}
        for x in node.xpath(".//form|.//label|.//input|.//select|.//option|.//textarea|.//button|.//summary")
    ]


def media(node):
    items = []
    for x in node.xpath(".//img|.//video|.//source|.//audio|.//iframe"):
        src = x.get("src", "")
        original = first(parse_qs(urlsplit(src).query).get("url"), src) if src.startswith("/_next/image?") else src
        items.append({"tag": x.tag, "original": original, "attributes": dict(x.attrib)})
    return items


def faq_items(dom, faqs):
    entries = []
    for btn in dom.xpath("//main//button[@aria-expanded]"):
        ans = btn.getnext()
        entries.append(
            {"question": text(btn).rstrip("+").strip(), "answer": text(ans), "open": btn.get("aria-expanded")}
        )
    for det in dom.xpath("//main//details[summary]"):
        question = text(det.find("summary"))
        entries.append(
            {
                "question": question,
                "answer": text(det)[len(question) :].strip(),
                "open": str(det.get("open") is not None).lower(),
            }
        )
    for a, b in zip(entries, faqs):
        a["component"] = b
    if len(faqs) > len(entries):
        for b in faqs[len(entries) :]:
            entries.append({"question": "", "answer": "", "component": b})
    for x in dom.xpath("//main//p/strong[1]"):
        q = text(x)
        if re.match(r"^Q\s*:", q):
            entries.append(
                {
                    "question": re.sub(r"^Q\s*:\s*", "", q),
                    "answer": re.sub(r"^[AR]\s*:\s*", "", text(x.getparent())[len(q) :].strip()),
                    "open": "static",
                }
            )
    return entries


def table_cell(n):
    return text(n) or first(n.xpath(".//@aria-label"))


def reviews(n):
    out = []
    for x in n.xpath("//main//blockquote|//main//div[count(svg)=5]/following-sibling::p[1]"):
        sig = x.getnext()
        out.append(
            {
                "quote": text(x),
                "byline": " · ".join(text(s) for s in sig.xpath("./span"))
                if x.tag == "blockquote" and sig is not None
                else text(sig)
                if sig is not None
                else "",
                "stars": len(x.getparent().xpath(".//svg")) if x.tag == "p" else "",
            }
        )
    return out


def seo(n):
    return dict(
        title=n.findtext(".//title", ""),
        language=n.get("lang", ""),
        meta=[dict(x.attrib) for x in n.xpath("//meta")],
        canonical=first(n.xpath('//link[@rel="canonical"]/@href')),
        alternates=[dict(x.attrib) for x in n.xpath('//link[@rel="alternate"]')],
        structuredData=[json.loads(x.text) for x in n.xpath('//script[@type="application/ld+json"]')],
        headings=[
            dict(tag=x.tag, level=x.get("aria-level", x.tag[1:]), text=compact(lines(x).lstrip("# ")))
            for x in n.xpath(HEADING)
        ],
        speakable=[lines(x) for x in n.xpath('//*[@data-speakable="true"]')],
        microdata=[
            dict(x.attrib) for x in n.xpath("//*[@itemscope or @itemprop or @itemtype or @typeof or @vocab]")
        ],
    )


def page(path, src, kind, shared):
    raw = (ROOT / src).read_text(encoding="utf8")
    dom = html.fromstring(raw)
    nav, faqs = flight(raw, shared)
    meta = seo(dom)
    for x in dom.xpath("//script|//style"):
        x.drop_tree()
    ids = dom.xpath("//*[@id]/@id|//a[@name]/@name")
    main = first(dom.xpath("//main"), dom.find("body"))
    fallback = compact(
        " ".join(
            dom.xpath("//body//text()[not(ancestor::header or ancestor::main or ancestor::footer or ancestor::a)]")
        )
    )
    parts = {}
    switch = ""
    for el in dom.xpath("//body/a|//header[not(ancestor::main)]|//footer[not(ancestor::main)]"):
        links = anchors(el)
        if el.tag == "header":
            switch = first([x["href"] for x in links if x["label"] in ("FR", "EN", "ENGLISH", "FRANÇAIS")])
        part = {"copy": lines(el), "links": links, "controls": controls(el), "media": media(el)}
        parts[el.tag] = key(part, shared["components"])
    book = dict(
        path=path,
        url=BASE + path,
        source=src,
        lang=language(path),
        kind=kind,
        seo=meta,
        copy=lines(main),
        fallback=fallback,
        components=parts,
        navMenu=nav,
        switch=switch,
        links=anchors(main),
        controls=controls(main),
        media=media(main),
        tables=[
            [[table_cell(x) for x in tr.xpath("./th|./td")] for tr in tab.xpath(".//tr")]
            for tab in main.xpath(".//table")
        ],
        faq=faq_items(dom, faqs),
        reviews=reviews(dom) if kind == "home" else [],
    )
    all_links = []
    for i, x in enumerate(dom.xpath("//a[@href]")):
        region = next((a.tag for a in x.iterancestors() if a.tag in ("header", "main", "footer")), "body")
        all_links.append((region, x.get("href"), lines(x).replace("\n", " ")))
    business(book, main)
    md = ""
    if kind in ("article", "keyword", "method", "sector", "province", "about", "legal"):
        md = lines(main, True)
    return book, all_links, ids, md


def jsobj(content):
    """Translate only the site's data literals. No JS evaluation."""

    def quote(m):
        tok = m[0]
        if tok.startswith('"'):
            return tok
        if tok.startswith("."):
            return "0" + tok
        return json.dumps(tok)

    return json.loads(re.sub(r'"(?:[^"\\]|\\.)*"|\.[0-9]+|[A-Za-z_][A-Za-z_0-9]*(?=:)', quote, content))


def quote_copy(raw):
    lists = re.findall(r'(\[\{v:"",en:.*?\}\])', raw)
    choices = {k: jsobj(x) for k, x in zip(("jobType", "propertyType", "timeline"), lists)}
    assert len(lists) == 3
    messages = [
        dict(en=a, fr=b)
        for a, b in re.findall(r'\?"([^"]+)":"([^"]+)"', raw[raw.index('case"emergency-removal"') :])
    ]
    prompts = dict(zip(re.findall(r'case"([^"]+)":return .\?"Tell us:', raw) + ["default"], messages[:7]))
    assert len(prompts) == 7 and len(messages) == 29
    strings = re.findall(r'"((?:Please |Veuillez )[^"]*)"', raw[: raw.index('[{v:"",en:')])
    assert len(strings) % 2 == 0
    errors = [dict(en=a, fr=b) for a, b in zip(strings[::2], strings[1::2])]
    return dict(choices=choices, prompts=prompts, messages=messages[7:], errors=errors)


def enrich_query(b, shared):
    params = parse_qs(urlsplit(b["path"]).query)
    selected = first(params.get("jobType"))
    b["parameters"] = params
    b["prompt"] = shared["quote"]["prompts"].get(selected, shared["quote"]["prompts"]["default"])[b["lang"]]
    b["selectedInHTML"] = {}
    current = ""
    for v in b["controls"]:
        attrs = v["attributes"]
        if v["tag"] == "select":
            current = attrs.get("name")
        if v["tag"] == "option" and "selected" in attrs:
            b["selectedInHTML"][current] = attrs.get("value")
    return b["selectedInHTML"]


def client_data():
    shared = {"menus": {}, "components": {}}
    for file in sorted((ROOT / "site/_next/static/chunks").glob("*.js")):
        raw = file.read_text()
        if 'case"emergency-removal":return' in raw:
            quote = quote_copy(raw)
            assert shared.setdefault("quote", quote) == quote
            shared.setdefault("quoteSources", []).append(file.relative_to(ROOT).as_posix())
        if '"siteConfig",0,{' in raw:
            nav = [
                dict(en=a, fr=b)
                for a, b in re.findall(r'\?"([^"]+)":"([^"]+)"', raw[raw.index('?"Removal Methods"') :])
                if a[0].isupper() and a not in {"FR", "Close menu", "Français"}
            ]
            shared["navLabels"] = nav
            s = raw.split('"siteConfig",0,', 1)[1].split("])}", 1)[0]
            shared["site"] = jsobj(s)
            shared["siteSource"] = file.relative_to(ROOT).as_posix()
        if 'n={"paint-over":{en:' in raw:
            s = raw[raw.index('{"paint-over":{en:') :].split(";function o", 1)[0]
            methods, surfaces, regions = map(jsobj, re.split(r"(?<=\}),[is]=(?=\{)", s))
            labels = raw.split("x=l?", 1)[1].split(",y=", 1)[0]
            key_en, key_fr = map(jsobj, labels.replace("}:{", "}\n{").splitlines())
            shared["calculator"] = {
                "source": file.relative_to(ROOT).as_posix(),
                "methods": methods,
                "surfaces": surfaces,
                "provinces": regions,
                "en": key_en,
                "fr": key_fr,
                "formulaJS": raw.split(",y=", 1)[1].split(";return(0,t.jsxs)", 1)[0],
            }
    assert len(shared["site"]["keywords"]) == 15 and len(shared["calculator"]["methods"]) == 6
    return shared


def business(b, main):
    kind = b["kind"]
    if kind.startswith("local-") or kind in ("sector", "method"):
        b["features"] = [text(x) for x in main.xpath(".//dl/div/span[2]")]
    if kind.startswith("local-"):
        b["localFacts"] = {
            text(n[0]): text(n[1])
            for n in main.xpath("./section[2]//div[count(p)=2]|./section[4]//div[count(p)=2]")
        }
        b["cityPath"] = b["path"].rsplit("/", 1)[0]
        b["guide"] = first(main.xpath("./section[3]//a/@href"))
    if kind in ("sector", "method", "city"):
        b["methodCards"] = [
            dict(
                href=x.get("href"),
                name=text(x.xpath(".//h3")[0]),
                price=text(x.xpath(".//p")[0]) if x.xpath(".//p") else "",
            )
            for x in main.xpath(".//a[.//h3]")
        ]
    if kind in ("sector", "method"):
        b["overview"] = first([text(x) for x in main.xpath("./section[2]//h2/following-sibling::p[1]")])
    if kind == "method":
        b["price"] = first([text(x) for x in main.xpath("./section[2]//p")])
    if kind in ("city", "province"):
        b["stats"] = {
            text(x.getnext()): text(x)
            for x in main.xpath("./section[2]//div[div and p]/div[1][following-sibling::p]")
        }
    if kind == "city":
        labels = "population winter freezeThaw rainfall season bylaw deadline incidents hourly surfaces".split()
        facts = [text(x) for x in main.xpath("./section[3]//div[p]/p/strong")]
        assert len(facts) >= 10 and re.search("jour|day", facts[6]), b["path"]
        b["city"] = dict(zip(labels, facts))
        region = next(x for x in b["seo"]["structuredData"] if x["@type"] == "Service")["areaServed"]
        b["city"]["name"] = region["name"]
        b["city"]["province"] = region["containedInPlace"]["name"]
    if kind == "province":
        b["cities"] = [
            dict(path=x.get("href"), name=text(x.find("span")), population=text(x.xpath("./span[2]/span")[0]))
            for x in main.xpath(".//a[span[2]/span]")
        ]
    if kind in ("method", "sector", "keyword", "article"):
        b["takeaways"] = [text(x) for x in main.xpath(".//blockquote//li")]
    if kind == "article":
        b["category"] = first(main.xpath("./section[1]//div[span[2]]/span[1]/text()"))


@lru_cache(None)
def intrinsic(url):
    rel = pathof(url)
    if not rel.startswith("/") or ".." in rel:
        return ""
    f = ROOT / "site" / rel.lstrip("/")
    if not f.is_file():
        return ""
    with Image.open(f) as im:
        return f"{im.width}x{im.height}"


def seo_row(b, sm):
    p = b["path"]
    seo = b["seo"]
    meta = {x.get("name") or x.get("property"): x.get("content", "") for x in seo["meta"]}
    alt = {x["hreflang"]: pathof(x["href"]) for x in seo["alternates"] if x.get("hreflang")}
    h1 = [x["text"] for x in seo["headings"] if x["tag"] == "h1"]
    og = meta.get("og:image", "")
    props = seo["structuredData"]
    return dict(
        path=p,
        language=b["lang"],
        family=b["kind"],
        sitemap=int(p in sm),
        lastmod=sm.get(p, {}).get("lastmod", ""),
        title=seo["title"],
        description=meta.get("description", ""),
        robots=meta.get("robots", ""),
        canonical=pathof(seo["canonical"]),
        en=alt.get("en-CA", ""),
        fr=alt.get("fr-CA", ""),
        x_default=alt.get("x-default", ""),
        language_switch=b["switch"],
        lang=seo["language"],
        h1_count=len(h1),
        h1=" | ".join(h1),
        headings=len(seo["headings"]),
        og_locale=meta.get("og:locale", ""),
        og_url=pathof(meta.get("og:url", "")),
        og_image=pathof(og),
        og_size="x".join(meta.get("og:image:" + prop, "") for prop in ("width", "height")) if og else "",
        og_intrinsic=intrinsic(og),
        twitter_image=pathof(meta.get("twitter:image", "")),
        complete_cards=int(
            all(
                meta.get(x)
                for x in "twitter:card twitter:title twitter:description twitter:image og:title og:description og:image og:image:alt".split()
            )
        ),
        google_verification=int(bool(meta.get("google-site-verification"))),
        schema=" | ".join(schema_type(x) for x in props),
        speakable=len(seo["speakable"]),
        questions=len(b["faq"]),
        tables=len(b["tables"]),
        text_sha256=sha(b["copy"]),
        source=b["source"],
    )


def compare_answers(b):
    pairs = []
    visible = list(b["faq"])
    for obj in b["seo"]["structuredData"]:
        if obj["@type"] != "FAQPage":
            continue
        for row in obj["mainEntity"]:
            q = compact(row["name"])
            a = compact(row["acceptedAnswer"]["text"])
            source = next((x for x in visible if x["question"] == q), None)
            if source:
                visible.remove(source)
                mode = "match" if source["answer"] == a else "answer differs"
            else:
                mode = "schema only"
            pairs.append((mode, q, a, source or {}))
    for q in visible:
        pairs.append(("copy only", "", "", q))
    return [
        dict(
            path=b["path"],
            language=b["lang"],
            result=mode,
            schema_question=q,
            schema_answer=a,
            visible_question=x.get("question", ""),
            visible_answer=x.get("answer", ""),
            initial=x.get("open", ""),
        )
        for mode, q, a, x in pairs
    ]


def inputs():
    with (ROOT / "archive/responses.jsonl").open() as f:
        return [json.loads(x) for x in f]


def link_graph(links, rows, responses, ids):
    edges = defaultdict(set)
    inbounds = defaultdict(set)
    grouped = []
    issues = []
    contacts = []
    outbound = []
    for p, targets in links.items():
        counts = Counter(targets)
        for (region, href, label), n in counts.items():
            record = dict(path=p, area=region, href=href, label=label, occurrences=n)
            if href.startswith(("tel:", "mailto:")):
                contacts.append(record)
                continue
            u = urlsplit(urljoin(BASE + p, href))
            if u.hostname not in ("graffitiremoval.ca", "www.graffitiremoval.ca"):
                outbound.append(record)
                continue
            url = u._replace(fragment="").geturl()
            path = u.path or "/"
            res = responses.get(url, responses.get(BASE + path, {}))
            status = res.get("status", "")
            category = res.get("kind", "")
            fragment = unquote(u.fragment)
            issue = ""
            if category == "soft404":
                issue = "soft 404"
            elif status != 200:
                issue = "HTTP " + str(status or "unverified")
            elif fragment and fragment not in ids.get(path, ()):
                issue = "missing fragment"
            elif path != p and path in rows and rows[path]["canonical"] != path:
                issue = "noncanonical"
            elif (
                region == "header"
                and label in ("FR", "EN", "Français", "English")
                and path != rows[p][language(path)]
            ):
                issue = "language switch"
            if path in rows and path != p:
                edges[p].add(path)
                inbounds[path].add(p)
            grouped.append(
                dict(**record, target=path, status=status, observation=category, fragment=fragment, issue=issue)
            )
            if issue:
                candidate = ""
                if issue in ("language switch", "noncanonical"):
                    candidate = rows[p][language(path)] if issue == "language switch" else rows[path]["canonical"]
                issues.append(dict(**record, issue=issue, candidate=candidate))
    depths = {"/": 0, "/fr": 0}
    queue = deque(depths)
    while queue:
        node = queue.popleft()
        for end in edges[node]:
            if end not in depths:
                depths[end] = depths[node] + 1
                queue.append(end)
    for p, r in rows.items():
        r.update(depth=depths.get(p, ""), incoming=len(inbounds[p]), outgoing=len(edges[p]))
    return grouped, issues, contacts, outbound


def relationships(rows, books, sm_pairs):
    pair = defaultdict(set)
    aliases = []
    for path, row in rows.items():
        primary = row["canonical"] or path
        en, fr = row["en"], row["fr"]
        other = fr if row["language"] == "en" else en
        if not other:
            other = sm_pairs.get(primary, "")
        row["counterpart"] = other
        row["reciprocal"] = int(
            bool(
                other
                and path == row[row["language"]]
                and rows.get(other, {}).get("en") == en
                and rows.get(other, {}).get("fr") == fr
            )
        )
        pair[(en, fr)].add(path)
        if primary != path:
            a = books[path]["seo"]
            b = books.get(primary, {}).get("seo", {})
            aliases.append(
                dict(
                    path=path,
                    canonical=primary,
                    counterpart=other,
                    family=row["family"],
                    text_match=int(row["text_sha256"] == rows.get(primary, {}).get("text_sha256")),
                    metadata_match=int(a["meta"] == b.get("meta") and a["title"] == b.get("title")),
                    structured_match=int(a["structuredData"] == b.get("structuredData")),
                )
            )
    result = []
    for (en, fr), group in sorted(pair.items()):
        en_r, fr_r = rows.get(en, {}), rows.get(fr, {})
        good = bool(en_r.get("reciprocal") and fr_r.get("reciprocal"))
        result.append(
            dict(
                en=en,
                fr=fr,
                family=en_r.get("family", fr_r.get("family")),
                evidence="reciprocal hreflang" if good else "review",
                en_sitemap=en_r.get("sitemap"),
                fr_sitemap=fr_r.get("sitemap"),
                en_aliases=" | ".join(sorted(x for x in group - {en, fr} if language(x) == "en")),
                fr_aliases=" | ".join(sorted(x for x in group - {en, fr} if language(x) == "fr")),
            )
        )
    return result, aliases


def load_variants():
    files = []
    for name in ["representations", "webp", "www", "probes"]:
        f = ROOT / f"archive/{name}.jsonl"
        if f.exists():
            files.extend(json.loads(x, object_hook=None) | {"manifest": name} for x in f.read_text().splitlines())
    return files


def metrics(rows):
    r = list(rows)
    return dict(
        paths=len(r),
        language=dict(Counter(i["language"] for i in r)),
        families=dict(Counter(i["family"] for i in r)),
        reachable=sum(i["depth"] != "" for i in r),
        inbound=sum(i["incoming"] > 0 for i in r),
        noindex=sum("noindex" in i["robots"] for i in r),
        canonical_self=sum(i["canonical"] == i["path"] for i in r),
        reciprocal=sum(i["reciprocal"] for i in r),
        x_default=sum(bool(i["x_default"]) and i["x_default"] == i["en"] for i in r),
        switch_match=sum(i["language_switch"] == i["counterpart"] for i in r),
        complete_cards=sum(i["complete_cards"] for i in r),
        image_dimensions_match=sum(bool(i["og_size"]) and i["og_size"] == i["og_intrinsic"] for i in r),
        image_matches_twitter=sum(bool(i["og_image"]) and i["og_image"] == i["twitter_image"] for i in r),
        og_canonical=sum(i["canonical"] == i["og_url"] for i in r),
        verification_tag=sum(i["google_verification"] for i in r),
        locale_match=sum(
            i["lang"] == i["language"] + "-CA" and i["og_locale"] == i["language"] + "_CA" for i in r
        ),
        complete_heads=sum(bool(i["title"] and i["description"] and i["h1"]) and i["h1_count"] == 1 for i in r),
        distinct_titles=len({i["title"] for i in r}),
        distinct_descriptions=len({i["description"] for i in r}),
        distinct_copy=len({i["text_sha256"] for i in r}),
        headings=sum(i["headings"] for i in r),
        speakable=sum(i["speakable"] for i in r),
        displayed_questions=sum(i["questions"] for i in r),
        tables=sum(i["tables"] for i in r),
    )


def make_graph_data(books, links, ids, sm, sm_pairs, byurl):
    rows = {p: seo_row(b, sm) for p, b in books.items()}
    pairs, aliases = relationships(rows, books, sm_pairs)
    for row in aliases:
        a = rows[row["path"]]
        c = rows.get(row["canonical"], {})
        row.update(
            robots=a["robots"],
            canonical_robots=c.get("robots", ""),
            sitemap=a["sitemap"],
            canonical_sitemap=c.get("sitemap", ""),
        )
    old, issues, contacts, external = link_graph(links, rows, byurl, ids)
    migration = migration_rows(rows, byurl)
    return rows, dict(
        internal_links=old,
        link_issues=issues,
        contacts=contacts,
        outbound_links=external,
        language_pairs=pairs,
        aliases=aliases,
        migration=migration,
    )


def migration_rows(rows, byurl):
    migration = []
    for p, r in rows.items():
        a = r["canonical"]
        if a and a != p:
            note = "Retain alias. Review content differences before 301."
            if rows.get(a, {}).get("robots") != r["robots"]:
                note = "Resolve indexing conflict before consolidation."
        else:
            note = "Retain URL and indexing." if r["depth"] != "" else "Retain URL. Review discoverability."
        migration.append(
            dict(
                url=BASE + p,
                classification=r["family"],
                status=200,
                existing_target="",
                recommended=BASE + p,
                canonical=a,
                action=note,
            )
        )
    for u, r in byurl.items():
        if r["kind"] == "page" and "?" not in u:
            continue
        if r["kind"] in ("asset", "variant") and r["status"] == 200:
            continue
        action = ""
        recommended = ""
        if r["redirect"]:
            action = "Preserve redirect and query string."
            recommended = r["redirect"]
        elif r["kind"] == "www" and r["status"] == 200:
            action = "Review host consolidation after confirming parity."
            recommended = BASE + pathof(u)
        elif r["kind"] in ("error", "soft404"):
            action = "Review history. Return true 404 if no equivalent."
        elif "?" in u and r["mime"] == "text/html":
            action = "Retain quote query parameters on navigation."
            recommended = u
        if action:
            migration.append(
                dict(
                    url=u,
                    classification=r["kind"],
                    status=r["status"],
                    existing_target=r["redirect"],
                    recommended=recommended,
                    canonical="",
                    action=action,
                )
            )
    for r in load_variants():
        if r["url"] in byurl:
            continue
        if r["manifest"] == "probes":
            target = urljoin(r["url"], r["location"])
            migration.append(
                dict(
                    url=r["url"],
                    classification="slash",
                    status=r["status"],
                    existing_target=target,
                    recommended=target,
                    canonical="",
                    action="Preserve trailing-slash redirect.",
                )
            )
        if (
            r["manifest"] == "www"
            and r.get("apex", "").startswith(BASE + "/")
            and r["apex"].removeprefix(BASE).split("?")[0] in rows
        ):
            migration.append(
                dict(
                    url=r["url"],
                    classification="www",
                    status=r["status"],
                    existing_target=r.get("location", ""),
                    recommended=r["apex"],
                    canonical="",
                    action="Review host consolidation after confirming parity.",
                )
            )
    return migration


def chapter(p, b, row):
    if "?" in p:
        return b["lang"] + "/queries.json"
    kind = b["kind"]
    key = kind
    if kind.startswith("local-"):
        key = kind + "-" + row["en"].split("/")[-1]
    elif kind in ("home", "legal", "about", "faq", "contact", "directory"):
        key = "core"
    else:
        key = "cities" if kind == "city" else kind + "s"
    return b["lang"] + "/" + key + ".json"


def generate_books(books, rows, md, output):
    chapters = defaultdict(list)
    index = {}
    for p, b in books.items():
        row = rows[p]
        name = chapter(p, b, row)
        index[p] = dict(
            file=name,
            index=len(chapters[name]),
            family=b["kind"],
            language=b["lang"],
            counterpart=row["counterpart"],
            canonical=row["canonical"],
            source=b["source"],
        )
        if p in md:
            folder = b["kind"] if b["kind"] in ("about", "legal") else b["kind"] + "s"
            markdown_name = b["lang"] + "/" + folder + "/" + p.split("/")[-1] + ".md"
            index[p]["markdown"] = markdown_name
            output(BOOK + markdown_name, "`" + b["url"] + "`\n\n" + md[p] + "\n")
        chapters[name].append(b)
    for name, body in chapters.items():
        output(BOOK + name, body)
    return index


def tables_for(b, row, data):
    p = b["path"]
    common = dict(path=p, language=b["lang"])
    family = b["kind"]
    info = dict(**common, canonical=row["canonical"], h1=row["h1"])
    if family == "city":
        data["cities"].append(dict(**common, **b["city"], methods=short(b["methodCards"])))
    if family == "province":
        data["provinces"].append(dict(**common, **{"stats": short(b["stats"]), "cities": short(b["cities"])}))
    if family == "method":
        data["methods"].append(
            dict(
                **info,
                price=b["price"],
                description=b["overview"],
                specifications=short(b["features"]),
                related=short(b["methodCards"]),
            )
        )
    if family == "sector":
        data["sectors"].append(
            dict(**info, description=b["overview"], uses=short(b["features"]), recommended=short(b["methodCards"]))
        )
    if family.startswith("local-"):
        data["local_services"].append(
            dict(
                **common,
                canonical=row["canonical"],
                city=b["cityPath"],
                national=b["guide"],
                category=family,
                local=short(b["localFacts"]),
                included=short(b["features"]),
            )
        )
    if family == "keyword":
        data["keywords"].append(
            dict(**info, title=row["title"], description=row["description"], takeaways=short(b["takeaways"]))
        )
    if family in ("article", "keyword", "method", "sector", "province", "city"):
        data["topics"].append(
            dict(
                **info,
                family=family,
                title=row["title"],
                subtopics=short([h["text"] for h in b["seo"]["headings"] if h["level"] == "2"]),
            )
        )
    for review in b["reviews"]:
        data["reviews"].append(dict(**common, **review))
    for i, tab in enumerate(b["tables"]):
        for j, cells in enumerate(tab):
            data["tables"].append(dict(**common, table=i, row=j, cells=short(cells)))
    for i, t in enumerate(b["copy"].splitlines(), 1):
        if "$" in t:
            data["price_mentions"].append(dict(**common, line=i, text=t))
    for media_item in b["media"]:
        attr = media_item["attributes"]
        data["media_placements"].append(
            dict(
                **common,
                tag=media_item["tag"],
                original=media_item["original"],
                src=attr.get("src", ""),
                has_alt=int("alt" in attr),
                alt=attr.get("alt", ""),
            )
        )
    for obj in b["seo"]["structuredData"]:
        typ = schema_type(obj)
        if typ == "Article":
            data["articles"].append(
                dict(
                    **info,
                    category=b.get("category"),
                    headline=obj["headline"],
                    author=short(obj.get("author")),
                    published=obj.get("datePublished", ""),
                    modified=obj.get("dateModified", ""),
                    image=obj.get("image", ""),
                    takeaways=short(b["takeaways"]),
                )
            )
        if typ == "Service":
            offers = obj.get("offers") or {}
            data["services"].append(
                dict(
                    **common,
                    name=obj.get("name", ""),
                    url=obj.get("url", ""),
                    image=obj.get("image", ""),
                    area=short(obj.get("areaServed")),
                    offers=short(offers),
                )
            )
    data["questions"].extend(compare_answers(b))


def schema_details(b, byurl, data):
    """Audit URL-valued fields and the specific selectors declared by the captured site."""

    def visit(obj, trail):
        if isinstance(obj, dict):
            for k, val in obj.items():
                yield from visit(val, trail + [k])
        elif isinstance(obj, list):
            for i, val in enumerate(obj):
                yield from visit(val, trail + [str(i)])
        elif isinstance(obj, str) and obj.startswith(("http://", "https://")) and trail[-1] != "@context":
            yield trail, obj

    for obj in b["seo"]["structuredData"]:
        for trail, url in visit(obj, []):
            target = url.split("#")[0]
            if target == BASE:
                target += "/"
            r = byurl.get(target, {})
            data["schema_links"].append(
                dict(
                    path=b["path"],
                    schema=schema_type(obj),
                    field=".".join(trail),
                    url=url,
                    status=r.get("status", ""),
                    kind=r.get("kind", "unknown"),
                )
            )
        if not obj.get("speakable"):
            continue
        d = html.fromstring((ROOT / b["source"]).read_text())
        selectors = {
            '[data-speakable="true"]': '//*[@data-speakable="true"]',
            "h1": "//h1",
            ".prose": '//*[contains(concat(" ", normalize-space(@class), " "), " prose ")]',
            "article .prose": '//article//*[contains(concat(" ", normalize-space(@class), " "), " prose ")]',
        }
        for css in obj["speakable"]["cssSelector"]:
            data["speakable"].append(
                dict(path=b["path"], selector=css, matching_elements=len(d.xpath(selectors[css])))
            )


def gather(shared, books, rows, byurl, data):
    for p, b in books.items():
        tables_for(b, rows[p], data)
        schema_details(b, byurl, data)
    for group in ("methods", "surfaces", "provinces"):
        for slug, x in shared["calculator"][group].items():
            data["calculator"].append(
                dict(
                    group=group,
                    key=slug,
                    en=x["en"],
                    fr=x["fr"],
                    details=short({k: v for k, v in x.items() if k not in ("en", "fr")}),
                )
            )
    for key, menu in shared["menus"].items():
        for group in ("products", "industries", "citiesByProvince"):
            for item in menu[group]:
                for record in item.get("cities", [item]):
                    target = record["href"]
                    r = byurl.get(BASE + target, {})
                    data["menu"].append(
                        dict(
                            menu_id=key,
                            group=group,
                            province=item.get("province", ""),
                            **record,
                            status=r.get("status", ""),
                            observation=r.get("kind", ""),
                            canonical=rows.get(target, {}).get("canonical", pathof(r.get("redirect", ""))),
                        )
                    )


def catalogue(books, index, rows, files, output):
    lookup = []
    for p, r in rows.items():
        b = books[p]
        extension = [b["prompt"]] if b.get("prompt") else []
        for x in compare_answers(b):
            if x["result"] in ("schema only", "answer differs"):
                extension.extend([x["schema_question"], x["schema_answer"]])
        lookup.append(
            [
                p,
                r["title"],
                r["language"],
                r["family"],
                r["sitemap"],
                int("noindex" in r["robots"]),
                r["depth"],
                r["counterpart"],
                index[p]["file"],
                index[p]["index"],
                r["description"],
                b["copy"],
                "\n".join(extension),
                r["canonical"],
                r["schema"],
                index[p].get("markdown", ""),
            ]
        )
    resources = [
        [
            r["url"],
            r["status"],
            r["mime"],
            r["path"],
            r["size"],
            r.get("kind", r.get("mode", r.get("manifest"))),
            r["sha256"],
        ]
        for r in files
    ]
    payload = (
        short([lookup, resources])
        .replace("<", "\\u003c")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    output(
        "docs/lookup.html",
        Path(__file__).with_name("content-lookup.html").read_text().replace("/*INVENTORY*/", payload),
    )


def build(out, check, refresh=False):
    touched = []

    def output(name, body):
        target = out / name
        if not isinstance(body, str):
            body = json.dumps(body, ensure_ascii=False, indent=2) + "\n"
        if check:
            assert target.read_bytes() == body.encode(), name
        else:
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(body.encode())
        touched.append(name)

    def csvfile(name, seq):
        if not seq:
            return
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(seq[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(seq)
        output("docs/" + name.replace("_", "-") + ".csv", buf.getvalue())

    if refresh:

        def csv_rows(name):
            with (out / ("docs/" + name + ".csv")).open() as f:
                return list(csv.DictReader(f))

        findings = json.loads((out / "docs/content-audit.json").read_text())
        index = json.loads((out / BOOK / "page-index.json").read_text())
        chapters = {x: json.loads((out / BOOK / x).read_text()) for x in set(v["file"] for v in index.values())}
        books = {p: chapters[e["file"]][e["index"]] for p, e in index.items()}
        inputs_now = inputs()
        byurl = {r["url"]: r for r in inputs_now}
        assert set(books) == {
            pathof(r["url"])
            for r in inputs_now
            if r["kind"] == "page" or (r["kind"] == "query" and r["mime"] == "text/html")
        }, "Page set changed. Run full extraction."
        paths = {x["path"]: x for x in csv_rows("pages")}
        quotes = {x["path"]: x for x in csv_rows("query-content")}
        rows = paths | quotes
        for r in rows.values():
            r["sitemap"] = int(r["sitemap"])
            if r["depth"] != "":
                r["depth"] = int(r["depth"])
        files = inputs_now + load_variants()
        catalogue(books, index, rows, files, output)
        migration = migration_rows(paths, byurl)
        csvfile("migration", migration)
        findings["catalogue_responses"] = len(files)
        findings["tables"]["migration"] = len(migration)
        output("docs/content-audit.json", findings)
        print(len(files), "response records,", len(migration), "migration rows")
        return
    sm = sitemap()
    kind, sm_pairs = classify(sm)
    all_inputs = inputs()
    byurl = {r["url"]: r for r in all_inputs}
    variants = load_variants()
    shared = client_data()
    books, links, ids, md, queries = {}, {}, {}, {}, {}
    for u, r in sorted(byurl.items()):
        p = pathof(u)
        query = p.startswith(("/contact?", "/fr/nous-joindre?"))
        if not (r["kind"] == "page" or query and r["kind"] == "query" and r["status"] == 200):
            continue
        typ = "query" if query else kind(p)
        b, a, i, m = page(p, r["path"], typ, shared)
        assert p == b["path"], (p, b["path"])
        if query:
            queries[p] = b
        else:
            books[p] = b
            links[p] = a
            ids[p] = i
        if m:
            md[p] = m
    rows, links_data = make_graph_data(books, links, ids, sm, sm_pairs, byurl)
    exports = defaultdict(list, links_data)
    gather(shared, books, rows, byurl, exports)
    for table, seq in exports.items():
        csvfile(table, seq)
    csvfile("pages", list(rows.values()))
    queryrows = {}
    for p, b in queries.items():
        q = seo_row(b, sm)
        target = q["fr"] if b["lang"] == "en" else q["en"]
        suggested = target + "?" + urlsplit(p).query
        enrich_query(b, shared)
        q.update(
            counterpart=suggested if suggested in queries else "",
            depth="",
            selected_html=short(b["selectedInHTML"]),
            client_hint=b["prompt"],
            base_copy=int(q["text_sha256"] == rows[p.split("?")[0]]["text_sha256"]),
        )
        queryrows[p] = q
    csvfile("query-content", list(queryrows.values()))
    output(BOOK + "shared.json", shared)
    business_data = dict(
        aiGuide=(ROOT / "site/llms.txt").read_text(),
        indexing=(ROOT / "site/robots.txt").read_text(),
        organizations={
            p: [obj for obj in b["seo"]["structuredData"] if obj["@type"] in ("Organization", "WebSite")]
            for p, b in books.items()
            if any(x["@type"] in ("Organization", "WebSite") for x in b["seo"]["structuredData"])
        },
        contactLinks=dict(Counter(x["href"] for x in exports["contacts"])),
    )
    output(BOOK + "business.json", business_data)
    output(BOOK + "sitemap.json", sm)
    index = generate_books(books | queries, rows | queryrows, md, output)
    output(BOOK + "page-index.json", index)
    catalogue(books | queries, index, rows | queryrows, all_inputs + variants, output)
    findings = dict(
        pages=metrics(rows.values()),
        sitemap=metrics(x for x in rows.values() if x["sitemap"]),
        primary=metrics(x for x in rows.values() if x["path"] == x["canonical"]),
        query_count=len(queries),
        schemas=dict(Counter(schema_type(obj) for b in books.values() for obj in b["seo"]["structuredData"])),
        microdata=sum(len(b["seo"]["microdata"]) for b in books.values()),
        menu_sets=len(shared["menus"]),
        components=len(shared["components"]),
        issues=dict(Counter(x["issue"] for x in exports["link_issues"])),
        questions=dict(Counter(x["result"] for x in exports["questions"])),
        aliases=dict(Counter(x["family"] for x in exports["aliases"])),
        formats=dict(Counter(Path(p).suffix for p in touched)),
        tables={name: len(seq) for name, seq in exports.items()},
        catalogue_responses=len(all_inputs) + len(variants),
    )
    output("docs/content-audit.json", findings)
    print(json.dumps(findings, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT)
    ap.add_argument(
        "--check", action="store_true", help="Verify every generated file byte-for-byte without rewriting"
    )
    ap.add_argument(
        "--refresh-resources",
        action="store_true",
        help="Refresh only catalogue, audit count and migration worksheet after supplementary crawls",
    )
    args = ap.parse_args()
    build(args.out, args.check, refresh=args.refresh_resources)
