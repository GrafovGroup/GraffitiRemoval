#!/usr/bin/env python3
"""Exercise public page paths, query choices, redirects, errors, assets and resized images against a loopback build."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://graffitiremoval.ca"


def rows(name):
    return map(json.loads, (ROOT / "archive" / (name + ".jsonl")).read_text(encoding="utf8").splitlines())


def checks():
    photos = json.loads((ROOT / "recovery/media.json").read_text())

    def selected(row):
        if row["path"] in photos and not (ROOT / row["path"]).is_file():
            return hashlib.sha256((ROOT / photos[row["path"]]).read_bytes()).hexdigest()
        return row["sha256"]

    for archive in ("responses", "probes"):
        if archive == "probes" and not (ROOT / "archive/probes.jsonl").exists():
            continue
        for row in rows(archive):
            if not row["url"].startswith(BASE + "/"):
                continue  # Domain and scheme changes belong at the future hosting edge.
            path = row["url"][len(BASE) :]
            code = row["status"]
            if code in (301, 302, 307, 308):
                dest = row.get("location", row.get("redirect", "")).removeprefix(BASE)
                yield path, code, "redirect", dest
            elif code == 404 or row.get("kind") == "soft404":
                yield path, 404, "error_page", b"Page Not Found"
            elif row["mime"] == "text/html":
                expected = (
                    b'lang="fr-CA"'
                    if "lang=fr" in path or path == "/fr" or path.startswith("/fr/")
                    else b'lang="en-CA"'
                )
                yield path, code, "query" if "?" in path else "page", expected
            elif path.startswith("/_next/image?") or row["mime"] in (
                "application/javascript",
                "text/javascript",
            ):
                continue
            else:
                yield path.replace("/_next/static/", "/static/"), code, "asset", selected(row)
    for row in rows("representations"):
        if row["mode"] != "browser":
            continue
        q = parse_qs(urlsplit(row["url"]).query)
        ext = {"image/jpeg": ".jpg", "image/webp": ".webp", "image/png": ".png", "image/avif": ".avif"}[
            row["mime"]
        ]
        path = "/resized/" + q["w"][0] + q["url"][0].rsplit(".", 1)[0] + ext
        yield path, 200, "resized", selected(row)
    for file in ("interface.css", "interface.js"):
        yield "/" + file, 200, "client", hashlib.sha256((ROOT / "recovery" / file).read_bytes()).hexdigest()


def run(base):
    if not re.fullmatch(r"http://127\.0\.0\.1:\d+", base):
        raise SystemExit("Use http://127.0.0.1:PORT only.")
    port = urlsplit(base).port

    def check(item):
        path, status, kind, expected = item
        conn = HTTPConnection("127.0.0.1", port, timeout=25)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            body = response.read()
            if response.status != status:
                raise ValueError((path, response.status, status))
            if kind == "redirect":
                ok = response.getheader("Location") == expected
            elif kind in ("page", "query", "error_page"):
                ok = (
                    response.getheader("X-Robots-Tag") == "noindex, nofollow"
                    and expected in body
                    and b"form-action" in body
                    and b"app.wtf.ca" not in body
                )
            else:
                ok = hashlib.sha256(body).hexdigest() == expected
            if not ok:
                raise ValueError((path, status, kind))
            return kind
        finally:
            conn.close()

    with ThreadPoolExecutor(6) as pool:
        result = Counter(pool.map(check, checks()))
    print(json.dumps({"successful_GETs": sum(result.values()), **result}, indent=2, sort_keys=True))


if __name__ == "__main__":
    run(sys.argv[1].rstrip("/"))
