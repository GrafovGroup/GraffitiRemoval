# GraffitiRemoval.ca preservation and recovery

**The public site can be rebuilt from this repository. Keep production access until the lead system, private data and operational accounts have been recovered or replaced.** Read the [deletion decision](docs/DELETION.md) before retiring the old host.

Captured December 16, 2026 in Toronto. The original [sitemap](site/sitemap.xml) identifies 272 URLs. The preserved site includes **4,233 working page paths** in two languages plus 23 quote configurations. There are 2,228 preferred paths and 2,005 aliases, including five French articles whose related content differs by spelling. The archive retains those differences.

[Restoration](docs/RESTORE.md) · [Visual gallery](recovery/reference/index.html) · [Offline search](docs/lookup.html) · [Content exports](archive/content/README.md) · [Verification](docs/VERIFICATION.md) · [SEO and migration](docs/SEO-AEO.md)

**For the original photography, use the private ZIP.** Two photos, 90 derivatives and 220 original screenshots are reserved for local recovery. The Git build uses other captured photos and provides 220 labelled substitute screenshots. See the [media inventory and restoration steps](docs/MEDIA.md). The two builds have the same 5,556 paths and differ in 32 image files.

## Open a working site

In a clean checkout, run the following with Python 3.9 or newer. The builder and preview use only the standard library and local files. Choose a new folder if an earlier editable copy already exists.

```sh
python3 tools/verify.py
python3 recovery/rebuild.py editable
python3 editable/project.py build
python3 recovery/check.py editable/dist
python3 tools/verify.py --export editable/dist
python3 editable/project.py serve
```

Open [English](http://127.0.0.1:8797/), [Français](http://127.0.0.1:8797/fr), [Toronto pressure washing](http://127.0.0.1:8797/toronto/pressure-washing) or [the estimator](http://127.0.0.1:8797/graffiti-removal-cost). Stop with Ctrl+C. Open the gallery and search HTML files directly from disk for interactive use. GitHub displays the HTML source.

Follow the [editor guide](recovery/PROJECT.md.in) for shared bilingual templates, page content, structured data, styles and controls. **Serve only the generated export.** The captured HTML and scripts still contain the original analytics and submission code. The reconstruction validates forms locally. It cannot deliver quotes. Maps have labelled offline placeholders, and tracking is disabled. Phone and email links can open external applications when clicked.

## Find the preserved material

| Collection | What it contains |
| --- | --- |
| [Discovery](docs/DISCOVERY.md) · [URL map](docs/url-map.csv) · [raw pages](site/) | 2,114 English and 2,119 French paths, their origin URLs, redirects, discovery sources, assets and failure responses. |
| [Page catalogue](docs/pages.csv) · [language pairs](docs/language-pairs.csv) · [aliases](docs/aliases.csv) | 1,114 English and French pairs, their local aliases, indexing rules, search intent and original relationships. |
| [Methods](docs/methods.csv) · [sectors](docs/sectors.csv) · [cities](docs/cities.csv) · [local services](docs/local-services.csv) | Ten methods, ten property sectors, 50 cities, 11 regional pages per language and 4,000 local paths across languages and slugs. |
| [Content](archive/content/) · [answers](docs/questions.csv) · [articles](docs/articles.csv) · [prices](docs/price-mentions.csv) · [tables](docs/tables.csv) | Separate English and French text and application data. Includes 10,104 displayed question-and-answer occurrences, 158 tables and eight testimonials. |
| [Images](docs/images.csv) · [fonts](docs/fonts.csv) · [assets](docs/asset-map.csv) | 86 original image and icon URLs, 1,215 resized URLs in three formats each, 11 fonts, two stylesheets, 14 browser scripts and four discovery or manifest files. |
| [Visual gallery](recovery/reference/index.html) · [design guide](recovery/reference/README.md) | 728 full-page views plus 94 interaction states. All sitemap pages are shown at both desktop and phone sizes. |
| [Original responses](archive/responses.jsonl) · [browser payloads](archive/representations.jsonl) · [replay](archive/replayed/manifest.csv) | Original response bodies and selected headers, Next.js navigation data, live DOM samples, post-hydration replays, sizes, SHA-256 digests and repeated reads. |
| [Reconstruction](recovery/README.md) · [quote and tracking contracts](recovery/FORMS.md) | A standalone builder, shared templates, two working estimators, navigation, FAQ controls, quote presets and backend requirements. |
| [Test evidence](docs/VERIFICATION.md) · [integrity manifest](SHA256SUMS) · [export hashes](docs/export.sha256) | Repeatable offline checks, live comparisons, clean rebuild procedure and exact static-export inventory. |

[English desktop](recovery/reference/images/home-en-desktop.jpg) · [French mobile](recovery/reference/images/home-fr-mobile.jpg)
