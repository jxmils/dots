# December Dotlings

Bao, Frond, Prickle, Wisp, Clover, Teddy and Miette each have one approved portrait. The original PNGs and their SHA-256 fingerprints are recorded in approved.json. The Happy cell retains the registered portrait pixels. Clover’s revised master has empty paws. The old twenty-drawing sheets in PoseSources are historical inputs from version 1.0.4. The shipping builder uses the registered grip masters in Reading. Each uses the hands and book from the first Studious pose fitted below the original face. The checks pin the master hash and compare the exported pose with its painted grip.

## Rebuild the illustrated movements

Run these commands from the repository root with Python 3.11, Pillow, NumPy and SciPy.

```sh
python3 Art/NewCompanions/December-2026/build.py
python3 Tools/check-character-identity.py
bash Tools/check.sh
```

Each pet's JSON in `Painted/` records the exact prompts and input images. The original generated sheets and references are in `Painted/Sources/`. Every move is drawn with the approved pet portrait and Zippy’s corresponding action as references. The standard packer extracts one horizontal strip per action. Left and right runs have independent source drawings. The activity packer extracts four poses each for Sick, Studious and Working Out. Playback uses the same timings and frame order as the original collection. The first and last standard idle frames use the approved Happy portrait.

The six everyday moods keep their own resting expressions and share a pet’s standard movement strips. The three activity moods have their own illustrated strips so the thermometer, book, or headband and weights follow each pose. `Painted/manifest.json` records the master hashes and runtime exports. All seven keep their existing hatches, reading grips and Happy portraits. Use either the regular rebuild command or pass individual pet names to rebuild a subset.

The previous registered-pose recipe and its outputs are retained for historical comparison. The app packages the illustrated strips. To reconstruct the Reading masters from the retained studies, use `prepare-reading.py`.
