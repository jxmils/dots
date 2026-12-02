# December Dotlings

Bao, Frond, Prickle, Wisp, Clover, Teddy and Miette each have an approved portrait and a separate set of drawings for each of the nine moods. Miette uses the pale pink revision. The portrait prompts are in prompts.json. The movement prompt, expressions and slot order are in PoseSources/recipe.json.

For each mood, attach the approved portrait and generate the four-by-five pose sheet. Keep accessories visible during gestures, especially the thermometer, reading glasses and book, or sweatband and weights. Register the eyes, body size and planted baseline against the approved portrait. Use an independent hatch sheet with the character and the last shared cracking frame as references.

Run build.py with Python, Pillow, NumPy and SciPy. It crops and registers the drawings, places the jump inside the canvas, and packs app and widget portraits, touch artwork and hatch strips. Each distinct motion drawing is bundled once. The app reuses these drawings with the existing timing for ten actions. The widget only needs the portrait atlas. Run Tools/check.sh from the repository root to check artwork, gestures, collection access and packaging.
