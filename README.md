# Kokemoo Creations

Hugo site (Contour theme) for Koki's photography, art, cosplay, and merch.

## Adding images

New photos and art are added with `scripts/add-image.py`, which resizes them
for the web so the full-resolution originals never reach GitHub.

### Quick start

```bash
# one photo → the photography gallery
python3 scripts/add-image.py ~/Pictures/DSC0001.jpg --out content/photography

# a whole folder of shots
source .venv/bin/activate
python3 scripts/add-image.py ~/photos/products/ --out content/art

# transparent stickers/prints → WebP (smaller, transparency kept)
python3 scripts/add-image.py art/sticker.png --out content/art/stickers --webp
```

Then register the new file so it shows on the site — see
[Registering photos](#registering-photos).

### How it works

- Resizes so the longest edge is at most `--max` (default **2000 px**, the
  largest size the site serves). Hugo still generates the 900 px grid
  thumbnails at build time (`layouts/partials/image-derivatives.html`).
- JPEGs are re-encoded at `--quality` (default 82) and EXIF/GPS is stripped.
- PNGs stay PNG (lossless) unless you pass `--webp`, which converts them to
  WebP (smaller, transparency preserved).
- Skips files that already exist (use `--force` to overwrite) and refuses to
  overwrite the source.

### Where originals live

Keep full-resolution originals in `originals/` (git-ignored) or anywhere
outside the repo. Only the resized file is committed.

| flag | default | what it does |
| :-- | :-- | :-- |
| `--out` | — | destination content bundle (required) |
| `--max` | 2000 | max long edge in px |
| `--quality` | 82 | JPEG/WebP quality (1–100) |
| `--webp` | off | convert PNGs to WebP |
| `--force` | off | overwrite existing files |

## Registering photos

Photography is registered with `scripts/register-photos.py`. It scans
`content/photography/` for images that are not yet in `data/gallery.yml` and
appends an entry with a category (`cats`) and a description (`alt`):

```bash
# prompt for a category + description for every unregistered photo
python3 scripts/register-photos.py

# one file, non-interactively
python3 scripts/register-photos.py 401A0012_1.jpg \
    --cats "Product" --alt "Cream backpack with gold zippers and buckles"

# preview pending photos without writing anything
python3 scripts/register-photos.py --dry-run

# batch: a YAML mapping of filename -> cats / alt
python3 scripts/register-photos.py --manifest new-photos.yml
```

`--cats` is a comma-separated list and should match the chip order in
`data/gallery.yml` (`Events`, `Portraits`, `Cosplay`, `Product`, `Street`).
Unknown categories still render, but are appended after the known chips with a
warning; pass `--add-filter` to add them to the order. Existing entries are
never rewritten — only missing photos are added. Use `--dir` / `--data` to
point at a different bundle or data file.

The `alt` description is used as the image's `alt` text **and** as its lightbox
caption, so write a real sentence rather than a filename. Art bundles work the
same way, except they set an optional `title` for the caption and
`params.alt` for the description in the bundle's `index.md`:

```yaml
resources:
  - src: "sticker.webp"
    title: "Sticker name"          # lightbox caption (optional)
    params:
      alt: "describe the image"    # alt text + description
      link: "https://kokemoo-creations.square.site/product/your-product/PRODUCT_ID"  # optional store link
```

When an image has no custom `title`, the gallery falls back to the `alt`
description for the caption, so filenames such as `401A0012_1.jpg` never show
up in the lightbox.

Set `params.link` on an art resource to point that piece at its product page in
the Square store (<https://kokemoo-creations.square.site/>). The gallery then
shows a **Shop** badge on the tile and a "Shop this piece" link in the lightbox.
