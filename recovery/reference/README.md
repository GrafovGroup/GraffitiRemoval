# GraffitiRemoval.ca visual reference

[Browse the gallery](index.html) locally to switch between desktop and mobile or between English and French. Search either language by title or URL, filter by page type and select **Interactions** to see the open menus, estimate, form and FAQ states. The arrow keys move between views. Click a picture for actual size. A link to the underlying page DOM appears below each capture. GitHub renders the gallery file as source code.

## Collection

Captured in Chrome on December 16, 2026 in Toronto. The [catalogue](index.json) records UTC, which was already December 17. There are 822 JPEGs with 728 full-document images and 94 viewport captures of interactions. The same 364 addresses were photographed at 1600 × 1000 and 390 × 844. They cover all 272 sitemap URLs, 23 form and estimate links, both error paths, extra localized service and sector routes and selected aliases. Each full-page view has an accompanying [rendered document](../../archive/rendered/). These text files contain untrusted scripts. Inspect them as text.

| Page family | English full pages | French full pages | English interactions | French interactions |
| --- | ---: | ---: | ---: | ---: |
| Alternate URLs | 4 | 14 | 0 | 0 |
| Blog | 12 | 12 | 0 | 0 |
| Cities | 102 | 102 | 0 | 0 |
| City services and sectors | 102 | 102 | 8 | 8 |
| Error pages | 2 | 2 | 0 | 0 |
| General pages | 10 | 10 | 18 | 18 |
| Guides and pricing | 36 | 36 | 8 | 8 |
| Methods | 22 | 22 | 0 | 0 |
| Provinces and Yukon | 22 | 22 | 0 | 0 |
| Quote forms | 24 | 26 | 12 | 14 |
| Sectors | 22 | 22 | 0 | 0 |

- [English homepage](images/home-en-desktop.jpg) and [French mobile homepage](images/home-fr-mobile.jpg). Only the English homepage contains an embedded quote form. Both locales have a dedicated contact page.
- [Methods dropdown](images/home-nav-methods-en-desktop.jpg), [French sector dropdown](images/home-nav-sectors-fr-desktop.jpg), [city directory](images/home-nav-cities-en-desktop.jpg) and [mobile navigation](images/home-nav-fr-mobile.jpg).
- [Scrolled comparison table](images/home-compare-en-desktop.jpg), [stacked mobile method cards](images/home-compare-en-mobile.jpg), [desktop footer](images/home-footer-en-desktop.jpg) and [French mobile footer](images/home-footer-fr-mobile.jpg).
- [French FAQ](images/faq-answer-fr-mobile.jpg), [quote field choices](images/contact-selected-en-mobile.jpg) and [prefilled message](images/quote-preset-prefilled-en-mobile.jpg).
- [Default calculator](images/graffiti-removal-cost-calculator-en-desktop.jpg), [urgent laser estimate](images/graffiti-removal-cost-price-en-mobile.jpg) and [French recommendation](images/graffiti-removal-cost-tip-fr-mobile.jpg).
- [French guide](images/methods-compared-fr-desktop.jpg) and its [English-slug alias](images/alternate-methods-compared-fr-desktop.jpg). The five alternate French articles omit the related-articles section seen on their preferred URLs.

The 822 files represent 816 distinct JPEG digests. The [duplicates](verification/coverage.json) are the two error routes at each viewport and the mixed-slug Toronto pressure-washing views that match their preferred URLs. Both error paths displayed the same English content. The menu and part of the logo have poor contrast over the light error page before scrolling. Keep both URLs for migration testing.

## Typography, colour and motion

The two saved stylesheets provide the [local font declarations](../../site/_next/static/chunks/0~7bayb3jvx95.css) and [component styles](../../site/_next/static/chunks/0wp.771i_dysy.css). Use the [live measurements](layout.json) for computed browser colours and type. The selectors describe first matches. An element with a zero-sized box can be a hidden desktop or mobile variant.

