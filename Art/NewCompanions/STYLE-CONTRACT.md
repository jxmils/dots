# Dotlings art acceptance: likeness and movement

Use two references. The new pet's approved portrait defines who it is: eyes, catchlights, fur, coat color, face, silhouette and existing limbs. An approved shipping pet defines how it moves and how its gear is painted. Use the actual images as generation inputs, not just their names or a description. For Working Out, use Zippy (asset ID `storm`). His headband is a plush mint, lilac and peach wrap that follows his forehead; the weights are held in his paws and move with them. Fit those details to the new pet rather than transplanting Zippy's face, bolt or feet. Preserve asymmetric features and no-feet silhouettes.

## Approve one pet before generating a batch

Start with Teddy. Make an illustrated Working Out rest portrait, then independently illustrate the left and right runs using that portrait and Zippy's shipped runs as references. Use the original action prompts in [MoodMotion](../MoodMotion/v001/prompts.json) and the original rest references and prompts documented in [MoodPortraits](../MoodPortraits/v001/README.md). An approved action has distinct crouch, push-off, rise and landing poses, with readable three-quarter direction. A moved or rotated copy of the front portrait is not a run. The band must follow the head, and paws must still grip both weights. Review the exported animation at its phone size, next to Zippy, and inspect the return to the resting portrait. Review both directions: mirroring is not a substitute for an independently rendered asymmetric pet. Do not scale to the remaining six pets until this comparison passes visual review.

Keep the original Happy portrait and preserve existing approved changes, including the Studious book grips and Clover's empty paws outside relevant actions. Record the exact prompt, reference versions and exported assets for an approved pose set. Do not silently fall back to a different authoring method because a candidate failed extraction or art review.

## Verify the art the app actually uses

The seven December pets use the same standard and activity motion readers as Zippy. Their registered resting portraits, touch layout and older friend-code compatibility still use `hasMoodPoses`. Add new action art to both the app lookup and the cold download manifest. Verify the exact file decoded for each swipe and the bundled idle behavior offline. A contact sheet alone does not test playback.

The registered-portrait identity checks still protect the original Happy art and the eight retained resting expressions. Painted strips have separate checks for pose count, transparency, frame boundaries, independent source hashes and preserved exports. The native test decodes both swipe strips independently and compares every displayed frame with its expected tile for each new pet and mood. Review poses and gear visually at phone size as well. Keep the app, widget and packaging checks.
