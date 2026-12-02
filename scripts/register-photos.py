#!/usr/bin/env python3
"""Register photo files so they show up in the filterable gallery on /photography/.

Scans a content bundle for images, finds the ones not yet listed in
data/gallery.yml, and appends an entry for each with:

  - cats: which filter chips the photo belongs to (from photography.filters)
  - alt:  a one-line description, used as the alt text and the lightbox caption

Existing entries are never rewritten — only missing photos are added.

Run from the repo root:

  # prompt for a category + description for every unregistered photo
  python3 scripts/register-photos.py

  # register one file non-interactively
  python3 scripts/register-photos.py 401A0012_1.jpg \
      --cats "Product" --alt "Cream backpack with gold hardware"

  # batch, with per-file cats/alt from a YAML mapping
  python3 scripts/register-photos.py --manifest new-photos.yml

  # preview without touching the data file
  python3 scripts/register-photos.py --dry-run

Categories should match the chips under photography.filters so the buttons line
up; an unknown category is still written (the gallery renders unknown chips last)
with a warning unless you pass --add-filter to add it to the order.
"""

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is required — install it with: pip install PyYAML")

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}
SAFE_WORD = re.compile(r"[A-Za-z0-9 &/._'-]+")


def quote(s: str) -> str:
    """A YAML-safe double-quoted scalar (JSON strings are valid YAML)."""
    return json.dumps(s, ensure_ascii=False)


def fmt_cats(cats: list[str]) -> str:
    """Render a flow sequence in the file's own style: [Events, Portraits]."""
    parts = [c if SAFE_WORD.fullmatch(c) else quote(c) for c in cats]
    return "[" + ", ".join(parts) + "]"


def dedup(items):
    seen, out = set(), []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def find_line(lines: list[str], pattern: str) -> int:
    rx = re.compile(pattern)
    for i, ln in enumerate(lines):
        if rx.match(ln):
            return i
    return -1


def images_block_end(lines: list[str], start: int) -> int:
    """Index just past the last line of the images: list (so we can append there)."""
    end = len(lines)
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if not ln.strip():
            continue
        stripped = ln.lstrip()
        indent = len(ln) - len(stripped)
        if indent < 4 and not stripped.startswith("- ") and not stripped.startswith("#"):
            end = j
            break
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    return end


def add_filter_lines(lines: list[str], new_cats: list[str]) -> None:
    """Append categories to the filters: chip order (inserted before images:)."""
    if find_line(lines, r"^  filters:") == -1:
        print("  ! no '  filters:' block — writing categories without ordering them")
        return
    idx = find_line(lines, r"^  images:")
    if idx == -1:
        sys.exit("could not find '  images:' in the data file")
    lines[idx:idx] = [f"    - {c if SAFE_WORD.fullmatch(c) else quote(c)}" for c in new_cats]


