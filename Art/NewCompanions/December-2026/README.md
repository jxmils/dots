# December Dotlings

Bao, Frond, Prickle, Wisp, Clover, Teddy and Miette each have one approved portrait. The original PNGs and their SHA-256 fingerprints are recorded in approved.json. The Happy cell retains the registered portrait pixels. Clover’s revised master has empty paws. The old twenty-drawing sheets in PoseSources are historical inputs from version 1.0.4. The shipping builder reads the registered grip masters in Reading. Each uses the hands and book from the first Studious pose fitted below the original face. The checks pin the master hash and compare the exported pose with its painted grip.

## Rebuild

Run the following from the repository root, using Python 3.11 with Pillow, NumPy and OpenCV. The reviewed renders used Pillow 9.4.0, NumPy 1.24.2 and OpenCV 4.8.0.

```sh
python3 Art/NewCompanions/December-2026/build.py
python3 Tools/check-character-identity.py
bash Tools/check.sh
```

The builder reads the approved portrait once per character. Moods change only the lids, brows and mouth or add the named accessories. The reference pupils, irises, catchlights, coat and limbs stay attached to the character. Blinking covers the original eyes. Looking left or right shifts the face and its glasses together. A wave lifts an existing arm or gently tips a character like Bao. The ten actions share the app’s existing timing and return to the selected mood. The app and widget use the same resting cells.

The original collection strip extractor in Art/CollectionMotion/v001/build.py removes the magenta matte and checks all four accessories are separated. The original mood portrait registration in Art/MoodPortraits/v001/build.py and egg packer in Tools/artwork/build-egg-strips.py place the approved character behind the opening shell. OpenShell.png contains only the lower shell from the previously supplied Bao reveal. Each hatch ends on the awarded pet.

## Checking changes

Run Tools/check-character-identity.py against the exported files. It pins each original portrait and Happy cell, compares the full outline and the protected parts of each mood with the reference, samples the actual iris and catchlight pixels, and checks all 1,197 motion drawings after accounting for their permitted movement. The checks run before signing. Changing a generated manifest alone cannot make a different body or a replacement eye pass. Compare the contact sheet and moving preview at phone size whenever changing a pose. Keep the approved fingerprints fixed when repairing derived art.

To reconstruct the seven Reading masters from the retained painted studies, run
`python3 Art/NewCompanions/December-2026/prepare-reading.py` with SciPy installed.
Regenerating movement derivatives does not require this step.
