# Original photography and public copies

The private recovery package preserves the complete public capture. Keep it access-controlled. Two JPEG files contain express restrictions on reuse, and this project did not verify a licence for redistribution in a public source repository. The labels below are editorial descriptions. They do not establish the provenance or licensing of any other image.

| Captured file under `site/images/pexels/` | Public build |
| --- | --- |
| `paint-over-graffiti-removal-wall-roller.jpg` | Another captured before-and-after wall photograph |
| `heritage-building-graffiti-removal-stone.jpg` | Another captured brick building photograph |

The [local file list](local-only.sha256) records all 312 local-only files with their precise paths and SHA-256 digests. The list includes two source images, 90 resized image responses and 220 original screenshots of 100 local and ten method pages across two viewports. They remain in the full ZIP at their original paths inside `repository/`. The raw HTML, alternate responses, metadata, visual measurements, image filenames, ALT text and original digests describe the live site in both editions. Do not treat published asset names or the presence of files in either archive as a grant to republish them.

## Using either edition

- The public repository has 602 original screenshots. For the other 220, the gallery loads [local renders made with the replacement photos](../recovery/reference/public/manifest.json) when the corresponding source JPEG is unavailable. It labels them on screen. These secondary captures match the original viewport and page dimensions. In the full recovery package, the gallery displays the actual originals. The original [gallery inventory](../recovery/reference/index.json) and visual comparisons always describe the live images.
- On GitHub, the [media map](../recovery/media.json) identifies substitute files with matching width and format. The generator uses them only where the originals are absent. This changes **32 of 5,556** exported files, comprising two source JPEGs and 30 AVIF variants. Page HTML, scripts, templates, style files, URL paths and all other output bytes match. Review subjects, crops, accessibility descriptions and usage terms before any public launch.
- The static site needs only the AVIF variants. The default and WebP responses remain available for future reuse. The [image ledger](images.csv) describes originals. Its 92 local-only paths do not resolve in a Git-only checkout. The [Git export hashes](github-export.sha256) and [full export hashes](export.sha256) give the exact difference.
- The private ZIP also retains inert copies of three external analytics scripts and infrastructure notes separately. Those do not participate in either build.

## Recover the original appearance in a fresh clone

You can simply use the package's `repository/` instead of the clone. To combine a clean clone at the matching commit with the exact media inside a verified extraction, run the following at the clone root, changing the first path as appropriate. Only use a fresh copy with no edits. All source identities are checked before any copying. The destinations are ignored by Git. Do not publish the resulting working directory.

```sh
python3 - /path/to/extracted/repository <<'PY'
from pathlib import Path
import hashlib, shutil, sys
root = Path(sys.argv[1]).resolve()
files = []
for line in Path("docs/local-only.sha256").read_text().splitlines():
    digest, name = line.split("  ", 1)
    source, dest = root / name, Path(name)
    if not source.resolve().is_relative_to(root) or not dest.resolve().is_relative_to(Path.cwd()):
        raise ValueError(name)
    if dest.exists() or dest.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError(name)
    files.append((source, dest))
if len(files) != 312:
    raise ValueError("Incomplete list")
for source, dest in files:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as target:
        target.write(source.read_bytes())
PY
python3 tools/verify.py
python3 recovery/rebuild.py originals
python3 originals/project.py build
python3 tools/verify.py --export originals/dist
```

For a new public-only checkout, clone again. Never replace either version of the preserved capture with the output of a later build.
