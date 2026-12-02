#!/usr/bin/env python3
"""Add images to the site at web resolution.

Resizes each source so its longest edge is at most --max (default 2000 px, the
largest size the site actually serves), re-encodes it, and drops it into a
content bundle. The original is never copied into the repo, so the large camera
file never reaches GitHub — keep originals in `originals/` (gitignored) or
anywhere outside the repo.

Run from the repo root:

  # one photo into the photography bundle
  python3 scripts/add-image.py ~/Pictures/DSC0001.jpg --out content/photography

  # a whole folder of shots
  python3 scripts/add-image.py originals/2026-con/ --out content/photography

After it runs, register each new file so the site shows it:
  - photography: add an entry to data/gallery.yml (name, cats, alt)
  - art:         add a resources: entry to the bundle's index.md

JPEGs are re-encoded at --quality and EXIF/GPS metadata is stripped (privacy +
size). PNGs (and anything with transparency) stay PNG by default; pass --webp
to convert them to WebP instead (smaller, transparency preserved). WebP/TIFF/
etc. are normalized to .jpg (or .png/.webp when transparent).
"""

import argparse
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Pillow is required — install it with: pip install Pillow")

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff", ".avif"}


def has_alpha(im: Image.Image) -> bool:
    if im.mode in ("RGBA", "LA", "PA"):
        return True
    return im.mode == "P" and "transparency" in im.info


def resize_one(src: Path, dest_dir: Path, max_edge: int, quality: int, force: bool, webp: bool) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)  # honour rotation, then drop EXIF on save
        transparent = has_alpha(im)

        # Shrink (never upscale), keeping aspect ratio.
        im.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)

        if src.suffix.lower() == ".png" or transparent:
            if webp:
                out = dest_dir / (src.stem + ".webp")
                im = im.convert("RGBA" if transparent else "RGB")
                fmt = "WEBP"
            else:
                out = dest_dir / (src.stem + ".png")
                im = im.convert("RGBA" if transparent else "RGB")
                fmt = "PNG"
        else:
            keep = src.suffix.lower() in (".jpg", ".jpeg")
            out = dest_dir / (src.name if keep else src.stem + ".jpg")
            im = im.convert("RGB")
            fmt = "JPEG"

        if out.resolve() == src.resolve():
            print(f"  skip (refusing to overwrite the source): {src.name}")
            return
        if out.exists() and not force:
            print(f"  skip (exists, use --force to overwrite): {out.name}")
            return

        if fmt == "PNG":
            im.save(out, "PNG", optimize=True)
        elif fmt == "WEBP":
            im.save(out, "WEBP", quality=quality)
        else:
            im.save(out, "JPEG", quality=quality, optimize=True)

    before = src.stat().st_size
    after = out.stat().st_size
    pct = (after * 100) // max(before, 1)
    print(f"  {src.name}  {before // 1024} KB -> {out.name}  {after // 1024} KB  ({pct}%)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sources", nargs="+", help="image file(s) or a directory of images")
    p.add_argument("--out", required=True, help="destination content bundle (e.g. content/photography)")
    p.add_argument("--max", type=int, default=2000, help="max long edge in px (default 2000)")
    p.add_argument("--quality", type=int, default=82, help="JPEG/WebP quality 1-100 (default 82)")
    p.add_argument("--webp", action="store_true", help="convert PNGs (incl. transparent) to WebP")
    p.add_argument("--force", action="store_true", help="overwrite files that already exist")
    args = p.parse_args()

    files: list[Path] = []
    for s in args.sources:
        sp = Path(s)
        if sp.is_dir():
            files.extend(sorted(f for f in sp.iterdir() if f.suffix.lower() in IMG_EXTS))
        elif sp.is_file():
            files.append(sp)
        else:
            print(f"  not found: {s}", file=sys.stderr)

    if not files:
        sys.exit("No images to process.")

    dest_dir = Path(args.out)
    print(f"Resizing {len(files)} image(s) into {dest_dir}/  (max {args.max} px):")
    for f in files:
        resize_one(f, dest_dir, args.max, args.quality, args.force, args.webp)

    print("\nDone. Register each new file so it shows on the site:")
    print("  photography: python3 scripts/register-photos.py          (adds cats + alt)")
    print("               or add an entry to data/gallery.yml by hand:")
    print('      - name: "FILENAME"')
    print("        cats: [Category]")
    print('        alt: "describe the image"')
    print("  art:         add a resources: entry to the bundle's index.md")


if __name__ == "__main__":
    main()
