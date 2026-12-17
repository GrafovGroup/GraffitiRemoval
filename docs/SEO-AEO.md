# Search, answers and URL migration

**Keep all 4,233 working page paths during migration.** The [sitemap](../site/sitemap.xml) names 272. The [language map](language-pairs.csv) identifies 1,114 pairs of preferred routes. Another 2,005 paths have their own successful HTML but specify a different canonical. **Review the 84 aliases where the indexing directive conflicts with the canonical page before consolidating any URLs.**

The findings describe observed public material captured on December 16, 2026 in Toronto. [Page-level evidence](pages.csv), [link observations](internal-links.csv), [the migration worksheet](migration.csv) and [the offline catalogue](lookup.html) support review. A public capture cannot establish historical URLs that left no discoverable reference, actual rankings, search volume, inbound links, attribution, conversions, rich-result eligibility or answer-engine citations. Proposed changes have not been applied to the original website.

## What the site targets

| Page family | English paths | French paths | In sitemap | Unreachable from both homes by HTML anchors |
| --- | ---: | ---: | ---: | ---: |
| Home, about, contact, FAQ and legal | 6 | 6 | 12 | 0 |
| Method, sector, city and article directories | 4 | 4 | 8 | 0 |
| National methods | 10 | 10 | 20 | 0 |
| National sectors | 10 | 10 | 20 | 0 |
| Provincial and Yukon summaries | 11 | 11 | 22 | 22 |
| Cities | 50 | 50 | 100 | 0 |
| Commercial and informational guides | 18 | 18 | 36 | 32 |
| Articles, including secondary addresses | 5 | 10 | 10 | 4 |
| City plus method, including secondary addresses | 1,000 | 1,000 | 36 | 1,080 |
| City plus sector, including secondary addresses | 1,000 | 1,000 | 8 | 1,304 |
| **All page paths** | **2,114** | **2,119** | **272** | **2,442** |

- **National acquisition.** The public [site configuration](../archive/content/shared.json) specifies 15 English keyword phrases. They include graffiti removal, graffiti cleaning, vandalism cleanup, pressure washing, laser removal, prevention, coatings, cost, contractor selection and nearby service. The [topic inventory](topics.csv) adds observed titles, H1s and subheadings. Search intent below is inferred from these signals.
- **Method and property decisions.** [Ten methods](methods.csv) and [ten sectors](sectors.csv) support price, suitability and project-specific selection. [Eighteen guide pairs](keywords.csv) target cost, product comparison, surface-specific removal, local intent, service companies, laws, prevention and contracting. The cost guides at `/graffiti-removal-cost` and `/fr/cout-enlevement-graffiti` include the interactive estimate. They point to parameterized contact pages.
- **Local conversions.** [Fifty cities](cities.csv) have area-specific bylaw, cost and climate copy. [Eleven regional pairs](provinces.csv) summarize their jurisdictions. The [city-service inventory](local-services.csv) covers every city combined with every method and sector. For each combination, the English and French URL prefixes both accept either language's service slug. This produces 2,000 primary local routes and 2,000 aliases. A typical preferred pair is `/toronto/pressure-washing` and `/fr/toronto/lavage-a-pression`. Their secondary addresses are `/toronto/lavage-a-pression` and `/fr/toronto/pressure-washing`.
- **Editorial answers.** The [five article pairs](articles.csv) address method comparisons, municipal rules, coatings, a manufacturer review and a buyer's guide. They preserve publication and modification dates, bylines, media, takeaways and additional in-article answers.

## Reachability and language relationships

The [link file](internal-links.csv) groups identical source, area, destination and label combinations. Summing `occurrences` gives 278,205 internal anchor placements across ordinary page paths. All destinations returned 200, including both default calculator query links. No missing in-document targets were found. The separate [contacts file](contacts.csv) contains 12,751 phone or email placements. The 23 [captured quote scenarios](query-content.csv) are additional responses outside these anchor and path totals.

Starting from `/` and `/fr`, the original HTML anchor graph reaches 1,791 paths. The `depth` field is the shortest such walk. It excludes metadata, sitemap entries, dropdowns created by JavaScript and redirects that do not appear as anchors. Empty depth means no walk was found. Of the 2,442 unreachable paths, 2,438 have no inbound HTML anchor from another saved page. Four are linked only within isolated groups. Of the 272 sitemap URLs, **69 are unreachable**, including 22 regional summaries, 32 keyword guides, four French article primaries and 11 local pages. These are good candidates for deliberate links from related directories in a later editorial pass.

