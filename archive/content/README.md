# Working with the saved content

Open [the search catalogue](../../docs/lookup.html) from disk. It works with the network disconnected. Search the English or French page text, quote scenarios or saved HTTP responses. Try `sablage montreal`, choose French and filter to **Self canonical** to exclude alternate spellings. Open a result's **Read saved text** panel to see its copy and any additional structured answers. The links to the working site use [the local preview](../../docs/RESTORE.md) on port 8797. Direct JSON and Markdown links use files from this repository. Avoid opening raw page responses with network access because their original scripts are intact.

**This is an editorial export of the capture.** It contains 60 JSON files and 119 Markdown documents, plus 26 CSV inventories in [docs](../../docs/). For changes to the rendered website, work in the separate [editable project](../../recovery/README.md). Editing an inventory record by itself does not update that project. Keep the original capture and baseline checksums intact.

## Locate a record by path

[page-index.json](page-index.json) maps 4,233 routes and 23 quote queries to a relative file, zero-based array index, original response, canonical and language counterpart. These routes include aliases. Use [the pairing table](../../docs/language-pairs.csv) to select one preferred path per language. An example from the repository root follows.

```sh
python3 - <<'PY'
import json
from pathlib import Path
root = Path("archive/content")
idx = json.loads((root / "page-index.json").read_text())
entry = idx["/fr/toronto"]
city = json.loads((root / entry["file"]).read_text())[entry["index"]]
print(city["url"], entry["counterpart"])
print(city["city"]["bylaw"], city["city"]["deadline"])
print(city["copy"])
PY
```

The [English](en/) and [French](fr/) folders contain chapters for core pages, methods, sectors, provincial and territorial pages, cities, keyword guides, articles and quote scenarios. Jump directly to [English city data](en/cities.json), [French city data](fr/cities.json), [English company copy](en/about/about.md), [French company copy](fr/about/a-propos.md), [English policies](en/legal/) and [French policies](fr/legal/). The local chapters use the corresponding English method or sector identifier in both languages. Every record has its own original path. Subdirectories contain Markdown for the guides, methods, sectors, province and territory pages, company page, legal pages and articles. Markdown links use the local preview on port 8797. Each file starts with the source address and preserves reading order, headings, lists and tables. It can include repeated mobile or desktop labels and links pointing at aliases.

| Record | Contents |
| --- | --- |
| `copy`, `fallback`, `components` | Main HTML text with normalized whitespace, heading and list markers. Includes hidden and initially collapsed answers. The separately recorded loading label, skip link, header and footer complete the body. Resolve component IDs through `components` in [shared.json](shared.json). |
| `navMenu`, `switch`, `links` | Dropdown menu ID in `shared.json`, original language switch and page links. Shared navigation also appears in the component records. Path relationships and observations are in [internal-links.csv](../../docs/internal-links.csv), [menu.csv](../../docs/menu.csv) and [link-issues.csv](../../docs/link-issues.csv). |
| `seo` | Language, title, ordered meta attributes, canonical, alternates, ordinary and ARIA headings, speakable text and parsed JSON-LD. The original HTML preserves exact tag spelling and source order. |
| `media`, `controls` | Original image path, delivered image URL, responsive source sets, sizes, alt, embedded map URLs and control attributes, including labels, placeholders, validation hints, options and initial selections. See [media placements](../../docs/media-placements.csv). |
| `faq`, `tables`, `reviews` | Questions and answers from the HTML, component answer HTML where supplied, and article Q&A. Structured questions are separately in `seo.structuredData`. Tables preserve accessibility labels for graphical scores. Testimonials include attribution and any displayed stars. |
| `city`, `stats`, `cities`, `localFacts`, `cityPath`, `guide` | City details, regional totals and city rosters, local conditions, and links back to the city and national service. Values retain published units and wording, including untranslated text and approximations. |
| `price`, `overview`, `features`, `methodCards`, `takeaways` | Method prices, descriptions, specifications, sector use cases, local inclusions, recommendations, and key points. These fields depend on the template. |
| `parameters`, `selectedInHTML`, `prompt` | Quote request parameters, original selected options and matching helper text from client code. The browser reads the parameters after hydration. No real leads were created. |

## Editorial and business inventories

| Material | Records |
| --- | --- |
| Identity and inquiry data | [Organization, AI guide and robots](business.json) · [Published phone and email links](../../docs/contacts.csv) · [Form requirements](../../recovery/FORMS.md) · [Quote cases](../../docs/query-content.csv) |
| Browser data | [Shared configuration](shared.json) contains the public route dictionary, keywords, brand values, hours, client menus, contact choices, conditional prompts, form feedback, calculator labels and rate formula. The captured script references point back to the original bundles. |
| Services and sectors | [10 methods](../../docs/methods.csv) · [10 sectors](../../docs/sectors.csv) · [City and service routes](../../docs/local-services.csv) · [Service schema](../../docs/services.csv) |
| City and region data | [50 cities](../../docs/cities.csv) · [10 provinces and Yukon](../../docs/provinces.csv) |
| Pricing | [6 calculator methods, 8 surfaces and 10 regional factors](../../docs/calculator.csv) · [Dollar mentions by line](../../docs/price-mentions.csv) · [Tables](../../docs/tables.csv) |
| Articles and landing pages | [Five articles per language and their aliases](../../docs/articles.csv) · [18 bilingual keyword targets](../../docs/keywords.csv) · [Topic summaries](../../docs/topics.csv) |
| Questions and trust signals | [FAQ comparisons](../../docs/questions.csv) · [Testimonials](../../docs/reviews.csv) · [Speakable selector matches](../../docs/speakable.csv) · [Schema URLs](../../docs/schema-links.csv) |
| Search visibility | [Page inventory](../../docs/pages.csv) · [Sitemap and modification dates](sitemap.json) · [Secondary paths](../../docs/aliases.csv) · [Migration worksheet](../../docs/migration.csv) · [Search and answer audit](../../docs/SEO-AEO.md) |

Paths in CSV files start at `https://graffitiremoval.ca` unless a different host is explicit. Import as UTF-8 text to preserve phone numbers, dates and dollar values. Tables use zero-based table and row numbers. The price file uses one-based line numbers in the main `copy` field. Editorial counts include all captured spellings unless restricted to primary URLs. Service descriptions, costs, reviews, bylaw claims and response promises are records of the site's statements. Verify them before reuse.

## Independent checks and regeneration

From the repository root, run `python3 tools/content_check.py` with Python 3.9 or newer. This standard-library checker reads the raw HTML with a different parser and compares the stored body text, ordered links, metadata, headings, structured data, media, controls and tables. The body-text comparison removes whitespace and the Markdown markers `#` and `-`. The checker also compares menu and FAQ data with separately retrieved server-component responses, reconciles CSV inventories, and checks the catalogue against the manifests.

To reproduce the generation and UI checks with the optional audit environment, use the following commands. Generation used lxml 6.2.1 and Pillow 11.3.0. The UI check uses Playwright and Chrome. All reads are local.

```sh
python3 tools/content.py --check
python3 tools/content_browser.py
```

Use `python3 tools/content.py --out /path/to/empty-folder` for a separate export. Run `python3 tools/content_check.py /path/to/empty-folder` to verify it. Guidance files are maintained separately. See [extraction totals](../../docs/content-audit.json), [independent verification](../../docs/content-verification.json) and [browser checks](../../docs/lookup-check.json).
