"""Generate sorted SHA-256 lists for a review tree or a standalone export, with safe path checks."""

from pathlib import Path
from verify import digest
import argparse


def write(root, dest, paths):
    records = []
    for file in sorted(paths):
        if file.is_dir() and not file.is_symlink():
            continue
        name = file.relative_to(root).as_posix()
        if (
            file.is_symlink()
            or not file.is_file()
            or not file.resolve().is_relative_to(root.resolve())
            or any(c in name for c in "\r\n\\\x00")
        ):
            raise ValueError("Unexpected file type or path " + name)
        if file.resolve() != dest.resolve():
            records.append(digest(file) + "  " + name + "\n")
    dest.write_text("".join(records), encoding="utf8")
    print(len(records), "entries in", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    if args.export:
        write(args.export, Path("docs/export.sha256"), args.export.rglob("*"))
    else:
        root = Path(".")
        files = [Path(x) for x in ["README.md", ".gitignore", ".gitattributes"]]
        for part in ["site", "archive", "tools", "docs", "recovery"]:
            files.extend(
                f
                for f in Path(part).rglob("*")
                if "__pycache__" not in f.parts and f.name != ".DS_Store" and not f.name.endswith(".pyc")
            )
        absent = {n.split("  ", 1)[1] for n in Path("docs/local-only.sha256").read_text().splitlines()}
        write(root, Path("SHA256SUMS"), [p for p in files if str(p) not in absent])