All 2,228 preferred paths reciprocally identify the same `en-CA` and `fr-CA` pair including themselves. Every path declares an `x-default` matching its English primary. The observed header switch instead selects the opposite homepage, so it reaches the exact counterpart only on the two homepages. [Link issues](link-issues.csv) records both desktop and mobile anchors on the other 4,231 paths. The standalone reconstruction uses the declared counterparts. Retain quote parameters during language changes and validate browser-locale number separators.

[Dropdown data](menu.csv) contains 140 localized entries. The 20 French method and sector menu items use English slugs under `/fr/`, returning 301 to translated destinations. Among ordinary HTML anchors, 12,000 local-method link placements point to aliases. Ten further links point to the five French article aliases. All five canonical French articles link to **their own alternate address** in the related-article module, and the French index uses those alternate spellings. Replace self-recommendations with distinct relevant articles and link directly to preferred addresses in a later release.

## Indexing and metadata

The [robots file](../site/robots.txt) allows the root and disallows `/admin`, `/api` and `/_next` for the general crawler group. It separately allows the root for GPTBot, Claude-User, PerplexityBot and Applebot-Extended. Before launch check that the final asset policy permits rendering where intended. The English [AI guide](../site/llms.txt) lists core facts and routes. The tested `/fr/llms.txt`, `/llms-full.txt`, `/fr/robots.txt` and `/fr/sitemap.xml` return error content under HTTP 200. Preserve the distinction between these soft errors and working resources.

| Observed check | Sitemap paths | All paths |
| --- | ---: | ---: |
| Nonempty title, description and one nonempty H1 | 272 | 4,233 |
| Canonical equals requested path | 272 | 2,228 |
| Index and follow requested | 272 | 321 |
| Noindex and follow requested | 0 | 3,912 |
| Exact reciprocal self-inclusive alternates | 272 | 2,228 |
| HTML language and Open Graph locale agree with URL prefix | 272 | 4,233 |
| Open Graph URL equals canonical | 272 | 4,233 |
| OG and Twitter titles, descriptions and images, OG image alt and Twitter card | 272 | 4,233 |
| OG image size agrees with saved image dimensions | 241 | 4,197 |
| Google verification meta tag present | 272 | 4,233 |

The 4,233 pages carry 2,228 distinct titles, 2,228 distinct descriptions and 2,233 distinct normalized main-text bodies. Each preferred route has its own title, description and main copy. All 272 indexable preferred URLs are in the sitemap. The remaining 1,956 primary URLs are excluded by `noindex, follow`. The 321 indexable paths also include 49 aliases. Among the [language pairs](language-pairs.csv), 115 list both languages in the sitemap, 34 only English, eight only French and 957 neither.

- The [alias comparison](aliases.csv) found matching main text on all 2,000 city-service aliases. All 2,005 aliases differ from their canonical in JSON-LD. Five French article aliases omit the related-article section. Compare article identity URLs and breadcrumb destinations before choosing a redirect. The original variants are all retained.
- Forty-two aliases request indexing while the destination canonical is noindex, including `/fr/toronto/laser-removal` pointing to `/fr/toronto/enlevement-laser`. Another 42 are noindex and name an indexable canonical, such as `/barrie/sablage` pointing to `/barrie/sandblasting`. Resolve intended indexing by locale and topic before applying any permanent redirect. A sitemap or canonical declaration alone cannot resolve that business decision.
- All Open Graph and Twitter images match one another by URL. Thirty-six OG dimensions disagree with the file, including both languages' article pages and five aliases. Compare `og_size` to `og_intrinsic` before revising metadata or crops. [Media placements](media-placements.csv) include 746 image tags with nonempty alt attributes and 25 map frames. Check language and descriptive accuracy separately.
- The 23 contact queries share their corresponding base page's main text in the initial HTML. The client reads query parameters after hydration. The public canonical remains the base contact URL. The catalogue links exact query counterparts where captured, including eleven English/French pairs. The additional French example uses nonbreaking spaces in the estimate.

## Structured answers and business claims

