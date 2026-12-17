# Independent reconstruction of GraffitiRemoval.ca

This kit recovers the English and French public interface from the saved HTTP responses. It includes page-level editing, reusable localized content, responsive images, both cost estimators, interactive controls and a local preview. The [visual gallery](reference/index.html) records the original presentation. The [quote and integration guide](FORMS.md) distinguishes visible behavior from services that require replacement.

**Use the reconstruction for editing and testing. Keep the original responses unchanged.** Pages in the original archive still contain browser code that can contact outside services. Do not use the archive itself as a preview server.

## Build without the old host

Run these commands at the repository root with Python 3.9 or newer. The generated project and static output directories must be new. No package manager, downloaded runtime assets or remote request is needed.

```sh
python3 recovery/rebuild.py editable
python3 editable/project.py build
python3 recovery/check.py editable/dist
python3 editable/project.py serve
```

Open [English](http://127.0.0.1:8797/), [French](http://127.0.0.1:8797/fr), [Toronto pressure washing](http://127.0.0.1:8797/toronto/pressure-washing), [the French cost guide](http://127.0.0.1:8797/fr/cout-enlevement-graffiti) or [the emergency preset](http://127.0.0.1:8797/contact?jobType=emergency-removal). Ctrl+C stops the preview. Another project name works if `editable` already exists.

The generated folder contains all the necessary editable sources. Once created, it runs without this repository. See the [editing guide](PROJECT.md.in), copied into that folder as `README.md`. Use `python3 editable/project.py preview` to build into a temporary directory after each round of edits. A new permanent output takes an explicit folder, for example `python3 editable/project.py build release-02`.

### Photo availability

The complete local recovery copy includes the original paint-roller and heritage-stone photographs. If a distribution omits those two photo families, the generator prints a notice and uses existing captures of a before-and-after commercial wall and a brick building. The [substitution map](media.json) covers the two source JPEGs and 90 renditions. Each alternate has the original file's pixel width and format. Its subject, height or crop can differ. No image service is contacted.

The static build uses two source JPEGs and 30 AVIF renditions from those families, so at most 32 output files change. Paths, page content and historical alt text remain the same. Review the photos and alt text before relaunch. The original HTTP inventories retain the original digests. The checker reports substitution counts when applicable and verifies the selected replacements against their own captured digests.

For the original visual appearance, use the full local package or restore the omitted bodies at the paths on the left of the map from the matching private archive. Regenerate into a fresh folder. The original files take precedence individually. Confirm permission before redistributing photos.

## What the generator recovers

| Scope | Result |
| --- | --- |
| Page paths | 4,233 folders in the static site, 2,114 English and 2,119 French. Alternate spellings are retained independently, including the French article aliases with different related-article content. |
| Contact query states | 23 [observed examples](../archive/seeds/quote.txt) served by the same two localized contact routes. The project also supports other estimator combinations using the same browser rules. |
| Source structure | Each page has `head.html`, `body.html`, `page.json` and `schema.json`. Structured entries are emitted in their original order and position. |
| Shared editing | 456 HTML files under `templates/`, comprising one layout, ten localized global components, 403 city components and 42 method or sector components. A further two JSON files contain English and French menu data. |
| Media and discovery | 86 original images and icons, 1,215 browser image renditions, 11 WOFF2 files, two CSS bundles, web manifest, sitemap, robots file and LLM context file. The preserved archive separately retains other negotiated image formats. |
| Interactions | Three quote forms, a cost calculator on each language's cost guide, contact presets, fixed header, mobile menu, three dropdowns per language, mobile call and quote strip and 10,050 accordion questions across 4,004 page paths. |
| Navigation | 89 explicit same-origin redirect rules, a general no-trailing-slash rule for valid page directories and separate error documents for English and French request paths. |

Counts for page content exclude repeated query views and the two error documents. On the 4,233 successful paths, the export contains 10,551 JSON-LD blocks, 746 image elements, 158 tables and 278,205 internal anchor occurrences, including the skip links and both header layouts.

## How it works

[rebuild.py](rebuild.py) reads the response manifest and saved browser representations. It extracts completed React streaming fragments from the saved HTML, retains the actual headings, copy, articles, inline SVGs, FAQ answers, forms, links and metadata, and discards runtime scaffolding and loading placeholders. It parses the original menu data and the public missing-page component from the embedded Flight stream without executing it. It copies the compiled styles and fonts into a local directory tree, maps optimizer URLs to local renditions, and generates reusable sections. Distinct versions of otherwise similar sections have separate files so local editorial differences survive.

[project.py](project.py) in the working copy assembles HTML and local assets. The static export uses route folders with an `index.html` in each folder. The supplied loopback server maps extensionless paths to their files internally. It carries queries through redirects, prevents directory listings, serves real 404 responses, declines POST requests, and sends an HTTP noindex header for preview safety. A production server must implement the same route mapping and redirect rules on its own. Domain and scheme redirects, DNS, email, TLS and CDN behavior belong to the future host.

[interface.js](interface.js) replaces the client runtime. A 40-pixel scroll threshold changes the header. The phone and quote strip appears after 500 pixels on small screens. The menu supports hover, button and keyboard input. As on the captured site, the desktop city dropdown shows up to eight links per province, 38 total. The JSON retains all 50 cities. FAQ sections start with the first entry open and allow one or zero open answers. The build includes local client-side form validation, conditional prompts and calculator-to-quote transfers. No standalone public search or filter interface was identified.

## Differences to retain or revisit

- The relaunch source is a static reconstruction. Server components, Next.js prefetch behavior, framework navigation, the image optimizer, the original developer's files and any unpublished records are unavailable. Navigation loads local HTML documents. The generated styles retain the original CSS. Use current browsers that support AVIF.
- The two language controls originally lead to the opposite homepage. Both now follow the translated hreflang target, including from secondary spellings. Switching on a contact preset opens the translated form without its query or any entered information. The original metadata, including differing indexing instructions on aliases, is preserved for review.
- The desktop header uses slightly tighter gaps at 1,024–1,104 pixels with a default 16-pixel root. This keeps the quote action on screen. Narrow screens up to 368 pixels permit long headings to wrap, break long words in article lists and tighten city-link padding. Hidden mobile and accordion content is inert for keyboard access. [interface.css](interface.css) contains these small layout changes.
- The three Toronto and 22 regional Google Maps frames become local, labeled placeholders at the same height. No map imagery, directions or interactive map service is included. External attribution, heatmaps, session replay and experiments are off. The preview preserves the captured base content without any remotely assigned experiment variations.
- A successful validation in the preview explicitly reports that nothing was sent or saved. No credentials, lead processing, inbox access or production success are implied. Phone and email links remain real user-activated actions.
- Stored 404 and soft-404 captures remain in the original archive. Unknown addresses in the preview receive an HTTP 404 with the captured English fallback, including on French request paths. This corrects the original soft-404 status for those misses. The exported error view has a usable skip target.

## Verify a clean generation

[check.py](check.py) compares the full page set and query states against saved source responses. It checks normalized text after removing streaming placeholders, selected HTML elements and attributes, titles and metadata, parsed schema, local image mappings, asset digests, CSS and manifest URLs, menus, both language switches, ordinary links, fragments, explicit redirects and error pages. Its totals for repeated page elements include query views. Run it before making edits.

```sh
python3 recovery/test_edit.py editable
```

[test_edit.py](test_edit.py) creates a disposable copy using only the working project's source folders and Python file. It changes metadata, a heading, structured data, a language target, several shared components, a JSON menu, the layout and local CSS. It builds from that copy and checks which output documents changed. It does not change the original project.

The following optional test needs Google Chrome and Playwright for Python. It reads the export from disk under an isolated test origin, blocks other requests, taps the mobile menu and quote strip, checks both languages and simulates valid and invalid validation events. It never sends a request to a quote service.

```sh
python3 recovery/exercise.py editable/dist
```

See [the repository verification report](../docs/VERIFICATION.md) for browser coverage and comparisons with the original.