| Component | Observed design |
| --- | --- |
| Body, menus, cards and forms | Inter with the bundled fallback. Body text is 16 px with 24 px leading. Desktop menu links are 14 px medium. Form labels and inputs use 14 px text. |
| Home hero | Two white Inter spans at weight 800 with −0.03 em tracking. The animated title runs from 48 to 96 px with 0.95 leading. Check the spans, since the outer heading itself inherits the body font size. The large photograph covers the viewport behind a dark overlay. |
| Contact page hero | White 36–72 px Inter heading. The banner measures 500 px on desktop and 422 px on mobile. |
| City hero | DM Serif Display over the photograph. Toronto uses 40–80 px with 1.02 leading and −0.025 em tracking. |
| Section headings | DM Serif Display with Georgia fallback. The first homepage section heading measures 48 px on desktop and 32 px on mobile with 1.05 leading. Eyebrows use uppercase Inter, 11 px, weight 700 and 0.2 em tracking. |
| Primary buttons | White uppercase text on ink with 0.12 em tracking, 13 px text at weight 900, 16 × 40 px padding. Hover changes the background to emerald. Active press scales to 98%. The large quote button over the home hero uses a separate light treatment. |
| Quote form | English contact form measures about 605 × 618 px on desktop and 342 × 893 px on mobile. Inputs have 12 × 16 px padding, rounded borders and an emerald focus ring. The submit button expands to the full column width on mobile. |

| Purpose | Original CSS values |
| --- | --- |
| Ink, charcoal and paper | `#0A0A0A`, `#1A1A1A`, `#FFFFFF` |
| Alternating sections and fine dividers | `#F7F6F3`, `#00000014`, `#FFFFFF1A` |
| Emerald, dark and light accents | `#10B981`, `#059669`, `#34D399` |
| Muted text, urgency and stars | `#64748B`, `#EF4444`, `#FBBF24` |

Some utility classes use computed Lab or OKLab colours in addition to these custom properties. The original names `--bronze`, `--forest` and `--stone` resolve to emerald, ink and warm gray. Preserve their aliases when editing the theme.

The spray-can mark contains animated SVG circles. Hover reveals coloured droplets and rotates the can. The homepage introduction uses a 700 ms fade with a 24 px upward movement, staggered delays and a pulsing alert. CSS also adds a translucent grain pattern. The navigation changes from transparent to a light surface while scrolling. On phones the site reveals a fixed call and quote bar partway down the page. Stills show particular animation frames. See the saved styles and scripts for exact timing.

## Responsive layout

| Width | Observed behaviour |
| --- | --- |
| 320–639 px | A compact menu sits inside a 64 px header with 24 px side padding. At 390 px the content column is 342 px. The comparison changes to stacked cards. The footer is one column. |
| 640 px | The first compiled small-screen breakpoint activates. The menu remains compact. |
| 768 px | The header reaches 80 px and gains 40 px side padding. The home comparison becomes a table. The footer switches to two columns. |
| 1024 px | Full desktop navigation and dropdowns appear with four footer columns. In the original layout at exactly 1024 px the header actions extend roughly 35 px beyond the right edge in English and 53 px in French. The reconstruction narrows the gaps to keep the quote button visible. |
| 1280 px and up | Extra-large utilities apply and the main 1280 px containers center in the viewport. At 1600 px the homepage hero text starts 208 px from the left edge. |

The home hero is at least one small viewport tall. The next section uses 96 px vertical padding on mobile and 128 px on desktop. The footer grid uses a 48 px gap with 64 px above and 32 px below its container. The [breakpoint replay](verification/breakpoints-original.json) measures 12 addresses at 17 widths in the captured application. The [independent export test](verification/breakpoints-local.json) repeats the measurements with the same document height setting.

## Collection and comparison method

Each base view loaded the public HTML directly in a fresh browser context, with Canada locale settings for its language, Toronto time, 1× pixel density and reduced-motion preference. The mobile context used touch emulation. Static assets were cached across requests. Some renders used existing public asset files after SHA-256 verification. Their URLs appear under `diskCache` in [browser observations](observations.json). Document hashes, image requests, rendered links, blocked destinations and any capture errors are also recorded there. Framework prefetches were suppressed.

