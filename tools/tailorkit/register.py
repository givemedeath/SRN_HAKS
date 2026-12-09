"""An outfit's registry parts, kept with the kit (`outfits/<model>.parts.json`), merged into the registry as it stands
for armorkit's `publish REGISTRY` (`registered`): publish reads the repository's own registry as what is already
published and writes the merged one in its place, so the outfit's parts never go into it by hand."""
import json
from pathlib import Path

from tools.armorkit import registry
from tools.armorkit.registry import require

REPO = Path(__file__).resolve().parents[2]
OUTFITS = Path(__file__).with_name('outfits')
REGISTRY = REPO / 'docs' / 'armorkit' / 'parts-registry.json'


def parts_of(model, folder=OUTFITS):
    """The registry parts of `model`, as its parts file lists them: a list of armorkit registry parts, each of the
    outfit's set."""
    path = Path(folder) / f'{model}.parts.json'
    require(path.is_file(), f'{path}: no registry parts for {model}')
    parts = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(parts, list) and parts and all(isinstance(part, dict) and part.get('set') == model for part in parts),
            f'{path} lists the registry parts of {model}, each of its set')
    return parts


def registered(model, output, current=REGISTRY, folder=OUTFITS):
    """Write `current` (the registry as published) with `model`'s parts (`parts_of`) to `output` and check it as a
    publication does (`registry.load(publish=True)`). A part already in it must be the same; returns the document and
    the (slot, number) of the parts it added."""
    require(Path(output).resolve() not in (Path(current).resolve(), REGISTRY.resolve()),
            f'{output}: write the registry to another file; publish writes the repository\'s own')
    document = json.loads(Path(current).read_text(encoding='utf-8'))
    held = {(part['slot'], part['number']): part for part in document['parts']}
    added = []
    for part in parts_of(model, folder):
        key = (part['slot'], part['number'])
        if key in held:
            require(held[key] == part, f'{key[0]} {key[1]} is in {Path(current).name} and differs from {model}\'s parts file')
            continue
        document['parts'].append(part)
        added.append(key)
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(document, indent=1) + '\n', encoding='utf-8', newline='\n')
    registry.load(output, publish=True)
    return document, added
