# Quote requests, estimates and connected services

**Preview status.** The standalone project checks fields locally and displays an explicit offline message. It sends nothing, has no analytics or session recorder, and implements no lead storage. Phone and email links are still actionable. Use synthetic input only. No request was submitted to a real form for this preservation.

The reconstructed controls are in [interface.js](interface.js). The following contracts come from the first-party browser code and archived markup. They describe what the browser expects. A public capture cannot verify server validation, authentication, spam controls, retention, routing, delivery, recipient addresses, queues or historical data.

## Forms and fields

The site offers a quote form on the [English homepage](../site/index.html), [English contact page](../site/contact/index.html) and [French contact page](../site/fr/nous-joindre/index.html). The French homepage has links to the form. In the generated project the English instances share `templates/en/quote.html`, with `templates/fr/quote.html` for French. Labels, choices and prompts are localized. Submitted choice values use the same identifiers in both languages.

| Field | Required | Observed client rules |
| --- | --- | --- |
| `jobType` | Yes | Select one non-empty option. Also used to choose the helper text, placeholder and emergency telephone action. |
| `propertyType` | No | Select one of eight property types. The initially selected empty prompt is disabled. |
| `timeline` | No | Select one of six time windows. The initially selected empty prompt is disabled. |
| `name` | Yes | Non-empty after trimming. |
| `email` | Yes | HTML email input. Hydrated rule on blur for non-empty input and on submit is `^[^\s@]+@[^\s@]+\.[^\s@]+$` on the trimmed string. |
| `phone` | No | Telephone input with telephone autocomplete. Number handling below. |
| `city` | Yes | Non-empty after trimming. Free text with an example city. |
| `message` | Yes | Five rows. HTML minlength 10. Hydrated code checks the trimmed length, at least ten JavaScript string units. Calculator text counts toward this length. |

The job choices are `emergency-removal`, `one-time-removal`, `recurring-management`, `coating-install`, `property-manager-bulk`, `municipal-rfp`, `heritage` and `other`. The label for emergency includes same-day service. Property choices are `residential`, `commercial`, `multi-unit`, `industrial`, `transit`, `school`, `municipal` and `heritage`. Timeline values are `same-day`, `24h`, `48h`, `this-week`, `flexible` and `recurring`. The visible `48h` option means 48–72 hours. No file input was observed, despite the emergency prompt mentioning a photo.

The [form script](../site/_next/static/chunks/02jbwoe~v3jt~.js) and [contact bundle](../site/_next/static/chunks/11ao14pkn10.n.js) strip everything except digits and plus signs from a phone number, then count only digits. No digits is treated as empty, including letters alone. A leading plus allows 8–15 digits and results in one plus followed by the digits. Ten other digits become a North American number prefixed with `+1`. Eleven digits starting with 1 receive a leading plus. All other non-empty digit sequences fail. Recheck this permissive treatment when implementing the server.

The initial HTML has required fields and a small inline script to mark errors while scripts load. Hydration sets `noValidate`, supplies localized messages, connects each marked control to its error with `aria-describedby`, and announces a count in an assertive alert. The first error receives focus in this order — job type, name, email, phone, city, message. Editing a marked control clears its error. The standalone client reproduces the hydrated behavior. Its CSP also blocks native form delivery if scripts are disabled.

## Quote request expected by the browser

The original submits one same-origin `POST /api/quote` with `Content-Type: application/json`. The following example is synthetic. It illustrates the payload shape without contacting any service.

```json
{
  "name": "Example Test",
  "email": "example@example.invalid",
  "phone": "+14165550100",
  "service": "one-time-removal",
  "message": "[Property type: commercial]\n[Timeline: this-week]\nExample project on brick.",
  "city": "Test city",
  "locale": "en",
  "page": "/contact",
  "attribution": {
    "referrer": null,
    "landing_page": "/contact",
    "utm": null
  }
}
```

- `service` takes the selected job value, with a fallback to a field called `service` that is absent from the observed form. The validation step trims strings for testing. The original sends the form values for name, city and email without a separate JavaScript trim at serialization. The normalized phone can be an empty string.
- Non-empty property and timeline choices become separate bracketed lines at the start of `message`, in English even on French pages. The raw textarea follows. No separate property, timeline or estimate keys were observed in the outer request.
- `locale` is `en` or `fr`. `page` is the current pathname. The form does not use the page query string as that field.
- The original disables the button and displays localized sending text while waiting. It accepts an HTTP response with `ok` true, typically 2xx, with no response body consumed. On other responses and network errors a localized failure suggests retrying or calling. Success resets fields and shows a thank-you and telephone link. The code clears the selected job before rendering success, so the emergency-specific success text in the bundle might not be reached. Delivery and the actual success screen were never exercised on the live service.

## Cost estimator and quote transfer

The calculator appears on [the English cost guide](../site/graffiti-removal-cost/index.html) and [the French cost guide](../site/fr/cout-enlevement-graffiti/index.html). The [original logic](../site/_next/static/chunks/03n9hl_n5.vuh.js) runs in the browser. The standalone copy uses the same arithmetic, rounding order and method suggestions. These estimates describe the archived calculator. The underlying business rates need independent confirmation.

