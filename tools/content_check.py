"""Read-only verification of the bilingual inventory using the Python standard library."""

import argparse
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://graffitiremoval.ca"


def compact(s):
    return " ".join(s.split())


def normalized(s):
    return re.sub(r"[\s#-]+", "", s)


def diff(a, b):
    k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return k, a[max(k - 15, 0) : k + 80], b[max(k - 15, 0) : k + 80]


def check(a, b, context):
    if a != b:
        raise ValueError((context, diff(str(a), str(b))))


class SavedHTML(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.title = ""
        self.lang = ""
        self.links = []
        self.media = []
        self.controls = []
        self.headings = []
        self.schema = []
        self.meta = []
        self.tables = []
        self.alternates = []
        self.canonical = ""
        self.visible = []
        self.body = False
        self.ignore = ""
        self.in_title = False
        self.heading = ""
        self.cell = ""
        self.in_schema = False
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {key: (val or "") for key, val in attrs}
        if tag == "html":
            self.lang = a["lang"]
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            self.meta.append(a)
        elif tag == "link":
            if a.get("rel") == "alternate":
                self.alternates.append(a)
            if a.get("rel") == "canonical":
                self.canonical = a["href"]
        elif tag == "a" and "href" in a:
            self.links.append(a["href"])
        elif tag in ("script", "style"):
            self.ignore = tag
            self.in_schema = a.get("type") == "application/ld+json"
        elif tag == "body":
            self.body = True
        elif tag in ("img", "video", "audio", "source", "iframe"):
            self.media.append((tag, a.get("src"), a.get("srcset"), a.get("alt")))
        elif tag in ("form", "input", "button", "textarea", "select", "option", "summary", "label"):
            self.controls.append((tag, a.get("name"), a.get("value"), a.get("placeholder")))
        elif tag == "table":
            self.tables.append([])
        elif tag == "tr":
            self.tables[-1].append([])
        elif tag in ("th", "td"):
            self.cell = tag
            self.tables[-1][-1].append("")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") or a.get("role") == "heading":
            self.heading = tag
            self.headings.append([tag, ""])
        if self.cell and a.get("aria-label") and not self.tables[-1][-1][-1]:
            self.tables[-1][-1][-1] = a["aria-label"]

    def handle_endtag(self, tag):
        if tag == self.ignore:
            self.ignore = ""
            self.in_schema = False
        elif tag == "body":
            self.body = False
        elif tag == "title":
            self.in_title = False
        elif tag == self.heading:
            self.heading = ""
        elif tag == self.cell:
            self.cell = ""
            self.tables[-1][-1][-1] = compact(self.tables[-1][-1][-1])

    def handle_data(self, s):
        if self.in_title:
            self.title += s
        if self.in_schema:
            self.schema.append(json.loads(s))
        if self.ignore or not self.body:
            return
        self.visible.append(s)
        if self.cell:
            self.tables[-1][-1][-1] += s
        if self.heading:
            self.headings[-1][1] += s


def verify_markup(b, components, counts):
    p = b["path"]
    d = SavedHTML((ROOT / b["source"]).read_text())
    s = b["seo"]
    check(
        (s["language"], s["title"], s["canonical"]),
        (d.lang, d.title, d.canonical),
        p + " language, title, canonical",
    )
    check(s["meta"], d.meta, p + " metadata")
    check(s["alternates"], d.alternates, p + " alternates")
    check(s["structuredData"], d.schema, p + " JSON-LD")
    check(
        [(x["tag"], normalized(x["text"])) for x in s["headings"]],
        [(tag, normalized(t)) for tag, t in d.headings],
        p + " headings",
    )
    check(b["tables"], d.tables, p + " tables")
    chrome = {key: components[val] for key, val in b["components"].items()}
    rendered = (
        chrome["a"]["copy"] + chrome["header"]["copy"] + b["fallback"] + b["copy"] + chrome["footer"]["copy"]
    )
    check(normalized(rendered), normalized("".join(d.visible)), p + " complete body text")
    for attr in ("links", "controls", "media"):
        seq = chrome["a"][attr] + chrome["header"][attr] + b[attr] + chrome["footer"][attr]
        if attr == "links":
            check([x["href"] for x in seq], d.links, p + " all anchors")
        if attr == "media":
            check(
                [(x["tag"], *[x["attributes"].get(k) for k in ("src", "srcset", "alt")]) for x in seq],
                d.media,
                p + " all media",
            )
        if attr == "controls":
            check(
                [(x["tag"], *[x["attributes"].get(k) for k in ("name", "value", "placeholder")]) for x in seq],
                d.controls,
                p + " all form controls",
            )
    for k in ("links", "controls", "media", "headings", "meta", "schema", "tables"):
        counts[k] += len(getattr(d, k))
    counts["query" if "?" in p else "page"] += 1
    counts["table_rows"] += sum(map(len, d.tables))
    for series in ("features", "takeaways", "stats", "localFacts", "city"):
        if series not in b:
            continue
        seq = b[series].values() if isinstance(b[series], dict) else b[series]
        for val in seq:
            if normalized(val) not in normalized(rendered) and not series == "city":
                raise ValueError((p, series, val))
    return d.links


def component_data(raw, key):
    m = re.search('"' + key + '":', raw)
    if m is None:
        return []
    return json.JSONDecoder().raw_decode(raw, m.end())[0]


def flight_match(b, record, shared, counts):
    stream = (ROOT / record["path"]).read_text()
    p = b["path"]
    menu = component_data(stream, "navMenu")
    check(menu, shared["menus"][b["navMenu"]], p + " application menu")
    faqs = component_data(stream, "faqs")
    excerpt = [x for x in b["faq"] if x.get("component")]
    check(len(faqs), len(excerpt), p + " component count")
    for f, html_item in zip(faqs, excerpt):
        v = f["answerHtml"]
        if v.startswith("$") and re.fullmatch(r"\$[0-9a-f]+", v):
            h = re.search(r"(?:^|\n)" + v[1:] + r":T([0-9a-f]+),", stream)
            if not h:
                raise ValueError((p, "unresolved Flight reference", v))
            f["answerHtml"] = stream[h.end() :].encode()[: int(h[1], 16)].decode()
        check(f, html_item["component"], p + " FAQ response")
        check(f["question"], html_item["question"], p + " FAQ question")
        ans = SavedHTML("<body>" + f["answerHtml"] + "</body>")
        check(compact("".join(ans.visible)), html_item["answer"], p + " displayed answer")
    counts["component_payloads"] += 1
    counts["component_answers"] += len(faqs)


def verify(out, partial=False):
    docs = out / "docs"
    book = out / "archive/content"

    def records(manifest):
        with (ROOT / "archive" / (manifest + ".jsonl")).open() as f:
            return [json.loads(x) for x in f]

    def rows(name):
        with (docs / (name + ".csv")).open() as f:
            yield from csv.DictReader(f)

    counts = Counter()
    index = json.loads((book / "page-index.json").read_text())
    chapters = {x: json.loads((book / x).read_text()) for x in {i["file"] for i in index.values()}}
    shared = json.loads((book / "shared.json").read_text())
    books = {}
    bypath = {
        x["path"]: x
        for table in ("pages", "query-content")
        if (docs / (table + ".csv")).exists()
        for x in rows(table)
    }
    check(set(index), set(bypath), "indexed path coverage")
    sm = {
        x.findtext("{*}loc").removeprefix(BASE) or "/": x.findtext("{*}lastmod")
        for x in ET.parse(ROOT / "site/sitemap.xml").getroot()
    }
    check(sm, {p: x["lastmod"] for p, x in bypath.items() if x["sitemap"] == "1"}, "sitemap")
    primary = records("responses")
    browser = records("representations")
    flight = {x["url"]: x for x in browser if x["mode"] == "flight"}
    covered = {
        r["url"].removeprefix(BASE): r["path"]
        for r in primary
        if r["kind"] in ("page", "query") and r["mime"] == "text/html"
    }
    if not partial:
        check(covered, {k: v["source"] for k, v in index.items()}, "all normal and query pages")
    allanchors = Counter()
    for p, entry in index.items():
        b = chapters[entry["file"]][entry["index"]]
        books[p] = b
        check((p, entry["source"], BASE + p), (b["path"], b["source"], b["url"]), p + " source record")
        anchors = verify_markup(b, shared["components"], counts)
        if "?" not in p:
            allanchors.update((p, u) for u in anchors)
        if b["url"] in flight:
            flight_match(b, flight[b["url"]], shared, counts)
        elif not partial:
            raise ValueError(("no Flight capture", p))
        r = bypath[p]
        check(r["text_sha256"], hashlib.sha256(b["copy"].encode()).hexdigest(), p + " page hash")
        if "markdown" in entry:
            doc = (book / entry["markdown"]).read_text()
            if b["url"] not in doc or r["h1"] not in compact(doc):
                raise ValueError((p, "missing Markdown title"))
            counts["markdown"] += 1
    csv_anchors = Counter()
    for table in ("contacts", "internal-links", "outbound-links"):
        if not (docs / (table + ".csv")).exists():
            continue
        for x in rows(table):
            csv_anchors[x["path"], x["href"]] += int(x["occurrences"])
    check(allanchors, csv_anchors, "complete anchor CSV")
    counts["anchor_csv_occurrences"] = sum(csv_anchors.values())
    for x in rows("tables"):
        check(
            json.loads(x["cells"]),
            books[x["path"]]["tables"][int(x["table"])][int(x["row"])],
            x["path"] + " table cells",
        )
        counts["csv_table_rows"] += 1
    for x in rows("questions"):
        if x["visible_question"]:
            counts["copy_q"] += 1
        if x["schema_question"]:
            counts["schema_q"] += 1
    for x in rows("cities"):
        facts = books[x["path"]]["city"]
        check({k: x[k] for k in facts}, facts, x["path"] + " city data")
    for x in rows("local-services"):
        b = books[x["path"]]
        check(
            (json.loads(x["local"]), json.loads(x["included"])),
            (b["localFacts"], b["features"]),
            x["path"] + " local service",
        )
    check(counts["copy_q"], sum(len(b["faq"]) for b in books.values()), "visible QA")
    check(
        counts["schema_q"],
        sum(
            len(s["mainEntity"])
            for b in books.values()
            for s in b["seo"]["structuredData"]
            if s["@type"] == "FAQPage"
        ),
        "schema QA",
    )
    shown = Counter()
    structured = Counter()
    for x in rows("questions"):
        if x["visible_question"]:
            shown[x["path"], x["visible_question"], x["visible_answer"]] += 1
        if x["schema_question"]:
            structured[x["path"], x["schema_question"], x["schema_answer"]] += 1
    check(
        shown,
        Counter((p, x["question"], x["answer"]) for p, b in books.items() for x in b["faq"]),
        "all displayed answers",
    )
    check(
        structured,
        Counter(
            (p, compact(q["name"]), compact(q["acceptedAnswer"]["text"]))
            for p, b in books.items()
            for s in b["seo"]["structuredData"]
            if s["@type"] == "FAQPage"
            for q in s["mainEntity"]
        ),
        "all structured answers",
    )
    for x in rows("price-mentions"):
        check(x["text"], books[x["path"]]["copy"].splitlines()[int(x["line"]) - 1], x["path"] + " price")
        counts["price_lines"] += 1
    for x in rows("reviews"):
        review = dict(quote=x["quote"], byline=x["byline"], stars=int(x["stars"]) if x["stars"] else "")
        check(review in books[x["path"]]["reviews"], True, x["path"] + " testimonial")
        counts["testimonials"] += 1
    for x in rows("articles"):
        b = books[x["path"]]
        article = next(t for t in b["seo"]["structuredData"] if t["@type"] == "Article")
        check(
            (x["headline"], json.loads(x["author"]), x["modified"], x["published"], x["image"]),
            (
                article["headline"],
                article["author"],
                article["dateModified"],
                article["datePublished"],
                article["image"],
            ),
            x["path"] + " article",
        )
        counts["article_rows"] += 1
    for x in rows("methods"):
        b = books[x["path"]]
        check(
            (x["price"], json.loads(x["specifications"]), json.loads(x["related"])),
            (b["price"], b["features"], b["methodCards"]),
            x["path"] + " method",
        )
        counts["methods"] += 1
    for x in rows("sectors"):
        b = books[x["path"]]
        check(
            (x["description"], json.loads(x["uses"]), json.loads(x["recommended"])),
            (b["overview"], b["features"], b["methodCards"]),
            x["path"] + " sector",
        )
        counts["sectors"] += 1
    for x in rows("provinces"):
        b = books[x["path"]]
        check(
            (json.loads(x["cities"]), json.loads(x["stats"])),
            (b["cities"], b["stats"]),
            x["path"] + " regional roster",
        )
        counts["regional_pages"] += 1
    for x in rows("services"):
        item = next(t for t in books[x["path"]]["seo"]["structuredData"] if t["@type"] == "Service")
        check(
            (x["name"], x["url"], x["image"], json.loads(x["offers"])),
            (item["name"], item.get("url", ""), item.get("image", ""), item.get("offers") or {}),
            x["path"] + " service",
        )
        counts["services"] += 1
    for x in rows("calculator"):
        check(
            dict(en=x["en"], fr=x["fr"], **json.loads(x["details"])),
            shared["calculator"][x["group"]][x["key"]],
            "calculator " + x["key"],
        )
        counts["calculator_rows"] += 1
    for x in rows("language-pairs"):
        if not partial:
            for path in (
                x["en"],
                x["fr"],
                *[p for k in ("en_aliases", "fr_aliases") for p in x[k].split(" | ") if p],
            ):
                alts = {
                    o["hreflang"]: o["href"].removeprefix(BASE) or "/" for o in books[path]["seo"]["alternates"]
                }
                check((alts["en-CA"], alts["fr-CA"]), (x["en"], x["fr"]), path + " language pair")
                counts["mapped_routes"] += 1
    if not partial:
        check(counts["mapped_routes"], counts["page"], "complete route pairing")
        route_set = [r["url"] for r in rows("migration")]
        check(len(set(route_set)), len(route_set), "duplicate migration rows")
        check({b["url"] for b in books.values()}.issubset(route_set), True, "migration URL coverage")
        counts["migration_rows"] = len(route_set)
    pages, resources = json.JSONDecoder().raw_decode(
        (docs / "lookup.html").read_text().split("const [allPages,files]=", 1)[1]
    )[0]
    check([(x[0], x[11]) for x in pages], [(p, b["copy"]) for p, b in books.items()], "catalogue full text")
    if not partial:
        originals = primary + browser + records("webp") + records("www") + records("probes")
        check(
            Counter((r["url"], r["path"], r["size"], r["status"], r["sha256"], r["mime"]) for r in originals),
            Counter((r[0], r[3], r[4], r[1], r[6], r[2]) for r in resources),
            "catalogue resources",
        )
    counts["catalogue_resources"] = len(resources)
    counts["catalogue_pages"] = len(pages)
    for table, n in json.loads((docs / "content-audit.json").read_text())["tables"].items():
        name = table.replace("_", "-")
        if n:
            check(sum(1 for _ in rows(name)), n, name + " count")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=ROOT)
    args = parser.parse_args()
    print(json.dumps({"result": "passed", "checks": verify(args.out)}, indent=2, sort_keys=True))
