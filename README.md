# Signal Atlas Kit

Three original, flat toolbar icons for scope, samples, and marker. Open [the offline workbench](gallery/index.html) after extracting the candidate: the buttons change actual preview layers, and the old/fixed control changes the crop from a real imported atlas. The underlying vectors are identical. Only the sample icon's horizontal source coordinate changes.

[中文快速开始](QUICKSTART.zh-CN.md) · [Release notes](RELEASE_NOTES.md) · [Boundaries](BOUNDARIES.md) · [MIT License](LICENSE)

## What to edit and what to import

- **Editable geometry:** `assets/svg/`. The 24-unit grid, restrained green palette, and 1.65-unit rounded lines are shared across the originals. Edit a path or shape there, not a generated PNG. Keep the geometry safely away from the frame boundary. The validator accepts a limited geometric SVG subset, not embedded images, scripts, fonts, or arbitrary styling.
- **Target atlas:** `assets/atlas-fixed/atlas.svg` and its matching `frames.json` belong together. The 88×32 atlas uses a 4-pixel gutter and 24×24 frames. The sample frame is `x=32,y=4`. The old frame at x=39 is a controlled teaching error in the page, not an import recommendation.
- **Transparent raster exports:** `assets/png/` contains the actual 24 and 48 pixel Canvas exports. The workbench can render either size directly from the corrected atlas. A displayed 16/24/32/48 pixel comparison is a UI-scale check, not four independent editable masters.

The SVG and PNG can look a little different in another engine's antialiasing or color management. Compare the corrected crop against an independent decode of the source at the same size. The workbench reports alpha-touch edge pixels, different pixels under a stated tolerance, and RGB differences only where both copies are opaque. The checkerboard is a view aid, not a baked background. Browser Canvas tests do not establish how a different engine, filter, or compositing pipeline will render it.

## Recreate the review from source

Use Python 3.12 or 3.13. From the trusted checkout, these commands only read original source and create new directories:

```sh
python -B -m hephaestus_atlas build assets/svg examples/recipe-fixed.json FIXED_NEW
python -B -m hephaestus_atlas verify FIXED_NEW
python -B -m hephaestus_atlas build assets/svg examples/recipe-legacy-demo.json WRONG_DEMO_NEW
python -B -m hephaestus_atlas repair WRONG_DEMO_NEW REPAIRED_NEW
python -B examples/build_gallery.py WRONG_DEMO_NEW REPAIRED_NEW VIEW_NEW
```

Open `VIEW_NEW/index.html`. It is self-contained. Reproducing the deliberate error may help diagnose an importer, but do not put that old frame into a real toolbar. The verifier detects edited outputs and can recover the original vector files and recipe with `restore BUNDLE NEW_DIR`. It does not silently change previous outputs or infer visual quality from file hashes.

For optional portable installation, see the [quick start](QUICKSTART.zh-CN.md). Keep any actual projects, rendered working copies, or private assets outside Git checkouts and shared folders. Distributed under the [MIT License](LICENSE).