| Method key | Low CAD/ft² | High CAD/ft² |
| --- | ---: | ---: |
| `paint-over` | 1 | 4 |
| `pressure-washing` | 2 | 6 |
| `chemical` | 3 | 8 |
| `sandblasting` | 4 | 10 |
| `anti-graffiti` | 3 | 12 |
| `laser` | 8 | 20 |

- Starting settings are brick, chemical, 20 square feet, Ontario and standard service. Parse area as an integer and clamp to 1–10,000. Blank or invalid input reverts to 1.
- Regional multipliers are BC 1.20, AB 1.05, SK 0.80, MB 0.85, ON 1.10, QC 1.00, NB 0.90, NS 0.95, PE 0.90 and NL 0.95. The selector has no territory option.
- Calculate low and high as rate × area × region × urgency. Urgency is 1.5 when checked, 1 otherwise. Apply a $150 minimum separately to each end. The displayed minimum note appears only when the original low estimate is under $150. Per-foot amounts exclude that minimum. Round at display with `Math.round` and use the browser's number locale after a dollar prefix, including grouping separators. A French browser can encode a nonbreaking space in a quote link.
- Brick and concrete suggest chemical and pressure washing in opposite order. Metal and wood suggest chemical and paint-over. Glass suggests chemical. Stone suggests laser and chemical. Stucco and painted surfaces suggest paint-over and chemical. The selector marks recommendations and displays a tip for other methods. Additional notes concern wood grain, heritage permits and EIFS warranty. Surface changes alone do not reset the chosen method.

The quote action constructs a local link to `/contact` or `/fr/nous-joindre` using `URLSearchParams`. With defaults, the query is `?jobType=one-time-removal&surface=brick&method=chemical&sqft=20&province=ON&estimate=%24150-%24176`. An anti-graffiti method selects the coating job first. Otherwise an urgent estimate selects emergency, stone selects heritage, and other selections choose one-time. Urgent estimates append `emergency=1`. [Preserved query examples](../archive/seeds/quote.txt) include both languages.

The form reads the query on load if either job or surface is present. It prefills the job and localized textarea summary, including method, area, province, estimate and trailing blank lines when supplied. The original computes a heritage property default for stone or heritage, and a same-day timeline default for emergency, but those already-mounted uncontrolled selects stayed blank during archived Chrome replay. The reconstruction preserves what appeared in the browser. Treat query values as untrusted and recompute any business price on a replacement server.

## Analytics and external services

The standalone copy removes all of the following active integrations.

| Original integration | Observed behavior |
| --- | --- |
| [Attribution and site configuration](../site/_next/static/chunks/0sh0bft4hh.~g.js) | Reads or writes `lh_attr` in local storage. Keeps the first attributed visit, allowing a later attributed visit to replace a direct one. External referrer and landing path plus query have 2,000-character limits. Captured parameters include `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `gclid`, `msclkid`, `fbclid`, `ref`, up to 500 characters each. |
| [Page tracker](../site/_next/static/chunks/0qzp_ux6sg2eg.js) | On pathname change attempts JSON `POST /api/track` with `path`, `referrer`, `userAgent`, `locale`, and sometimes `city`. The city extraction takes the first path segment before another slash, preferring the segment after `/fr/` when followed by a slash. This heuristic can mislabel blog and French paths. Errors are ignored. |
| `app.wtf.ca/hm.js?p=graffitiremoval` | Heatmap and session replay client with conditional `hm-record.js`, visitor identifiers, interactions and batched event delivery under `/api/hm`. Input masking has client defaults that remote settings can change. Active recording, retention and server-side masking were not verified. |
| `app.wtf.ca/xp.js`, site `graffitiremoval` | Visit tracking, experiment assignments, DOM changes and conversion events. The client references `/api/visit`, `/api/xp/assign` and `/api/xp/event` on that hub. Individual experiment assignments and historical results cannot be inferred from the public scripts. |
| Google Maps | Lazy embeds query Toronto on forms and named regions on province and territory pages at zoom 12. The plain Maps embed branch is used. The public settings for a Maps API key and place ID were empty. The local substitute preserves the location and height without loading a third-party frame. |

The public code and source pages are evidence of these integrations. The evidence does not establish that any tracker was collecting data at the time or that the vendor had active tests. Browser recovery tests block off-machine requests. A server-side lead process, consent records and account access are outside this capture.

## Before accepting live leads

1. Obtain a separate private export of existing requests, CRM and database records, attachments if any, analytics history, agreements, retention settings and backups. Confirm which records must be migrated and who can access them.
2. Confirm the real delivery destination, on-call route and hours with the operator. The advertised phone number, public email and published operating hours cannot identify the backend recipient. Check the public promises for routine response, emergency handling, and telephone coverage against staffing.
3. Reimplement the quote endpoint with server validation, spam and rate controls, restricted access, monitored delivery, retry handling and safe logging. Configure the actual delivery provider and sender-domain authentication privately. Keep secrets outside the export.
4. Review the privacy pages alongside any restored tracking, heatmaps, recording and experiment settings. Verify masking on synthetic data before enabling recording. Decide whether external maps and scripts should be restored. Update CSP narrowly only in a separate publishing build after review.
5. Use a controlled staging service to test both languages, a calculator transfer, each service type, malformed requests, outages and a verified delivery to a test recipient. Confirm receipt, notification, escalation and rollback before moving production traffic. Keep the original domain, DNS and email operational throughout.
