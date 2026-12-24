# Published heads on the Large bodies (v1)

On 2026-12-23 a game client check of the Large bodies found 23 published heads that did not show there. The user asked for the
fix the same day.

**Cause:** a Large body (phenotype 2) asks for `p??2_headNNN` and takes the published `p??0_headNNN` only when no such model
exists. The base game and `srn_body` ship Large heads of their own under these numbers:

| Published heads | A Large body drew |
|---|---|
| Troll male 002 to 013, Troll female 002 to 009 | a base-game shape with the published texture on it, garbled |
| Troll male 001, Troll female 001 | the head of `srn_body` |
| Human female 028 | another base-game head |

The other 95 heads have free numbers and always showed.

**Fix:** `srn_head` carries a Large copy of each of the 23. It is the published model with three names changed (model, root and
mesh), and it draws the published PLT, so geometry, colours and later texture repairs are shared. The two Troll 001 copies
override `srn_body` and are listed under `ExpectedOverrides` in `hakbuilder.json`: load `srn_head` above `srn_body`, as before.

## Keeping them right

- `python tools/heads/large_heads.py write` after a published head model changes or a new head is published.
- `python tools/heads/large_heads.py check`, also run by `test_large_heads.py`, fails on a missing, old or unneeded copy.
- `large-body-heads-v1.json` lists the 201 or so Large heads of the base game that the check compares with. After a game update,
  rewrite it with `large_heads.py stock --game <game folder>`.