def prompt(filters: list[str], name: str) -> tuple[list[str], str]:
    print(f"\n{name}")
    if filters:
        print("  categories: " + "  ".join(f"[{i + 1}] {f}" for i, f in enumerate(filters)))
    raw = input("  categories (numbers or names, comma-separated, blank = none): ").strip()
    cats: list[str] = []
    for tok in (t.strip() for t in raw.split(",") if t.strip()):
        if tok.isdigit():
            i = int(tok) - 1
            if 0 <= i < len(filters):
                cats.append(filters[i])
            else:
                print(f"  ! no category #{tok}")
        else:
            match = next((f for f in filters if f.lower() == tok.lower()), None)
            cats.append(match or tok)
    while True:
        alt = input("  describe it: ").strip()
        if alt:
            return cats, alt
        print("  ! a description is needed for the alt text")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*", help="specific image filename(s) to register (default: every unregistered photo)")
    p.add_argument("--dir", default="content/photography", help="content bundle to scan (default: content/photography)")
    p.add_argument("--data", default="data/gallery.yml", help="gallery data file (default: data/gallery.yml)")
    p.add_argument("--cats", help="comma-separated categories for the file(s)")
    p.add_argument("--alt", help="description / alt text for the file(s)")
    p.add_argument("--manifest", help="YAML mapping of filename -> {cats: [...], alt: ...}")
    p.add_argument("--add-filter", action="store_true", help="append unknown categories to the chip order")
    p.add_argument("--dry-run", action="store_true", help="preview without writing")
    args = p.parse_args()

    data_path, bundle = Path(args.data), Path(args.dir)
    if not data_path.is_file():
        sys.exit(f"data file not found: {data_path}")
    if not bundle.is_dir():
        sys.exit(f"bundle directory not found: {bundle}")

    data = yaml.safe_load(data_path.read_text(encoding="utf-8")) or {}
    gal = data.get("photography") or {}
    filters = list(gal.get("filters") or [])
    registered = {e["name"] for e in (gal.get("images") or []) if isinstance(e, dict) and "name" in e}
    on_disk = {q.name: q for q in bundle.iterdir() if q.suffix.lower() in IMG_EXTS}

    # Which photos are we registering?
    if args.files:
        targets: list[str] = []
        for f in args.files:
            name = Path(f).name
            if name not in on_disk:
                sys.exit(f"not found in {bundle}: {name}")
            if name in registered:
                print(f"  already registered, skipping: {name}")
                continue
            targets.append(name)
    else:
        targets = sorted(n for n in on_disk if n not in registered)

    if not targets:
        print(f"Nothing to do — all {len(on_disk)} photo(s) in {bundle} are already registered.")
        return

    manifest = {}
    if args.manifest:
        mpath = Path(args.manifest)
        if not mpath.is_file():
            sys.exit(f"manifest not found: {mpath}")
        manifest = yaml.safe_load(mpath.read_text(encoding="utf-8")) or {}

    cli_cats = [c.strip() for c in (args.cats or "").split(",") if c.strip()]

    if args.dry_run and args.cats is None and args.alt is None and not manifest:
        print(f"{len(targets)} unregistered photo(s) in {bundle}:")
        for name in targets:
            print(f"  - {name}")
        print("\nRe-run without --dry-run to be prompted, or pass --cats/--alt/--manifest.")
        return


    entries, new_filters = [], []
    for name in targets:
        if name in manifest:
            m = manifest[name] or {}
            cats, alt = dedup(list(m.get("cats") or [])), (m.get("alt") or "").strip()
        elif args.cats is not None or args.alt is not None:
            cats, alt = dedup(cli_cats), (args.alt or "").strip()
        elif sys.stdin.isatty():
            cats, alt = prompt(filters, name)
            cats = dedup(cats)
        else:
            sys.exit(
                f"no categories/description for '{name}' — pass --cats/--alt, "
                f"a --manifest, or run this in a terminal to be prompted."
            )

        for c in cats:
            if c and c not in filters and c not in new_filters:
                if args.add_filter:
                    new_filters.append(c)
                else:
                    print(f"  ! '{c}' isn't in the chip order; it will still render last (use --add-filter to order it)")
        entries.append({"name": name, "cats": [c for c in cats if c], "alt": alt})

    if args.dry_run:
        print(f"Would add {len(entries)} entr{'y' if len(entries) == 1 else 'ies'} to {data_path}:")
        for e in entries:
            print(f"  - {e['name']}  cats={fmt_cats(e['cats'])}  alt={quote(e['alt'])}")
        if new_filters:
            print(f"  + chip order: {', '.join(new_filters)}")
        return

    lines = data_path.read_text(encoding="utf-8").splitlines()
    if new_filters:
        add_filter_lines(lines, new_filters)

    img_idx = find_line(lines, r"^  images:")
    if img_idx == -1:
        sys.exit("could not find a '  images:' list in the data file")
    end = images_block_end(lines, img_idx)
    block = []
    for e in entries:
        block.append(f"    - name: {quote(e['name'])}")
        block.append(f"      cats: {fmt_cats(e['cats'])}")
        block.append(f"      alt: {quote(e['alt'])}")
    lines[end:end] = block
    data_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Registered {len(entries)} photo(s) in {data_path}:")
    for e in entries:
        print(f"  + {e['name']}  [{', '.join(e['cats']) or 'no category'}]")
    print("\nNext: run `hugo server` (or `hugo`) and check /photography/.")


if __name__ == "__main__":
    main()