The saved pages contain **10,551 JSON-LD blocks** excluding the additional quote query responses. There are 4,231 BreadcrumbList, 4,140 Service, 2,040 FAQPage, 117 WebPage, 15 Article, six Organization and two WebSite blocks. No microdata records were detected. The [schema URL inventory](schema-links.csv) checks URL-valued fields other than `@context` against recorded responses, stripping fragments for HTTP lookup. Of 25,087 references, 25,067 resolve to successful pages or assets. All 20 national method service records use the malformed image value `https://graffitiremoval.caundefined`. Replace these with verified images before republication.

The 117 WebPage declarations contain [speakable selectors](speakable.csv). All match at least one element except the `data-speakable` selector on the two homepages. The H1 selector still matches on those pages. The original accessibility and search signals remain in the archive.

| FAQ comparison | Occurrences | Source |
| --- | ---: | --- |
| Same question and answer in structured and on-page text | 6,050 | Home, general FAQ and city-sector accordions |
| On-page pair without matching FAQ schema | 4,054 | 4,000 city-method accordion entries and 54 article answers including aliases |
| Schema pair without matching visible FAQ entry | 180 | Five entries per keyword guide |

The [comparison table](questions.csv) contains 10,284 rows. Across all route spellings, 10,104 on-page pairs reduce to 1,957 distinct pairs. The 6,230 structured occurrences reduce to 340 distinct pairs. The comparison uses normalized whitespace, accordion controls and explicit article Q&A blocks. An answer may also be discussed elsewhere in prose. Check that structured answers are available to readers and remove unsupported claims before resubmitting a replacement site.

**Business review priorities**

1. Both homepages imply that 48 hours is a typical removal deadline. The 50 English city records list five three-day, six ten-day, 34 fourteen-day and five thirty-day deadlines. Check these claims against current local rules. This inventory records the site's statements only.
2. The homepage and AI guide mention ten methods. Each regional page displays 15, while the homepage and service-directory comparison tables list six and the [calculator](calculator.csv) has six options. The coating detail page advertises CAD 3–7 per square foot. Its comparison and calculator show CAD 3–12. Confirm scope, prices, surcharges and minimums.
3. All 4,000 local service schemas use their city overview as the service URL and repeat a CAD 3 minimum and six offers. The 100 city-language overviews show the same offer values. Verify whether these represent real offers and establish specific service URLs. Check pricing units and translated terms, including the French method price labels in English and literal `&apos;` text on ten French method pages.
4. [Public configuration](../archive/content/shared.json) lists weekday hours from 08:00 to 18:00. Contact pages advertise 24/7 emergency calls and the emergency form mentions a four-hour business-hours response. Verify staffing, referral practices, provider role, guarantees, licensing and insurance. Reconfirm the eight [testimonial entries](reviews.csv), attribution and permission before publication.
5. The AI guide describes service across all provinces and territories. The public inventory supports ten provinces and Yukon. The calculator covers the provinces. Confirm availability outside the published roster before creating geographical landing pages.

## Migration sequence

1. Back up search reports, server access logs, campaign URLs and referral history while available. Reconcile old destinations with [migration.csv](migration.csv). Preserve the domain, certificates, DNS and mail service. Avoid publishing the preview or raw archive as the live application.
2. Keep all working paths and quote query behavior initially. Preserve observed HTTP-to-HTTPS 301 redirects and trailing-slash 308 redirects, including paths and query strings. Maintain the 76 national method, sector and keyword spelling redirects. HTTPS www returns content. Consider a direct 301 from each www URL to its tested apex equivalent after validating host parity, TLS and any external integrations.
3. Retain aliases until the indexing conflicts and French article navigation have been reviewed. For approved consolidations, update internal links, schema URLs, canonical and hreflang targets, then map each old URL directly to its final equivalent. Review the saved 404 and soft-404 cases against historical evidence. Return an actual 404 where no equivalent exists. Do not mass-redirect unknown pages to the homepage.
4. Preserve original noindex choices through testing. Keep staging private and configure launch indexing separately. Check the final robots rules, response headers, social images, answer markup, sitemap and truthful modification dates. Confirm that replacement quote delivery and analytics work in controlled tests.
5. At cutover, validate every route and redirect in both languages. Resubmit the sitemap. Monitor crawl errors, indexing exclusions, canonical selection, localized landing-page traffic and conversions. Keep a rollback path until these checks and the private-data migration succeed.
