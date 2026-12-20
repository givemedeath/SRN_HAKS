# Shoulder and armhole study

Add `--shoulders` to the [puffer](puffer-detail.md) or [blazer](blazer-detail.md) jacket command.
It works with or without `--detail`. Compare like cuts with the same detail setting, donor, outfit and
[Blender reference](coat-baseline.md). Use a fresh output folder for each build. Omitting the option
retains the existing fit.

## Geometry

The front lining is cut before the sleeves are separated. The armhole pass can remove its outer parent
or fold it through the shoulder. The short reverse strip around the armhole can also duplicate the
lining. Carry the shell indices through the cut, then use them after the final shirt clearance pass.

- Keep a single backing where the lining and armhole strip cover the same triangle. Drop lining
  triangles whose shell parent was removed. Compact the mesh and the corresponding skin and marks.
- Smooth the torso across the panel seam, fading over one fifth of the shorter upper arm. Limit the
  outside displacement to 12 mm and hold the nearest 40 mm of the opening. Sleeves keep their own
  spherical caps and bindings. Where the donor rim doubles back around the arm, redistribute the
  affected angles along the rebuilt upper sleeve so the cap faces point out. Keep the lower sleeve
  and shoulder joint in place.
- Seat the backing along the new outer normals. Its transition at the opening is narrower than the
  shell's so the lining follows the final shoulder even where the lapel approaches the armhole.
  Fitted details are sampled again on this surface, so the blazer collar can move with the yoke.

## Review

Check `fit.shoulders` in `robe.json` for the two rims' combined vertex count, removed triangles and
maximum outer displacement in metres. Check `build.options.shoulders` in `bake.json` for the option.
Run `--sheet` for the native poses. Compare the front, back and side of both armholes with the arms
down, walking and raised. Inspect the shirt at the front of the armhole, the collar line, and the
inside panel under the raised sleeve. The lining is expected inside an open neckline.

This pass does not address seated pocket and zipper overlap. Matched client review is still needed
before considering republishing any coat.
