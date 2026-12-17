#!/usr/bin/env python3
"""Verify offline with Python 3.9+. Reject missing, corrupt and unaccounted-for response bodies."""

from pathlib import Path
import csv, hashlib, json, re, sys
from urllib.parse import urljoin, urlsplit
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://graffitiremoval.ca"


def check(test, *msg):
    if not test:
        raise ValueError(msg)


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest(folder, path, strict=False):
    files = {}
    for line in path.read_text(encoding="utf8").splitlines():
        val, rel = line.split("  ", 1)
        check(rel not in files and not Path(rel).is_absolute() and ".." not in Path(rel).parts, rel)
        p = folder / rel
        check(
            not p.is_symlink() and p.resolve().is_relative_to(folder.resolve()) and digest(p) == val,
            "checksum",
            rel,
        )
        files[rel] = val
    if strict:
        check(
            set(files) == {str(f.relative_to(folder)) for f in folder.rglob("*") if f.is_file()},
            "file inventory",
            folder,
        )
    print("Verified", len(files), "files in", path.name)
    return files


def mapping(name):
    with (ROOT / "archive" / name).open(encoding="utf8") as f:
        items = list(csv.DictReader(f)) if name.endswith(".csv") else list(map(json.loads, f))
    result = {r["url"]: r for r in items}
    check(len(result) == len(items), "duplicates", name)
    return result


mask = re.compile(rb'(\["\$","(?:\$L[a-f0-9]+|div)",")([\w-]{21})([vm]")')


def stable(d):
    b = (ROOT / d["path"]).read_bytes()
    keys = mask.findall(b)
    check(
        len(keys) == 2 and keys[0][1] == keys[1][1] and [m[2] for m in keys] == [b'v"', b'm"'],
        "component keys",
        d["url"],
    )
    return mask.sub(rb"\1\3", b)


