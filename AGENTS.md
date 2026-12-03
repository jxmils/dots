# Dotlings project instructions

## New or repaired character art

The default is the original illustrated Dotlings workflow. Before generating or editing any Dotling, read [Character artwork and playback](docs/sprites.md#default-for-new-dotlings) and the [art acceptance contract](Art/NewCompanions/STYLE-CONTRACT.md). Open the original prompt and the actual approved image references before generating. Use the new pet's approved portrait for identity and a shipped pet's relevant mood/action for movement and gear. The original prompt sets and packers are under `Art/CollectionMotion/v001/`, `Art/MoodPortraits/v001/` and `Art/MoodMotion/v001/`.

Generate separate illustrated poses for the action, with the original frame order and timing. Use a stable source portrait, but do not substitute shifted or rotated copies of it, generic sticker props, or mirrored asymmetric actions. Those are not equivalent to the original art. A legacy asset that already ships on the December portrait-transform path can stay there until intentionally repaired; never choose that path by default for a new character. Require an explicit user decision to depart from the reference workflow.

Make and compare one end-to-end sample at phone size before expanding a batch. Verify the app actually loads the approved frames, not a fallback. Preserve approved character assets, accessory grips, and all unrelated pets. Retain prompts, references, original renders and export provenance alongside the new character. Do not treat automated identity or frame-count checks as visual approval.
