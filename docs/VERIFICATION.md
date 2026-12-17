# Recovery evidence and repeatable checks

The original network readings, HTML, scripts and measurements are separate from the reconstruction. The [recovery procedure](RESTORE.md) works from a clean clone or extracted ZIP. This report describes the captured baseline. The post-publication receipt with the tested commit, outer ZIP checksum and independent clean-build results accompanies the private recovery copy outside the immutable archive.

## Independent reads

| Evidence | Result |
| --- | --- |
| [Primary ledger](../archive/responses.jsonl) and [second pass](../archive/recheck.csv) | 5,816 requests, including redirects, error bodies and assets. All repeated status codes, Location values and SHA-256 digests matched. The second client used HTTPX independently of Requests. |
| [Trailing slashes](../archive/probes.jsonl) and [repeat checks](../archive/probe-check.csv) | All 4,219 additional slash responses repeated exactly. With 13 in the primary capture, all 4,232 non-root successful paths have a verified 308 to the retained address. |
| [Third read with curl](../archive/third-read.csv) | All 5,616 HTTP 200 responses on the HTTPS apex matched independently, including the known soft errors. |
| [Host comparison](../archive/www.jsonl) | 5,677 successful host comparisons. The counts cover working pages, quote states, assets, renditions and HTTPS apex redirects with equivalent www addresses. |
| [Browser negotiation](../archive/representations.jsonl) and [repeat](../archive/representations-recheck.jsonl) | All 1,215 AVIF digests matched. All 4,256 Flight replies changed only a pair of per-response React keys. Both bodies are retained. |
| [WebP negotiation](../archive/webp.jsonl) and [repeat](../archive/webp-recheck.jsonl) | All 1,215 WebP bodies and content types matched. |
| [Response audit](response-verification.txt) | The verifier reconciled 15,700 unique URLs, 4,233 paths and 4,256 replays against the stored ledgers. |

The [verifier](../tools/verify.py) requires exactly two matching 21-character key stems in the expected serialized component positions, one followed by a v and the other by an m. It compares every other byte after removing only those stems. It does not mask content, dates, pricing or metadata generally. The first payloads remain intact in the [Flight tree](../archive/flight/). Differences are preserved by digest in [changes](../archive/changes/).

## HTML, business data and public behavior

- [Extraction](content-audit.json) and [independent parser](content-verification.json) agree on the original content and structured records. The 4,256 responses include 39,444 headings, 10,597 JSON-LD blocks, 960 table rows, 6,230 schema questions and 10,104 visible question and answer occurrences. Counts include reused content. [Catalogue checks](lookup-check.json) exercised accented text, language and index filters, aliases, calculator states, assets, empty results and reset at three widths without network access.
- [Chrome replay](../archive/replayed/summary.json) ran the original browser code from captured responses under an isolated hostname. All 4,256 documents hydrated with no unrecorded links, missing local requests or page errors. The replay prevented external scripts, map loads, tracking and framework network calls. [Comparison by path](dom-comparison.csv) found no changes in the normalized text, heading sequence, document language, title, metadata, parsed schemas or non-switch links on the 4,233 base pages. Blank `changed` means all fields matched. The text comparison removes whitespace, zero-width spaces and soft hyphens and excludes script, template and hidden nodes. It is paired with structural and visual tests.
- [Full](static-check.json) and [public](public-check.json) static checks cover 608,944 elements, 114,912 metadata tags, 279,194 internal anchors, 4,256 fragment checks, 8,473 responsive references, 140 menu entries and 10,597 schemas, including query cases. Correcting the translated target changes 8,508 desktop and mobile language links over these views. The public build substitutes 32 files as documented in [media coverage](MEDIA.md).
- [Edit propagation](edit-check.txt) exercised an isolated copy. A shared shell change propagated to all 4,235 HTML documents, a city component to 40, a method component to 100 and a localized title, heading or schema change to its own page. Menu, localized navigation, calculator, quote and CSS edits were also verified.
- [Behavior comparisons](controls.json) include 41 checks against the isolated original. The two estimators matched at 5,760 input combinations each. Quote choices and transfers, menus, FAQ states and responsive controls were exercised. [Form tests](forms-test.json) checked 12 invalid and ten valid local states with synthetic data, plus mobile navigation and storage. No test submitted to production or proved delivery. See the [observed backend contract](../recovery/FORMS.md).
- [Loopback HTTP](http.json) checked 9,993 local GETs. This includes 4,233 pages, 23 query views, 4,308 redirects, 109 error cases, 103 source assets retained by the build, 1,215 resized files and two replacement interface files. Hashes are checked on returned assets. Original framework chunks are in the archive only. Domain and protocol redirects require configuration at a future host.

## Screens and browser checks

