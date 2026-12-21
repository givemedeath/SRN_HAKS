# Seated coat motion study

This opt-in experiment takes a passing detailed jacket build from the
[shoulder fit](shoulder-fit.md) pass. The first review covers blazer 5010, open puffer
4021 and closed puffer 4020 on Human male, Human female and Troll male. Use the same
body pack and animation inputs as the source build. The study reuses the Blender 5.2.1
geometry and maps and needs no new unwrap or bake.

With the [baseline](coat-baseline.md) Python environment, set `$source` to the folder
containing `robe.json`, `robe.npz` and `resources`. Choose a fresh output folder per coat.

```powershell
& $python -B -m tools.tailorkit.seated $source $newFolder --body-pack srn_body --animations .tmp/coat-baseline/animations
```

The tool first reconstructs the source ASCII robe byte for byte from the saved mesh,
weights, original UVs and rig. It splits some lower front torso and pelvis weights onto
two child joints, keeping each button rigid and the pull with the slider. The joints
follow their parents at rest. The overlay gathers fabric during `sitdown` and maintains
the final offsets throughout `sit`. Other clips inherit from the original supermodel.

The output contains a test robe, copied maps and material, and a `tk_lap1_<body>`
overlay in `resources`. All three cuts on the same body must have identical overlay
bytes when tested together. Inspect `motion.json` for hashes and native failures and
`motion.npz` for the fitted skin. This command leaves the bake, ledger and packs alone.

## Review before adoption

- Compare against the source at rest and in inherited motion, including walking,
  running, crouching and raised arms. Check the assembled character and exposed lap
  from the front and side at the deepest forward lean and after settling.
- Sample both seated clips from start to end at eighths. Check shell and trim
  separately against the worn trousers and hands. Vertex counts can miss face
  intersections and cannot establish visual clearance. Watch the open puffer's
  zipper tapes early in the descent, the lower blazer front and compressed pockets.
- For matched client review use an off-camera first actor before the comparison
  actors. Check idle timing against the shirt, walking, sitting down and the held
  pose for all three bodies. Keep this prototype separate from shipped resources
  pending visual review and explicit approval.