The browser observations include 543 distinct requested first-party URLs. The independent response digests matched the archived bodies, including the browser-negotiated image versions. The two 404 link entries are the same-page skip links on the two error samples. The 20 redirecting destinations are French URLs using English service and sector names.

The capture routine decoded images, loaded fonts, scrolled the page to exercise lazy content, returned to the top, recorded the resulting DOM and measured component boxes. Chrome exported JPEGs at quality 91. Menu, form, calculator and accordion states were then captured at viewport height. No real details were entered. The browser rejected tracking scripts, API requests and all non-GET traffic. The Google map iframe received an empty local document. Map tiles and attribution overlays are absent from these stills. The editable build labels that area with its location. The form screenshots show client-side states only.

The offline comparison covered all 822 images. 822 matched both dimensions and 43 matched byte for byte. The median share of pixels differing by more than 10 in any colour channel was 0.00190%. 822 images had under 1% of pixels beyond that threshold. The largest affected share was 0.39950%. Chrome recorded 12 header overhangs in the 204 original breakpoint samples and 0 in the rebuilt version.

Across the 724 successful full-page renders, the test compared 19,406 shared component boxes. All sampled style values matched in 724 views and geometry was within one CSS pixel in 724. The comparison excluded the absent map iframe in 96 renders from those shared-element counts. All 98 interaction and error views matched scroll positions. The browser checks recorded 0 loading or script errors.

The [coverage file](verification/coverage.json) groups URLs by page language, ordered section classes and counts of forms, buttons, tables and articles. The 49 groups check structural variety but cannot establish the identity of the original source templates. The [full-page comparison](verification/full-pages.csv) and [state and error comparison](verification/states.json) measure RGB changes in the shared area and include unmatched pixels in the threshold percentages. Identical JPEG bytes are reported separately. [Aggregate verification](verification/summary.json) binds the measurements to the JPEGs and local HTML by SHA-256. The two browser sizes represent Chrome on this computer. Other browsers and physical devices may render differently.

To reproduce the photo comparisons, use the archived assets and the unedited export. The photographed dimensions, absolute geometry and text wrapping are tied to Chrome 159 on macOS. A new browser version, different fallback fonts, system locale or a different pulse frame may change JPEG digests and individual pixels.

## Repeat without the original website

The first command checks the published gallery with Python 3.9 or newer and no extra packages. The second checks the recorded results against a matching static build. Start in the repository directory.

```sh
python3 tools/visual.py --check
python3 tools/visual_verify.py editable/dist
```

For new comparisons install Playwright, Pillow and lxml and use Google Chrome. Serve the export with `python3 editable/project.py serve` and use a second terminal for these commands. Choose an empty report directory if you want to keep more than one run.

```sh
D=.work/visual-test
mkdir -p "$D"
python3 tools/visual_coverage.py --out "$D/coverage.json"
python3 tools/visual_breakpoints.py --out "$D/breakpoints-original.json"
python3 tools/visual_breakpoints.py --export editable/dist --out "$D/breakpoints-local.json"
python3 tools/visual_compare.py --out "$D/full-pages" --jobs 4
python3 tools/visual_states.py --out "$D/states.json"
python3 tools/visual_verify.py editable/dist --reports "$D" --out "$D/summary.json"
```

These checks run offline. Only the separate `--live` option on `tools/visual.py` contacts the original site. Keep the existing evidence intact and use a new working folder for any newly authorized live capture.

## Photography in the public repository

[Two source photos](../../docs/MEDIA.md) and the 220 full-page screenshots showing them are local-only originals. The public checkout includes 602 live JPEGs plus [220 clearly labelled replacement views](public/manifest.json). The private ZIP retains every live source and the replacements. Open the same gallery index in either copy. It tries the original first and uses a local substitute if the original was withheld. The original comparison tools require the full media package. Use `python3 tools/gallery_check.py` from the repository root for an offline audit of either edition.