| Test | Coverage | Finding |
| --- | --- | --- |
| [Chrome at 1440 × 960 and 390 × 844](desktop-mobile.json) | 8,512 navigations with 20,100 FAQ checks | Zero problem visits. Every known page and quote state was opened at both sizes. |
| [WebKit 26.4 at 1440 × 960 and 390 × 844](webkit.json) | 8,512 navigations, 558,388 internal link placements, 20,100 answer checks, 1,538 image decodes and 1,392 menu interactions | Zero failures, retries or external attempts. Also exercised the calculators, contact presets and blur validation with no submission. |
| [Additional widths](breakpoints.json) | [348 URLs](screen-sample.txt) at widths 320, 768, 1024 and 1280, giving 1,392 checks | Zero problem visits. Includes narrow screens, tablets and desktop navigation. |
| [Design comparison](../recovery/reference/verification/summary.json) | 822 original screenshots matched to offline renders, 49 layout groups and 204 breakpoint measurements | Identical dimensions on all comparisons. Shared component geometry and measured styles matched on all 724 successful full pages. All 98 state or error cases retained scroll position. |
| [Full gallery](gallery-test.json) and [public edition](github-gallery-test.json) | All 822 references, corresponding DOM links and 220 replacement JPEGs, with eight offline browser views per edition | Original and replacement dimensions and SHA-256 verified. The private gallery prefers originals. |

The median proportion of pixels with a channel difference over 10 on a 0 to 255 scale was 0.00190%. The maximum was 0.39950%. Forty-three JPEG pairs were byte-identical. Motion timing, antialiasing, offline integrations and local controls can affect individual pixels. Map tiles and analytics were blocked during capture. All 12 observed header overhangs at the recorded breakpoints were absent in the local version. See the [design guide](../recovery/reference/README.md) and [differences](../recovery/README.md).

The browser harness used fresh contexts with service workers blocked, a loopback-only proxy exception and interception. It checked script and console errors, HTTP failures, external attempts, images and fonts, headings, overflow, locale and language controls, fragment targets, local links, accordion behavior and preset values. These tests emulate device sizes and do not certify every physical device, browser release or assistive technology.

## Repeat offline

First follow [Restore](RESTORE.md) to generate a clean project and keep its loopback preview running. Python 3.9 or newer is sufficient for the builder, static checker, HTTP route checker, checksum verifier and independent content comparison. For optional browser and format audits use the [audit environment](../tools/requirements-audit.txt) with a compatible Google Chrome installation and a local Playwright WebKit browser. Create a virtual environment outside the evidence tree. Install packages in advance if you will be offline. Use a second terminal in the repository root.

```sh
D=$(mktemp -d)
python3 tools/verify.py --export editable/dist
python3 recovery/check.py editable/dist
python3 tools/test_routes.py http://127.0.0.1:8797
python3 tools/content_check.py
python3 recovery/test_edit.py editable
python3 tools/content_browser.py
python3 tools/webkit.py --out "$D/webkit.json"
python3 tools/gallery_check.py
python3 tools/compare_dom.py archive/replayed editable/dist "$D/dom.csv"
python3 recovery/exercise.py editable/dist
python3 tools/controls.py editable/dist "$D/controls.json"
python3 tools/browser.py http://127.0.0.1:8797 editable/dist "$D/pages.json"
python3 tools/browser.py http://127.0.0.1:8797 editable/dist "$D/widths.json" --sample docs/screen-sample.txt --sizes 320x720,768x1024,1024x768,1280x900
```

The [original image inventory](images.csv) and live screenshot comparison tools require all 312 local-only files. Run regenerators that write into the capture tree only in a disposable copy. Do not run the acquisition scripts against a new production host as part of restoration. Only the capture stage needs the original network service.

## Independent recovery standard

1. Verify the exact external GitHub ref, clone it into a new empty directory and compare the commit, tree and tracked files with the reviewed snapshot. Verify [SHA256SUMS](../SHA256SUMS) inside the clone. The list covers every tracked file except itself.
2. Verify the separate SHA-256 of the ZIP, extract to a different new directory and check its complete `PACKAGE-SHA256.txt`. Verify the supplied ready-to-edit tree, private files and included export. Use only the restored repository to produce another independent project.
3. Build both clean copies into unused output locations, ignoring the prebuilt export. Compare every relative path and SHA-256 with the appropriate [full](export.sha256) or [public](github-export.sha256) baseline. Compare the copies to each other. The only expected output differences are the 32 identified photo files. Restore the local originals in a separate clone copy and compare it with the full export.
4. Run the static, HTTP, desktop, mobile, extra width and interaction checks on each independently built project. Record outcomes after publication in a separate local receipt. Keep all credentials, infrastructure notes, private photography and recovery media out of the public repository.
