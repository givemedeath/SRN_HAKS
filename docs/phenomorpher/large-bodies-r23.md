# Large bodies R23

R23 is the approved reference for fitting on the ten Large Human, Dwarf, Elf,
Orc and Troll bodies. Production acceptance is pending. The resource manifest
records each changed asset's previous hash under `largeR23`. For the four new
normal maps this points to the original shared map.

## Changes

* Rebuild the chest and abdomen with a fuller belly and a gradual transition
  into the neck and waist. Keep this R11 chest through the lower-body revisions.
* Restore pelvis height and volume where compressed and blend the seat into the
  thighs. Smooth the waistband edge and reduce sharp thigh creases.
* Round the lower shins and tuck the male foot connectors inside the shins to
  reduce rear ankle protrusion in motion. Female feet are unchanged.
* Restore broad thigh definition through the palettes and four Large-only
  normal maps. The Fit bodies still use their original maps.

The 80 models retain the existing skeletons, animations, topology and UVs.
[Armorkit seam contract 10](../armorkit/seam-contract.md) uses the updated
contours with the existing animation bends.

## Review evidence

The final geometry was checked across 12,346 sampled poses, 17 clips per
body. The comparison found no new triangle crossing pairs, split welds or
turned faces. Existing overlaps in deep bends can still occur. The client
review covered front, rear, reach and crouch on all ten bodies, followed by
front and three-quarter standing views on all ten with the R23 textures.

![Human thigh detail in the client before smoothing, after smoothing and with R23 definition](large-r23/human.jpg)

All twelve Tailorkit trial builds passed automated fitting checks. Client
review still found issues in Office Worker. The Dwarf female strap extends
about 72 mm below the badge, small openings remain at the Orc and Troll male
sleeves, and all five male hems obscure the belt or buckle. Some hems lost
clearance compared with R11. The rear Bartender belt improved on the Human
and Orc males, with a small lip remaining on the Orc. These trials establish
follow-up work for garments. No outfits are included in this candidate.
