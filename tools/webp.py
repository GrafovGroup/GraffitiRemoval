"""Separately request the WebP fallback for browsers without AVIF, twice."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, httpx, sys, datetime, time, hashlib
from capture import records, write
from recheck import fetch, HEADERS

A = Path("archive")
headers = {"Accept": "image/webp,image/apng,image/*,*/*;q=0.8"}


def save(d, client):
    r = fetch(d["url"], client, {**HEADERS, **headers}, delay=0.21)
    mime = r.headers["content-type"].split(";")[0]
    assert r.status_code == 200 and mime.startswith("image/"), (d["url"], r.status_code, mime)
    blob = r.content
    h = hashlib.sha256(blob).hexdigest()
    p = (
        Path(d["path"])
        if h == d["sha256"]
        else (
            A / "changes" / (h + ".body")
            if "request" in d
            else A / "webp" / Path(d["path"]).with_suffix("." + mime.split("/")[1]).name
        )
    )
    write(p, blob)
    row = dict(
        url=d["url"],
        mode="webp",
        request=headers,
        status=r.status_code,
        path=str(p),
        mime=mime,
        sha256=h,
        size=len(blob),
        retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    )
    if "request" in d:
        row["match"] = h == d["sha256"]
    return row


if __name__ == "__main__":
    with httpx.Client(http2=True, timeout=40) as client, ThreadPoolExecutor(3) as pool:
        while True:
            seen = {}
            for step in ("webp", "webp-recheck"):
                p = A / (step + ".jsonl")
                done = {r["url"]: r for r in map(json.loads, p.open())} if p.exists() else {}
                entries = (
                    {k: d for k, d in records().items() if d["kind"] == "variant"} if step == "webp" else seen
                )
                todo = [d for k, d in entries.items() if k not in done]
                if todo:
                    print(step, len(todo), flush=True)
                    with p.open("a") as f:
                        for r in pool.map(lambda d: save(d, client), todo):
                            f.write(json.dumps(r, sort_keys=True) + "\n")
                            f.flush()
                            done[r["url"]] = r
                seen = done
            if "--follow" not in sys.argv or Path(".work/finished").exists():
                if set(seen) == {k for k, d in records().items() if d["kind"] == "variant"}:
                    break
            time.sleep(10)
