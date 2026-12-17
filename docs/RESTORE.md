# Restore, edit and verify GraffitiRemoval.ca

This is a public HTTP archive with an independent Python builder. It needs no original account, deployment, package registry, JavaScript framework, credentials, database or CDN. Use Python 3.9 or newer and a browser with AVIF support. Use a case-preserving filesystem with space for the archive, project and export. Keep the recovery ZIP in protected storage on another device as well.

There are two tested editions. **Restore from the private ZIP for original photography.** GitHub contains the same pages and controls and uses two alternative photos. See [media and substitution details](MEDIA.md) to restore the exact originals in a clone. The verifier automatically selects the matching export inventory and refuses an incomplete local media bundle.

## From GitHub

Clone into an unused directory. For an exact historical edition, check out the published commit recorded in the handover report. Compare the result of `git rev-parse HEAD^{tree}` with the Git tree ID recorded in the private package. The private and GitHub commits are independent snapshots of the same public tree. Use an ordinary Git clone. There are no submodules or LFS objects.

```sh
git clone https://github.com/grafovgroup/graffitiremoval.git graffiti-restore
cd graffiti-restore
git rev-parse HEAD
python3 tools/verify.py
```

## From the private ZIP

Verify the downloaded file before opening it. Run this next to the ZIP and the separate checksum file.

```sh
shasum -a 256 -c GraffitiRemoval.ca-Recovery-2026-12-16.zip.sha256
unzip -q GraffitiRemoval.ca-Recovery-2026-12-16.zip -d graffiti-restore
cd graffiti-restore
shasum -a 256 -c PACKAGE-SHA256.txt
```

The last command checks every packaged file except the manifest itself. The outer checksum covers that manifest too. Keep the original package unchanged. The package root contains START-HERE.md, private notes and inert third-party snapshots in `private/`, the Git tree plus the 312 local-only originals in `repository/`, the helper `recovery.py` and a ready-to-edit copy with a static `dist/` in `editable/`. Verify the included export with `python3 repository/tools/verify.py --export editable/dist`. Run `python3 editable/project.py serve` for immediate preview. For a clean rebuild from this ZIP, change into `repository/` and follow the next section.

## Clean build from either source

From the repository folder run the following in order. The first two commands require new output directories so they cannot overwrite edits or reuse old output. Use the same new folder name throughout if `editable` already exists.

```sh
python3 -I recovery/rebuild.py editable
python3 -I editable/project.py build
python3 -I recovery/check.py editable/dist
python3 -I tools/verify.py --export editable/dist
python3 -I editable/project.py serve
```

Open the [home page](http://127.0.0.1:8797/), [French site](http://127.0.0.1:8797/fr), [English calculator](http://127.0.0.1:8797/graffiti-removal-cost) or [French quote form](http://127.0.0.1:8797/fr/nous-joindre). Stop the server with Ctrl+C. The preview binds to loopback only. Change its port using `--port 8897` if required. Root-relative paths, extensionless URLs and HTTP redirects require a server. Double-clicking exported page files bypasses those features. The [visual gallery](../recovery/reference/index.html) and [search index](lookup.html) open directly from disk. The search index's preview links use port 8797.

The export check demands the original filenames and bytes. Differences are expected after intentional editing. For the ZIP recovery drill, compare the independently generated tree with the supplied one by running `python3 ../recovery.py compare ../editable/dist editable/dist` from `repository/`.

## Make changes on a working copy

Follow the [editor guide](../recovery/PROJECT.md.in) and [project explanation](../recovery/README.md). For example, change the English Toronto pressure-washing heading in `editable/pages/toronto/pressure-washing/body.html`. Adjust that page's head, schema and French counterpart as appropriate. Edit a shared navigation file in `editable/templates/` once per language. Preview edits with `python3 editable/project.py preview` or create a new permanent export with `python3 editable/project.py build release-02` then `python3 editable/project.py serve release-02`.

Treat the generated editable project as a separate source tree. Save your changes under separate version control or backup. The content catalogue is an independent extraction for reference and reuse. The builder reads preserved HTML and browser data. It does not import edits made only to the catalogue. Never use the captured `site/` as the live server root. The raw scripts include production integrations.

## Deployment responsibilities

1. Use a private staging origin. Serve a URL such as `/fr/toronto` from `fr/toronto/index.html` internally, preserving the extensionless browser address. Apply `redirects.json` before filesystem lookup. Serve the two error documents with HTTP 404. Preserve query strings on redirects. Use the [URL inventory](url-map.csv) and [migration plan](migration.csv) to review changes on every original path, including aliases.
2. Serve AVIF, SVG, WOFF2 and web manifests with appropriate MIME types. Configure TLS on both hostnames. Plan hostname and HTTP redirects at the hosting layer. Validate sitemap, indexing controls, social metadata and schema links on the actual new host. The local preview sends an intentional noindex header. Keep previews private. Clear that header for approved production pages while respecting per-page robots tags.
3. Implement and test delivery, persistence, privacy controls, logging and error recovery. The [form contract](../recovery/FORMS.md) describes the visible interface. The preview intentionally blocks outgoing forms, maps, analytics, scripts from external hosts and network APIs. Enabling real integrations requires deliberate code, configuration and Content Security Policy changes. A static upload alone cannot restore them.
4. Follow [deletion readiness](DELETION.md) before any cancellation. Keep old access and a tested rollback available through cutover. Retain the domain, DNS and mail. No live service changes are part of this archive.
