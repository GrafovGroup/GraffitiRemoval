"""Save only the referenced script bodies privately. Do not execute or send events."""

import requests, httpx, json, datetime, hashlib
from pathlib import Path

out = Path("private/third-party")
out.mkdir(parents=True, exist_ok=True)
rows = []
for tail in ["hm.js?p=graffitiremoval", "xp.js", "hm-record.js"]:
    url = "https://app.wtf.ca/" + tail
    for label, req in [("initial", requests.get), ("check", httpx.get)]:
        r = req(
            url,
            timeout=25,
            **({"allow_redirects": False} if label == "initial" else {"follow_redirects": False}),
        )
        p = out / (label + "-" + tail.split("?")[0] + ".txt")
        if p.exists():
            assert p.read_bytes() == r.content
        else:
            p.write_bytes(r.content)
        rows.append(
            dict(
                url=url,
                retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                status=r.status_code,
                mime=r.headers.get("content-type"),
                sha256=hashlib.sha256(r.content).hexdigest(),
                size=len(r.content),
                path=str(p),
            )
        )
print(json.dumps(rows, indent=2))
