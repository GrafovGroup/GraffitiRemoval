"""Cross-check paths from literal browser payloads independently of HTML link extraction."""

import re, json, html, collections
from pathlib import Path
from urllib.parse import urlsplit, urldefrag
from capture import ORIGIN, records

known = records()
signals = collections.defaultdict(set)
other = collections.Counter()
checked = collections.Counter()
for table in (known.values(), map(json.loads, open("archive/representations.jsonl"))):
    for d in table:
        if d["mime"] not in (
            "text/html",
            "text/css",
            "text/x-component",
            "application/javascript",
            "application/manifest+json",
        ):
            continue
        checked[d["mime"]] += 1
        s = Path(d["path"]).read_text().replace(r"\"", '"').replace(r"\/", "/").replace(r"\u0026", "&")
        for x in set(
            re.findall(r"""(?:["'`(])((?:https?://[a-zA-Z0-9.-]+)?/(?!/)[-a-zA-Z0-9_./~%?=&;+#]+)""", s)
        ):
            value = urldefrag(html.unescape(x))[0]
            if value.startswith(ORIGIN + "/"):
                value = value[len(ORIGIN) :]
            if value.startswith(("https:", "http:")):
                other[urlsplit(value).netloc] += 1
                continue
            if value.endswith("/"):
                value = value.rstrip("/") or "/"
            if ORIGIN + value not in known and not value.startswith(("/api/", "/_next/image?")):
                signals[value].add(d["path"])
print(checked)
print(other)
for k in sorted(signals):
    print(k, len(signals[k]), min(signals[k]))
