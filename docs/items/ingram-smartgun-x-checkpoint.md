# Ingram Smartgun X: reference preparation

> **Superseded (historical checkpoint preserved below):** Ingram Smartgun X was subsequently generated, approved, and published in `srn_weapon/` as `sre9a211be_3.uti` (`wbwsl_m_023.mdl`, Color 3) under `docs/items/firearm-grip-standard-v1.json`. See `docs/items/approved-weapons-v1.json` and `docs/items/approved-weapons-release.md` for the current published record.

Authoritative evidence: `output/itemkit/ingram-smartgun-x/checkpoint-v1.json`
(SHA256 `f4461b83dd9111357ca108dbb81b741bab81d5f5f2da840c5989e454ad77517b`).
Read its exact bindings before continuing. This is preparation requested while
the pistol waits for the shared runtime, not a generated or game-ready SMG.

Stable model ID: `ingram-smartgun-x`. The original 1448x1086 attachment is retained
byte-for-byte (SHA256 `b68c6e964aacd0e5d736b1e164f9d1f17b74e58bf7f65763415fc06657324275`).
Both clay versions and their exact built-in imagegen prompts are retained locally
and in durable ignored storage. Selected clay is `reference-v1/clay-v2.png`
(SHA256 `a8296a6fc95f4174c059a4d4f1fd144411a089ffd99b996f7ba93a9e6e8b6085`).
The user's second pass removes shallow grooves, grip ribs, panel borders and
small fastener details while retaining the pictured suppressor, optic, receiver,
magazine, grip, trigger guard and open skeleton stock. The original detailed image
supplies appearance. No new accessories or extra finish variants are requested.

`asset-v1.json` binds the original, selected clay and approved Cougar grip standard.
It records nine approximate image landmarks, protected features, intentional
openings, materials and the frozen single-image generation settings. The source
images share a canvas; normalized paired landmarks and camera review are pending.
Clay has usable transparency, but pale fringe/stray edge pixels require review
during conditioning. The original is opaque with a cast shadow and requires its
own foreground extraction. Do not treat muzzle/optic recesses as background holes.

`family-v1.json` declares SMG middle-slot ownership and valid hidden bottom/top
placeholders. Initial preparation uses the current qualified firearm cap of
10,000 visible / 500 shadow triangles, including the two active placeholders.
Native packaging remains blocked until the asset's actual frame/grip fit and
generated geometry are qualified. Do not infer scale from the total stock/barrel
length or reuse the swords' historical multipliers.

The provisional namespace plan selects middle index 2, Color 1, with `sr_isx`
resource identity. Its active resources are distinct from the planned Colt.
Shared placeholder names are intentional common contract resources, not permission
to overwrite another HAK: co-installation needs an exact byte comparison or a
single owning firearm package. Final allocation must be checked at packaging.

Validation used the maintained manifest/profile, native stack, allocation and
assembly-budget validators. Maintained source remains
`0d9cd623c5998a30a1bd742c5adeed3dec3ce11cd94260e0e0351c7c91165770`, already covered
by 147 tests; no maintained helper changed for this preparation. Accepted Cougar
packages and the pistol's immutable history remain unchanged. Zero SMG geometry
attempts have been submitted; use the existing shared ledger, maximum five.

Next: after pistol/runtime scheduling permits, qualify the SMG's clay/detail
conditioning pair, camera and native frame, then generate under the shared ledger.
This preparation did not contact Comfy, claim GPU resources or launch the client.
Smooth clay for geometry plus detailed color for appearance is now recorded as
the default for future item work in AGENTS.md and the itemkit runbook.
