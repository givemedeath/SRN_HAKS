"""The shared T-shirt print: one strip texture of every print, one material, one small vertex shader.

A print is drawn like the shoulder logo (`logo`), on a material of its own, so the two take different cells on
one wearer (docs/armorkit/spikes.md, section 23; mechanism approved by the user, 2026-12-04). A part that shows a
print carries a badge mesh naming `MATERIAL`; SR_NWN sets the cell on the wearing creature with
`SetMaterialShaderUniformVec4(creature, MATERIAL, PARAMETER, cell)`. Cell 0 is clear and is what an unset
creature shows. The badge is a transparent node (`logo.BADGE_LINES`), and the stock `fslit` draws it.

The cells' pictures are `prints/<name>.png`, 256 texels square, cut out with alpha. The first three are street
graphics redrawn from the streetwear and workwear concept sheets (user, 2026-12-04: "Street graphics"; Troll
Pride first; Born in the Barrens and Jack In / Burn Out; approved as drawn). A cell once given keeps its number,
since SR_NWN stores it; a print added in a blank cell changes the strip alone.
"""
from pathlib import Path

import numpy as np
from PIL import Image

from . import logo, texture
from .registry import require

MATERIAL, SHADER, STRIP, PARAMETER = 'srn_print', 'srn_vsprint', 'srn_prints', 'PrintCell'
FILES = (MATERIAL + '.mtr', SHADER + '.shd', STRIP + '.tga')  # what `write` writes: one set serves every part with a print
CELL = 256  # texels a side of one print
CELLS = (None, 'troll-pride', 'barrens', 'jack-in', None, None, None, None)  # the strip, cell by cell; None is blank
PICTURES = Path(__file__).resolve().parent / 'prints'
MATERIAL_TEXT = f'customshaderVS {SHADER}\ncustomshaderFS fslit\ntexture0 {STRIP}\nparameter float {PARAMETER} 0.0\n'
# the logo's vertex shader, reading this strip's parameter and count of cells
SHADER_TEXT = logo.SHADER_TEXT.replace(logo.PARAMETER, PARAMETER).replace(f'/ {len(logo.CELLS)}.0;', f'/ {len(CELLS)}.0;')


def cells():
    """{print name: cell} of the strip, for the handoff."""
    return {name: index for index, name in enumerate(CELLS) if name is not None}


def record():
    """What a part with a print records of it, and the handoff hands on: the material, its parameter, the strip and the cells."""
    return {'material': MATERIAL, 'parameter': PARAMETER, 'strip': STRIP, 'cells': cells()}


def strip(pictures=PICTURES):
    """The strip as 0-1 RGBA rows running down from the picture's top: every cell side by side, cell 0 first. A
    blank cell is clear, and a picture keeps the alpha it was cut with (`logo.clear`)."""
    row = np.zeros((CELL, CELL * len(CELLS), 4))
    for index, name in enumerate(CELLS):
        if name is not None:
            path = Path(pictures) / (name + '.png')
            require(path.is_file(), f'{name}: the strip names this print and {Path(pictures).name}/{name}.png is not there')
            picture = Image.open(path)
            require(picture.size == (CELL, CELL), f'{name}: a print is {CELL} texels square')
            require('A' in picture.getbands() and np.asarray(picture.convert('RGBA'))[..., 3].min() < 255,
                    f'{name}: a print is cut out with alpha of its own')
            row[:, index * CELL:(index + 1) * CELL] = logo.clear(picture) / 255
    return row


def write(folder, pictures=PICTURES):
    """Write the material, the shader and the strip into `folder`: the names written."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (MATERIAL + '.mtr')).write_text(MATERIAL_TEXT, encoding='ascii', newline='\n')
    (folder / (SHADER + '.shd')).write_text(SHADER_TEXT, encoding='ascii', newline='\n')
    # `texture.tga` takes rows from v = 0, the picture's bottom: a badge's v runs up its picture
    (folder / (STRIP + '.tga')).write_bytes(texture.tga(strip(pictures)[::-1]))
    return list(FILES)
