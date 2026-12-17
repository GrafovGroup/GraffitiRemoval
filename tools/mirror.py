"""Use the www virtual host for a separate curl comparison. Keep divergent bytes, reference matching originals."""

from pathlib import Path
from urllib.parse import urlsplit, urljoin
from concurrent.futures import ThreadPoolExecutor
import json, hashlib, subprocess, time, datetime, threading, tempfile, sys

out = Path("archive/www.jsonl")
lock = threading.Lock()
last = 0


def check(d):
    global last
    parsed = urlsplit(d["url"])
    assert (
        parsed.scheme == "https"
        and parsed.hostname == "graffitiremoval.ca"
        and not parsed.path.startswith(("/api", "/admin", "/login", "/auth"))
    )
    u = d["url"].replace("https://", "https://www.", 1)
    with lock:
        time.sleep(max(0, last + 0.195 - time.monotonic()))
        last = time.monotonic()
    with tempfile.NamedTemporaryFile() as head:
        data = subprocess.check_output(
            [
                "curl",
                "-q",
                "-sS",
                "--compressed",
                "--max-time",
                "40",
                "--retry",
                "3",
                "--retry-delay",
                "5",
                "-D",
                head.name,
                "-w",
                "%{http_code}",
                u,
            ]
        )
        hdr = {}
        for line in Path(head.name).read_text().splitlines():
            key, _, v = line.partition(":")
            if key.lower() in (
                "location",
                "content-type",
                "cache-control",
                "vary",
                "etag",
                "last-modified",
                "content-encoding",
                "link",
                "x-robots-tag",
            ):
                hdr[key.lower()] = v.strip()
    code = int(data[-3:])
    body = data[:-3]
    digest = hashlib.sha256(body).hexdigest()
    loc = urljoin(u, hdr["location"]) if "location" in hdr else ""
    ok = code == d["status"] and digest == d["sha256"]
    path = d["path"]
    if not ok:
        file = Path("archive/observations/www") / (digest + ".body")
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(body)
        path = file.as_posix()
    return dict(
        url=u,
        apex=d["url"],
        status=code,
        sha256=digest,
        size=len(body),
        path=path,
        headers=hdr,
        mime=hdr.get("content-type", "").split(";")[0],
        location=loc,
        language=d.get("language", ""),
        retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        match=ok,
    )


def main():
    seen = {d["url"] for d in map(json.loads, out.open())} if out.exists() else set()
    with out.open("a") as f, ThreadPoolExecutor(3) as pool:
        while True:
            allrows = list(map(json.loads, open("archive/responses.jsonl")))
            rows = [
                d
                for d in allrows
                if d["kind"] in ("page", "query", "asset", "redirect", "variant")
                and d["url"].startswith("https://graffitiremoval.ca/")
                and d["url"].replace("https://", "https://www.", 1) not in seen
            ]
            if not rows:
                if "--follow" in sys.argv and not Path(".work/finished").exists():
                    time.sleep(5)
                    continue
                return
            rows.sort(key=lambda d: (d["kind"] == "variant", d["url"]))
            print(len(rows), "host comparisons", flush=True)
            for r in pool.map(check, rows):
                seen.add(r["url"])
                if len(seen) % 100 == 0 or not r["match"]:
                    print(len(seen), r["url"], r["match"], flush=True)
                f.write(json.dumps(r, sort_keys=True) + "\n")
                f.flush()


if __name__ == "__main__":
    main()