def verify():
    manifest = verify_manifest(ROOT, ROOT / "SHA256SUMS") if "--capture-only" not in sys.argv else {}

    optional = {
        name: value
        for value, name in (
            line.split("  ", 1) for line in (ROOT / "docs/local-only.sha256").read_text().splitlines()
        )
    }
    alt = json.loads((ROOT / "recovery/media.json").read_text())
    check(set(alt) <= set(optional), "Incomplete photo inventory")
    present = {key for key in optional if (ROOT / key).is_file()}
    check(
        len(present) in (0, len(optional)),
        "Partial local media bundle. Restore all original media or start with a clean clone.",
    )
    for name in present:
        check(digest(ROOT / name) == optional[name], "Local-only original", name)
    if present:
        print(
            "Full edition, verified",
            len(optional),
            "additional originals including protected visual references",
        )
    else:
        print(
            "Public edition. The local-only inventory identifies",
            len(optional),
            "intentionally absent originals.",
        )
        for name, fallback in alt.items():
            check((ROOT / fallback).is_file(), "Missing substitute", fallback)

    def body(d):
        if d["path"] in optional:
            check(optional[d["path"]] == d["sha256"], "private body identity", d["path"])
            return
        p = ROOT / d["path"]
        check(
            p.stat().st_size == d["size"] and (manifest[d["path"]] if manifest else digest(p)) == d["sha256"],
            "body",
            d["path"],
        )

    raw = mapping("responses.jsonl")
    rerun = mapping("recheck.csv")
    slash = mapping("probes.jsonl")
    tests = mapping("probe-check.csv")
    for first, second in [(raw, rerun), (slash, tests)]:
        check(first.keys() == second.keys(), "repeat coverage")
        for u, d in first.items():
            body(d)
            r = second[u]
            check(
                d["status"] == int(r["status"])
                and d["sha256"] == r["sha256"]
                and d["headers"].get("location", "") == r["location"]
                and r["match"] == "1",
                "second read",
                u,
            )
    pages = {u for u, d in raw.items() if d["kind"] == "page"}
    allurls = raw | slash
    for url in pages - {ORIGIN + "/"}:
        d = allurls[url + "/"]
        check(d["status"] == 308 and urljoin(url + "/", d["location"]) == url, "slash redirect", url)
    print("Matched", len(raw), "original responses and", len(slash), "additional redirects on second read")
    third = mapping("third-read.csv")
    check(
        set(third) == {u for u, d in raw.items() if u.startswith(ORIGIN + "/") and d["status"] == 200},
        "third read coverage",
    )
    for u, d in third.items():
        check(
            int(d["status"]) == 200 and d["sha256"] == raw[u]["sha256"] and d["match"] == "1", "third read", u
        )
    www = mapping("www.jsonl")
    check(
        set(www)
        == {
            u.replace("https://", "https://www.", 1)
            for u, d in raw.items()
            if u.startswith(ORIGIN + "/") and d["kind"] in ("page", "query", "asset", "redirect", "variant")
        },
        "www coverage",
    )
    for u, r in www.items():
        body(r)
        original = raw[r["apex"]]
        check(r["match"] and original["sha256"] == r["sha256"] and r["status"] == original["status"], "www", u)
    print("Matched", len(third), "third reads and", len(www), "host comparisons")
    variants = {u for u, d in raw.items() if d["kind"] == "variant"}
    query = {u for u, d in raw.items() if d["kind"] == "query"}
    for name in ("representations", "webp"):
        first = mapping(name + ".jsonl")
        second = mapping(name + "-recheck.jsonl")
        check(first.keys() == second.keys(), "repeat representations")
        counts = Counter()
        for u, d in first.items():
            r = second[u]
            body(d)
            body(r)
            check(
                d["status"] == r["status"] == 200 and d["mime"] == r["mime"] and d["request"] == r["request"],
                "type",
                u,
            )
            if r["sha256"] != d["sha256"]:
                check(d["mode"] == "flight" and stable(d) == stable(r), "changed content", u)
                counts["only paired framework keys changed"] += 1
            else:
                counts["byte identical"] += 1
        check({u for u, d in first.items() if d["mode"] != "flight"} == variants, "variant coverage")
        if name == "representations":
            check({u for u, d in first.items() if d["mode"] == "flight"} == pages | query, "component coverage")
        print(name, dict(counts))
    with (ROOT / "docs/pages.csv").open(encoding="utf-8-sig") as f:
        catalog = list(csv.DictReader(f))
    check({urlsplit(u).path for u in pages} == {d["path"] for d in catalog}, "page inventory")
    with (ROOT / "docs/url-map.csv").open(encoding="utf-8-sig") as f:
        inventory = list(csv.DictReader(f))
    check(set(allurls) | set(www) == {r["url"] for r in inventory}, "URL inventory")
    with (ROOT / "archive/replayed/manifest.csv").open() as f:
        dom = list(csv.DictReader(f))
    check({d["url"] for d in dom} == pages | query, "replay coverage")
    for d in dom:
        p = ROOT / "archive/replayed" / d["file"]
        check(
            digest(p) == d["html_sha256"] == d["sha256"] and p.stat().st_size == int(d["bytes"]),
            "render",
            d["url"],
        )
    print("Reconciled", len(inventory), "URLs,", len(catalog), "pages and", len(dom), "DOM replays")
    for report in ("desktop-mobile", "breakpoints"):
        summary = json.loads((ROOT / ("docs/" + report + ".json")).read_text())["summary"]
        check(not summary["problems"], "browser issues", report)
        if report == "desktop-mobile":
            check(summary["tests"] == 2 * len(dom), "screen coverage")
    other = json.loads((ROOT / "docs/webkit.json").read_text())["summary"]
    check(
        other["tests"] == len(dom) * 2 and not other["problems"] and not other["external_attempts"],
        "WebKit audit",
    )
    if "--export" in sys.argv:
        verify_manifest(
            Path(sys.argv[sys.argv.index("--export") + 1]),
            ROOT / ("docs/export.sha256" if present else "docs/github-export.sha256"),
            True,
        )


if __name__ == "__main__":
    verify()
