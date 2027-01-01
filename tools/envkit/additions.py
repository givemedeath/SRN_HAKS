"""The envkit commands that change the packs and the additions catalog: `placeables`, `blueprints` and `install`.

They take everything from their arguments and name no pack themselves (the command line's defaults do, in
`__main__`), so a test can run them against a scratch repository. Each works out all it may refuse before it copies or
writes anything."""
import json
from pathlib import Path

from . import game_bytes, require

CONVERTER = ('tools/envkit/convert.py', 'tools/envkit/glow.py', 'tools/envkit/tile.py')  # the code that makes a tile group's models and pictures


def converter(read=None):
    """A digest of the converter: the code that makes a tile group's models and pictures (CONVERTER), line endings
    aside. `envkit tiles` leaves it in a build's report, `envkit install` refuses a build made by another converter
    than the checkout's and enters it in the catalog, and `stale` finds a group built before its branch last changed
    the converter (the Ares Depot's reskins were merged as built before the last fix to their decals, and nothing
    said so: 2026-12-12). `read` gives a file's bytes by its path in the repository; the checkout's own by default."""
    import hashlib
    root = Path(__file__).resolve().parents[2]; read = read or (lambda name: (root / name).read_bytes())
    digest = hashlib.sha256()
    for name in CONVERTER:
        digest.update(name.encode('utf-8') + b'\0' + read(name).replace(b'\r\n', b'\n') + b'\0')
    return digest.hexdigest()[:16]


def built_from(models, name, liveries=None):
    """A digest of what a game set makes a tile group from: its model's entry (`convert.stated`), the entries of the
    models placed in it (`tiles.parts`) and the bytes of the livery pictures their decals lay on. A build's report
    states it as `set`, and it is compared with the set as it stands when the build is installed and after (`stale`).
    `liveries` is the folder of those pictures: the checkout's own by default, another repository's for `stale` of it."""
    import hashlib
    from . import convert
    liveries = Path(liveries) if liveries else convert.LIVERIES
    names = [name, *dict.fromkeys(part['model'] for part in models[name].get('tiles', {}).get('parts', []))]
    pictures = sorted({part['image'] for each in names for part in models[each].get('decal', [])})
    said = {'models': {each: convert.stated(models[each]) for each in names},
            'pictures': {picture: hashlib.sha256((liveries / picture).read_bytes()).hexdigest() for picture in pictures}}
    return hashlib.sha256(json.dumps(said, sort_keys=True).encode('utf-8')).hexdigest()[:16]


def _catalogued(args):
    """(catalog, its path, what a new entry says of itself): the additions catalog a command enters its work in."""
    import datetime
    from . import catalog
    repo = Path(args.repo); path = repo / args.catalog
    require(path.is_file(), 'The additions catalog is missing: ' + str(path))
    source = Path(args.models).resolve()
    source = source.relative_to(repo.resolve()).as_posix() if source.is_relative_to(repo.resolve()) else source.name
    return catalog.load(path), path, {'madeBy': 'envkit', 'source': source, 'provenance': args.provenance, 'added': datetime.date.today().isoformat()}


PACK_ROOM = 1900 * 2 ** 20  # bytes a pack is filled to: nwn_erf refuses a hak past 2 GiB, and srn_placeable reached it on 2026-11-24


def _home(args, path):
    """Where a built file goes: into its model's pack, but the dark halo every lit model shares into the one pack that
    holds it (`--dark-pack`): the same file in two packs fails repository verification."""
    from . import convert
    return Path(args.repo) / (args.dark_pack if path.stem == convert.HALO_OUT else args.pack) / path.name


def _lit(old, core, lights):
    """`core` with what a script swaps to put the model's lights out; an entry of a model no longer lit forgets its own."""
    for entry in old:
        if lights and 'lights' in entry:
            entry['lights'] = lights  # in its place: taken out and put back it went to the entry's end, and every entry converted again read as changed
        else:
            entry.pop('lights', None)
    return {**core, 'lights': lights} if lights else core


def _cast(old, core, node):
    """`core` with the node of the model that casts its light (`convert.light_lines`), which a script puts out by the
    model's animations; an entry of a model that casts none any more forgets its own."""
    for entry in old:
        if node:
            entry['cast'] = node
        else:
            entry.pop('cast', None)
    return {**core, 'cast': node} if node else core


def _skinned(pack, name):
    """Whether a pack holds the four pictures of a model that others show (`skin`)."""
    return all((Path(pack) / f'{name}{suffix}.dds').is_file() for suffix in ('', '_n', '_s', '_r'))


def _twins(built, chosen, models):
    """[[names]] of the converted models among `chosen` whose colour and relief maps are the same, byte for byte, and
    that each ship their own: pieces built from one picture, of which all but one want a `skin`."""
    import hashlib
    sized, same = {}, {}
    for name in chosen:  # by their sizes first: only maps as large as another model's are read
        files = [Path(built) / name / 'source' / f'{name}{suffix}.dds' for suffix in ('', '_n')]
        if 'skin' not in models[name] and all(path.is_file() for path in files):
            sized.setdefault(tuple(path.stat().st_size for path in files), []).append((name, files))
    for name, files in (one for group in sized.values() if len(group) > 1 for one in group):
        same.setdefault(hashlib.sha256(b''.join(path.read_bytes() for path in files)).hexdigest(), []).append(name)
    return [names for names in same.values() if len(names) > 1]


def _unnamed(pack, name):
    """The pictures a model's shipped materials name that the pack does not hold: its own material's, its lights-out
    one's, its halo's and its embers'."""
    import re
    missing = []
    for stem in (name, f'{name}_o', f'{name}_h', f'{name}_e'):
        material = Path(pack) / f'{stem}.mtr'
        for texture in re.findall(r'(?im)^\s*texture\d\s+(\S+)', material.read_text(encoding='cp1252')) if material.is_file() else ():
            if texture.lower() != 'null' and not (Path(pack) / f'{texture}.dds').is_file() and f'{material.name} names {texture}' not in missing:
                missing.append(f'{material.name} names {texture}')
    return missing


def _unlit(pack, name, built, models):
    """Remove from a pack the light files of a model built again without them, and return their names: a glow map
    left behind would read as a lit model whose entry records no lights. A fence's wire picture goes the same way
    when the model is built again without its fence, and its glass's when it is built again without glass, and its
    embers' without them, and its relief, shine and roughness maps when it is built again to show another model's
    (`skin`). Only the three names of the lights standard, the wire's, the glass's and the embers' pictures and those
    three maps are looked at, and never one that is a model of the set in its own right. The three maps are looked at
    for a model with a skin alone, as pictures alone, and never where the pack holds a model of that name: `ek_x_s`
    is as likely another set's model as the shine of `ek_x` (review, 2026-12-08)."""
    pack = Path(pack); lights = (f'{name}_i', f'{name}_o', f'{name}_h', f'{name}_w', f'{name}_g', f'{name}_e')
    maps = tuple(stem for stem in (f'{name}_n', f'{name}_s', f'{name}_r') if not (pack / f'{stem}.mdl').is_file()) if 'skin' in models.get(name, {}) else ()
    gone = [path for stem in lights + maps if stem not in models for path in sorted(pack.glob(stem + '.*'))
            if path.suffix in (('.mtr', '.dds', '.txi') if stem in lights else ('.dds',)) and not (Path(built) / path.name).is_file()]
    for path in gone:
        path.unlink()
    return [path.name for path in gone]


def _dropped_parts(pack, name, kept, models):
    """Remove from a pack the pictures of the models a group placed when it was installed before and no longer places
    (`convert.part_textures` names them `name`p1 to p9), and return their names: a group built again with fewer parts
    would leave a part's maps behind, and a glow map among them would read as lit with no lights recorded. So with the
    other pages of its picture (`convert.paged`, `name`q2 on), and a placeable's. A part is
    drawn inside the group's tiles and has no model of its own, so a name with a model in the pack (a placeable or a
    group of another set that happens to be called so) is somebody else's and is left alone."""
    from .convert import MAX_PAGES, MAX_PARTS
    pack = Path(pack); stems = [*(f'{name}p{index}' for index in range(1, MAX_PARTS + 1)), *(f'{name}q{index}' for index in range(2, MAX_PAGES ** 2 + 1))]
    gone = [path for stem in stems if stem not in kept and stem not in models
            and not (pack / f'{stem}.mdl').is_file() and not (pack / f'{stem}_t00.mdl').is_file()
            for path in sorted(pack.glob(stem + '*')) if path.suffix in ('.mtr', '.dds', '.txi', '.tga')
            and (path.stem == stem or path.stem.startswith(stem + '_'))]
    for path in gone:
        path.unlink()
    return [path.name for path in gone]


def _entry(old, core, origin, what):
    """An entry for the catalog: one already there keeps what it says of its origin; a new one must name its
    PROVENANCE.md section."""
    if old:
        return core
    require(origin['provenance'], f'{what} is new to the catalog: name its PROVENANCE.md section with --provenance')
    return {**core, **origin}


def _kept(repo, source):
    """Whether a game set is one the repository keeps: a file under it that git does not ignore. An entry naming a
    scratch copy under `output/` would name a file no other checkout has. Where there is no git, or `repo` is no
    repository of its, being there is enough."""
    import shutil
    if not (Path(repo) / source).is_file():
        return False
    return not shutil.which('git') or _run(['git', '-C', repo, 'check-ignore', '-q', '--', source]).returncode != 0


def command_install(args):
    """Put a built tile group into the packs: its files into the shared pack, its records into each tileset named."""
    import shutil
    from . import convert, tile
    models = convert.load_models(args.models); built = Path(args.built) / args.model; repo = Path(args.repo)
    require(args.model in models and models[args.model].get('tiles'), 'The game set gives this model no tiles: ' + args.model)
    made = json.loads((built / 'report.json').read_text(encoding='utf-8')); tiles = models[args.model]['tiles']; shared = repo / args.pack
    # What was built is what the set and the converter make now, or the pack would hold another conversion's files than
    # the repository describes. A build from before builds said what made them is refused with the rest: putting an
    # earlier build back is how a pack came to lag behind its converter (the Ares Depot's reskins, 2026-12-12).
    require(isinstance(made.get('set'), str) and isinstance(made.get('converter'), str),
            f'The build of {args.model} does not say what built it (it is from before builds did): build it again (envkit tiles)')
    require(made['set'] == built_from(models, args.model), f'What the game set makes {args.model} from has changed since this was built (its entry, a model placed in it '
            'or a livery picture): build it again (envkit tiles)')
    require(made['converter'] == converter(), f'The converter has changed since {args.model} was built ({", ".join(CONVERTER)}): build it again (envkit tiles)')
    by = {'built': {'set': made['set'], 'converter': made['converter']}}
    require(shared.is_dir() and (repo / args.dark_pack).is_dir() and all((repo / f'srn_t_{name}' / f'{name}.set').is_file() for name in tiles['sets']),
            'A pack or set file named is missing')
    # Every tileset is worked out before anything is copied or written, so a refusal on one leaves none half done.
    prepared = {name: tile.prepare(repo / f'srn_t_{name}' / f'{name}.set', repo / f'srn_t_{name}' / f'{name}palstd.itp', made, terrain=terrain,
                                   group_name=tiles['group'], label=tiles['label']) for name, terrain in tiles['sets'].items()}
    from . import catalog
    from tools.tilekit import merge  # a set that is part of a merged set: that set is made again, the new group in it (docs/tilesets/<set>/merge.json)
    joined = {name: (tiles['group'], tiles['label']) for name in tiles['sets']}
    merge.named(repo, joined, district=tiles.get('district'))  # refused here, before anything is copied, if a merged set has no such district
    data, record, origin = _catalogued(args)
    numbers = {name: (one['firstTile'], one['group']) for name, one in prepared.items()}
    kept = _kept(repo, origin['source'])
    for name, (first, number) in numbers.items():  # refused here too, before anything is copied, if the catalog says otherwise
        old = [entry for entry in data['tileGroups'] if (entry['tileset'], entry['group']) == (name, number)]
        # A new entry names its set by its place in the repository, and `stale` reads the set there ever after: a set
        # outside it has only a file name to give, and one git ignores is in no other checkout: the group would be told
        # as built from a set that is gone.
        require(old or kept, f'{tiles["group"]} in {name} is new to the catalog: install it from a game set in the repository (and not one git ignores)')
        for entry in old:
            entry.pop('built', None)  # put back last below, after lights the entry may gain
            if kept:  # the set it was built from, which `stale` reads: one outside the repository has only its name, one git ignores is a scratch copy, and the entry keeps the set it had
                entry['source'] = origin['source']
        core = {'tileset': name, 'group': number, 'name': tiles['group'], 'label': tiles['label'], 'rows': made['rows'], 'columns': made['columns'],
                'tiles': [first + index for index in range(len(made['tiles']))], 'models': [one['model'] for one in made['tiles']], 'pack': args.pack}
        require(name in data['baseline']['tilesets'], f'The catalog has no baseline for {name}: add its imported tile and group counts first')
        # Each lit material the tiles show: the group's own and each placed model's; one is stated alone, as before parts were.
        lit = convert.all_lights(convert.shown_textures(args.model, made), built / 'shared')
        catalog.put_group(data, {**_entry(old, _lit(old, core, lit), origin, f'{tiles["group"]} in {name}'), **by})  # what built it, last
    copied = []
    for one in made['tiles']:
        copied += [shutil.copyfile(built / 'compiled' / f'{one["model"]}.mdl', shared / f'{one["model"]}.mdl'),
                   shutil.copyfile(built / 'source' / f'{one["model"]}.wok', shared / f'{one["model"]}.wok')]
    copied += [shutil.copyfile(path, shared / path.name) for path in sorted((built / 'source').glob('*.tga'))]  # area-map pictures and the lid's texture
    # The lights-out set goes with the tiles as it goes with a placeable: one standard for whoever scripts them.
    copied += [shutil.copyfile(path, _home(args, path)) for path in sorted((built / 'shared').iterdir())]
    shown = convert.shown_textures(args.model, made); removed = [name for texture in shown for name in _unlit(shared, texture, built / 'shared', models)]
    removed += _dropped_parts(shared, args.model, set(shown), models)
    placed = {name: tile.commit(one) for name, one in prepared.items()}
    catalog.save(record, data)
    merged = merge.refresh(repo, joined, district=tiles.get('district'))
    print(json.dumps({'files': len(copied), 'removed': removed, 'sets': placed, 'merged': merged}), flush=True)


def stale(repo, base='origin/main', catalog_path='docs/additions/catalog.json'):
    """The tile groups whose files in the packs are not what the repository now makes: [what is wrong].

    Every group whose catalog entry says what built it (`built`) is held to its game set as it stands: what the set
    makes it from (`built_from`) is what its build was made from. That needs no history. The set and its livery
    pictures are read in `repo`, not in the checkout this runs from, and a set that cannot be read there (a picture
    gone, say) is listed with what the reader said of it.

    A group this branch installs is held to the converter too: it was built by the checkout's, or by that of any
    commit of the branch from its last own change to the converter on; a change to it in the working tree, not yet
    committed, is the last, and only the checkout's will do. A merge of the base moves the converter and
    asks no rebuild; only the branch's own changes do. A group is the branch's when its entry differs from the one at
    the branch's merge base with `base` and from the one `base` has now (on a pull request's merge commit, where the
    branch is the second parent, the groups the base gained since the branch left it are the base's). A change to
    the converter made by hand inside a merge commit is not seen as the branch's own. A repository without `base`
    is not held to the converter at all: the continuous integration's sparse checkouts have none, so this half is a
    step before the pull request (`envkit stale`)."""
    import re
    from . import convert
    repo = Path(repo)
    if not (repo / catalog_path).is_file():
        return []
    named = Path(catalog_path)  # as git names it: an absolute path shows nothing at a commit, and every group would count as the branch's own
    if named.is_absolute() and named.resolve().is_relative_to(repo.resolve()):
        named = named.resolve().relative_to(repo.resolve())
    liveries = repo / 'tools' / 'envkit' / 'sets' / 'liveries'  # the repository's own pictures, not those of the checkout this runs from
    now = [entry for entry in json.loads((repo / catalog_path).read_text(encoding='utf-8'))['tileGroups'] if 'built' in entry]
    found, sets = [], {}
    # The set is read against the pictures of the repository asked about (`load_models` looks for each decal's in
    # `convert.LIVERIES`): one that has a livery picture this checkout lacks would be refused as a set.
    kept = convert.LIVERIES; convert.LIVERIES = liveries  # with no such folder there, a set that names a picture is told as one that cannot be read
    try:
        for entry in now:
            name = re.sub(r'_t\d\d$', '', entry['models'][0]); what = f"{entry['name']} in {entry['tileset']}"
            if entry['source'] not in sets:
                path = repo / entry['source']
                try:
                    sets[entry['source']] = convert.load_models(path) if path.is_file() else None
                except ValueError as refused:  # a set that cannot be read (a livery picture gone, say) is told with the rest, not instead of them
                    sets[entry['source']] = str(refused)
            models = sets[entry['source']]
            if isinstance(models, str):
                found.append(f"{what}: {entry['source']} cannot be read, so what it makes the group from cannot be told: {models}")
            elif models is None or name not in models:
                found.append(f"{what} was built from {name} of {entry['source']}, which is no longer there")
            elif built_from(models, name, convert.LIVERIES) != entry['built']['set']:
                found.append(f"what {entry['source']} makes {what} from has changed since it was built (the entry of {name}, a model placed in it or a livery picture): "
                             'build it again (envkit tiles) and install it')
    finally:
        convert.LIVERIES = kept

    def git(*words):  # (whether it failed, what it said)
        ran = _run(['git', '-C', repo, *words]); return ran.returncode != 0, ran.stdout
    import shutil
    if not shutil.which('git') or git('rev-parse', '--verify', '--quiet', base + '^{commit}')[0]:
        return found
    parents = git('rev-list', '--parents', '-1', 'HEAD')[1].decode().split()[1:]
    merged = len(parents) == 2 and not git('merge-base', '--is-ancestor', parents[0], base)[0]  # a pull request's merge commit
    head = parents[1] if merged else 'HEAD'
    start = git('merge-base', base, head)[1].decode().strip()
    if not start:
        return found

    def listed(commit):  # the groups of the catalog at a commit, by tileset and number
        failed, shown = git('show', f'{commit}:{named.as_posix()}')
        return {(entry['tileset'], entry['group']): entry for entry in ([] if failed else json.loads(shown.decode('utf-8'))['tileGroups'])}
    before, theirs = listed(start), listed(base)
    mine = [entry for entry in now if entry not in (before.get((entry['tileset'], entry['group'])), theirs.get((entry['tileset'], entry['group'])))]
    current = converter(lambda name: (repo / name).read_bytes())
    if all(entry['built']['converter'] == current for entry in mine):
        return found
    at = lambda commit: converter(lambda name: git('show', f'{commit}:{name}')[1])
    if current != at('HEAD'):  # changed here and not yet committed: that is the branch's last change, and only a build since is by it
        good, last = {current}, 'in the working tree, uncommitted'
    else:
        own = git('log', '--no-merges', '--first-parent', '--format=%H', f'{start}..{head}', '--', *CONVERTER)[1].decode().split()
        if not own:
            return found  # only the base moved the converter
        since = [own[0], *git('rev-list', '--first-parent', f'{own[0]}..{head}')[1].decode().split()]
        good, last = {current, *(at(commit) for commit in since)}, own[0][:9]
    return found + [f"{entry['name']} in {entry['tileset']} was built by converter {entry['built']['converter']}, before this branch last changed the converter "
                    f"({last}): build it again (envkit tiles) and install it" for entry in mine if entry['built']['converter'] not in good]


def command_stale(args):
    """Tell of the tile groups whose files are not what the set and, for this branch's own, the converter now make; fails if there are any."""
    found = stale(args.repo, args.base, args.catalog)
    print(json.dumps({'base': args.base, 'converter': converter(lambda name: (Path(args.repo) / name).read_bytes()), 'stale': found}), flush=True)
    require(not found, '; '.join(found))


def command_placeables(args):
    """Put converted models into the placeable pack and give each a row in the placeables table. Models that all have
    their rows already are converted again in place: their files are replaced and the table is left as it is but for
    each row's light and sound, which follow the game set. A slab on the ground whose set does not say whether it is
    walked across is refused (`blocksLow`)."""
    import shutil
    from . import convert, placeables
    models = convert.load_models(args.models); built, repo = Path(args.built), Path(args.repo); pack, table = repo / args.pack, repo / args.table
    unknown = [name for name in args.model if not models.get(name, {}).get('placeable')]
    require(not unknown, 'The game set gives these no placeable row: ' + ', '.join(unknown))
    chosen = {name: model['placeable'] for name, model in models.items() if model.get('placeable') and (not args.model or name in args.model)}
    require(chosen and pack.is_dir() and (repo / args.dark_pack).is_dir() and table.is_file(), 'No model to register, or the pack or table is missing')
    missing = [name for name in chosen if not (built / name / 'compiled' / f'{name}.mdl').is_file()]
    require(not missing, 'Convert these first (envkit game): ' + ', '.join(missing))
    # A light is measured from the model when it is converted (`convert.placeable`, LIGHT_NEAR). A light moved in the
    # game set since, or given to a model converted before it had one, would go into the table unmeasured.
    told = lambda name: json.loads(report.read_text(encoding='utf-8')) if (report := built / name / 'report.json').is_file() else {}
    moved = [name for name, placed in chosen.items() if placed.get('light') and told(name).get('lightAt') != [float(value) for value in placed['light']['at']]]
    require(not moved, 'Convert these again (envkit game): their light is not the one their conversion measured from the model: ' + ', '.join(moved))
    # A light is a node of the model since 2026-12-17 (`convert.light_lines`) and the row names none: a model converted
    # before that has no node, and would go into the pack dark.
    dark = [name for name, placed in chosen.items() if placed.get('light') and told(name).get('lightNode') != convert.light_node(name)]
    require(not dark, 'Convert these again (envkit game): their conversion gave them no light node: ' + ', '.join(dark))
    # The node is in the compiled model, which is copied as it is: a colour changed in the game set since, or a light
    # taken out of it, would ship the old light, the second with no `cast` in the catalog to say so. The set's digest
    # does not tell either, since it leaves out what a set says of the row (review of PR 275, 2026-12-17).
    other = [name for name, placed in chosen.items() if placed.get('light') and told(name).get('lightColour') != placed['light']['colour']]
    require(not other, 'Convert these again (envkit game): their light was converted in another colour than the game set states: ' + ', '.join(other))
    left = [name for name, placed in chosen.items() if not placed.get('light') and told(name).get('lightNode')]
    require(not left, 'Convert these again (envkit game): they were converted with a light the game set no longer states: ' + ', '.join(left))
    # A slab on the ground left a block is told in its report (`blocksLow`) and by a note that a long run scrolls past:
    # the Talismonger ritual circle was packed as a block 2.6 metres across (2026-12-04). It is decided before it has a row.
    # What ships is the collision file of the conversion, so the set and the conversion agree on whether it is walked across:
    # `underfoot` stated after converting would register the block it was to do away with.
    stale = [name for name in chosen if bool(told(name).get('underfoot')) != bool(models[name].get('underfoot'))]
    require(not stale, 'Convert these again (envkit game): their set and their conversion differ on whether they are laid underfoot: ' + ', '.join(stale))
    # The same holds of all a set says of converting a model (`walkUnder`, `fire`, `height`, `lit`, ...): a conversion that
    # recorded its entry (`convert.stated`; older ones did not) is held to it.
    changed = [name for name in chosen if 'set' in told(name) and told(name)['set'] != convert.stated(models[name])]
    require(not changed, 'Convert these again (envkit game): their game set entry has changed since they were converted: ' + ', '.join(changed))
    slabs = [name for name in chosen if 'blocksLow' in told(name) and 'underfoot' not in models[name]]
    require(not slabs, 'These are slabs on the ground no higher than the knee and blocks to walk round: state "underfoot": true in the game set for one that is '
            'walked across (and convert it again) or false for one that is meant to block: ' + ', '.join(slabs))
    # A model that shows another's pictures (`skin`) is nothing without them: the other is registered with it or is in the pack.
    bare = [name for name in chosen if 'skin' in models[name] and models[name]['skin'] not in chosen and not _skinned(pack, models[name]['skin'])]
    require(not bare, 'Register the models whose pictures these show (skin) with them or before them: ' + ', '.join(bare))
    # Pieces built from one picture ship it once: the bar's 32 pieces were registered with 8 pictures 32 times (2026-12-08).
    import sys
    for names in _twins(built, chosen, models):
        print(f'note: {", ".join(names)} have the same colour and relief maps: state "skin": "{names[0]}" for the others in the game set and convert them again, '
              'so that the pack holds the pictures once', file=sys.stderr, flush=True)
    text = table.read_bytes().decode('cp1252'); there = placeables.rows(text)
    require(all(name in there for name in chosen) or not any(name in there for name in chosen), 'Some of these models have rows and some have none: register them apart')
    if all(name in there for name in chosen):
        rows = {name: there[name] for name in chosen}
        text = placeables.lights(text, {name: None for name in chosen})  # a light is a node of the model: its row names none
        text = placeables.sounded(text, {name: placed['sound'] for name, placed in chosen.items() if 'sound' in placed})  # and a sound: a row number is all a placed object holds
    else:
        text, rows = placeables.register(text, [{'model': name, **{key: value for key, value in placed.items() if key != 'light'}} for name, placed in chosen.items()])
    written = game_bytes(text, table.name)  # refused here, not after the copying, if a label has a character the game lacks
    coming = {_home(args, path): path.stat().st_size for name in chosen for path in [built / name / 'compiled' / f'{name}.mdl', *(built / name / 'source').iterdir()]
              if path.suffix in ('.mdl', '.pwk', '.mtr', '.dds', '.txi') and (path.suffix != '.mdl' or path.parent.name == 'compiled')}
    size = sum(path.stat().st_size for path in pack.iterdir() if path.is_file() and path not in coming) + sum(size for path, size in coming.items() if path.parent == pack)
    require(size <= PACK_ROOM, f'{args.pack} would hold {size / 2 ** 20:,.0f} MiB with these models and a hak is not built past 2 GiB (nwn_erf): '
            f'put them into another pack (--pack) or make room, {PACK_ROOM / 2 ** 20:,.0f} MiB being the most a pack is filled to')
    from . import catalog
    data, record, origin = _catalogued(args)
    for name, row in rows.items():  # refused here, before anything is copied, if the catalog says otherwise
        old = [entry for entry in data['placeables'] if entry['row'] == row]; label = placeables.PREFIX + chosen[name]['label']
        # Converting again leaves the table as it is, so the label it gave the row stands too.
        require(not old or old[0]['label'] == label, f'Row {row} is labelled otherwise in the catalog: a label is changed by hand, in the table and the catalog together')
        # Converted again into another pack than its own, a model would have files in two and an entry naming the wrong one.
        require(not old or old[0].get('pack', args.pack) == args.pack, f'{name} (row {row}) is in {old[0].get("pack") if old else None} in the catalog, not {args.pack}: '
                'name its pack with --pack; a model changes pack by hand, its files and its entry together')
        core = _lit(old, {'row': row, 'model': name, 'label': label, 'pack': args.pack}, convert.all_lights(convert.shown_textures(name, {'pages': told(name).get('pages', [])}), built / name / 'source'))
        core = _cast(old, core, convert.light_node(name) if chosen[name].get('light') else None)
        catalog.put_placeable(data, _entry(old, core, origin, name))
    copied, removed = 0, []
    for name in chosen:
        shown = [name, *told(name).get('pages', [])]; removed += [gone for texture in shown for gone in _unlit(pack, texture, built / name / 'source', models)]
        removed += _dropped_parts(pack, name, {*shown, *(f'{name}p{index}' for index in range(1, convert.MAX_PARTS + 1))}, models)  # its pages alone: it has no parts
        shutil.copyfile(built / name / 'compiled' / f'{name}.mdl', pack / f'{name}.mdl'); copied += 1
        for path in sorted((built / name / 'source').iterdir()):
            if path.suffix in ('.pwk', '.mtr', '.dds', '.txi'):
                shutil.copyfile(path, _home(args, path)); copied += 1
    table.write_bytes(written); catalog.save(record, data)  # `record`, not a name the copying above uses
    print(json.dumps({'rows': rows, 'files': copied, 'removed': removed}), flush=True)


def _run(arguments):
    import subprocess
    return subprocess.run([str(value) for value in arguments], capture_output=True, timeout=300, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def _tool(name):
    from tools.phenotypes import tool_runtime
    return tool_runtime.tool(name)


def _gff(scratch):
    """(read, write) of GFF files as nwn_gff's JSON; `scratch` holds what is being written."""
    gff = str(_tool('nwn_gff'))

    def read(source):
        result = _run([gff, '-i', source, '-k', 'json'])
        require(result.returncode == 0, f'{Path(source).name} could not be read: ' + result.stderr.decode(errors='replace')[-300:])
        return json.loads(result.stdout)

    def write(document, target):
        staged = Path(scratch) / (Path(target).name + '.json'); staged.write_text(json.dumps(document), encoding='utf-8')
        result = _run([gff, '-i', staged, '-l', 'json', '-o', target, '-k', 'gff'])
        require(result.returncode == 0, f'{Path(target).name} could not be written: ' + result.stderr.decode(errors='replace')[-300:])
    return read, write


def _palette(game, shelf, data, named, scratch, read):
    """The standard palette: the game's own, the catalogued placeables' blueprints and the library's (`named`)."""
    from . import blueprints, library, placeables
    stock = _run([_tool('nwn_resman_cat'), '--root', game, blueprints.PALETTE])
    require(stock.returncode == 0 and stock.stdout, "The game's own placeable palette could not be read from " + str(game))
    (Path(scratch) / 'stock.itp').write_bytes(stock.stdout)
    ours = [{'resref': entry['blueprint'], 'name': entry['label'].removeprefix(placeables.PREFIX), 'category': entry['category']}
            for entry in data['placeables'] if entry.get('blueprint')]
    return blueprints.palette(read(shelf / blueprints.SKELETON), read(Path(scratch) / 'stock.itp'), ours + library.listed(named))


def command_blueprints(args):
    """Give every envkit placeable of a game set a blueprint in its pack and rebuild the standard palette (in `--palette-pack`), so
    the Toolset offers them on the Standard tab. Needs the game: the palette is the game's own with these added."""
    import tempfile
    from . import blueprints, catalog, convert, library, placeables
    models = convert.load_models(args.models); repo = Path(args.repo); pack = repo / args.pack; record = repo / args.catalog
    shelf = repo / args.palette_pack  # never the blueprints' pack by default: a second palette there would be one too many; the palette is one file for every placeable of the module, so it stays in one pack
    require(pack.is_dir() and shelf.is_dir() and record.is_file(), 'The pack, the palette\'s pack or the additions catalog is missing: ' + ', '.join(map(str, (pack, shelf, record))))
    data = catalog.load(record)
    with tempfile.TemporaryDirectory() as scratch:
        read, write = _gff(scratch); made = {}
        for entry in data['placeables']:
            placed = models.get(entry['model'], {}).get('placeable')
            if placed is None or 'category' not in placed:
                continue
            require(entry.get('pack', args.pack) == args.pack, f'{entry["model"]} is in {entry.get("pack")} in the catalog, not {args.pack}: name its pack with --pack '
                    '(a blueprint goes beside its model)')
            static = placed.get('static', not convert.scripted(models[entry['model']]))
            made[entry['model']] = blueprints.blueprint(entry['model'], entry['row'], entry['label'].removeprefix(placeables.PREFIX), placed['category'], static=static,
                                                        comment='envkit: ' + entry['source'])
            catalog.put_placeable(data, {**entry, 'blueprint': entry['model'], 'category': placed['category']})
        named = library.load(repo / library.PATH) if (repo / library.PATH).is_file() else []
        palette = _palette(args.game, shelf, data, named, scratch, read)
        for model, document in made.items():  # every blueprint and the palette are worked out before the first is written
            write(document, pack / f'{model}.utp')
        write(palette, shelf / blueprints.PALETTE)
    catalog.save(record, data)
    print(json.dumps({'blueprints': list(made), 'palette': len(blueprints.listing(palette))}), flush=True)


def _owned(stem, model, others):
    """Whether a pack file of this stem is `model`'s: named as it, or as it with a suffix (`_n`, `_o`, `_t00`), and
    not as another known model whose own name begins the same way (`ek_bar` beside `ek_bar_end`)."""
    if stem != model and not stem.startswith(model + '_'):
        return False
    return not any(len(other) > len(model) and (stem == other or stem.startswith(other + '_')) for other in others)


def command_withdraw(args):
    """Take models that were never published out of the pack: their rows leave the placeables table and the rows
    after them move down, their catalog entries and files go, and the blueprints and the palette are written again
    (`command_blueprints`), since a moved row's blueprint names its row; a moved row of another game set has its
    blueprint's row rewritten in place. A model is first taken out of its game set
    by hand, which is the decision; a published row is refused (`placeables.withdraw`). `--base` names what is
    published: the table at that git revision as this checkout has it, so the base is fetched first. Its commit and
    date are told with the result, and so is any tileset names file that still lists a withdrawn blueprint."""
    import tempfile
    from . import catalog, convert, placeables
    models = convert.load_models(args.models); repo = Path(args.repo); pack, table, record = repo / args.pack, repo / args.table, repo / args.catalog
    require(args.model, 'Name the models to withdraw (--model)')
    still = [name for name in args.model if name in models]
    require(not still, 'Take these out of the game set first, or the next `placeables` gives them rows again: ' + ', '.join(still))
    require(pack.is_dir() and table.is_file() and record.is_file(), 'The pack, the table or the additions catalog is missing')
    # Asked before anything is written: the blueprints are written again at the end, and a run that stopped there
    # could not be taken up by this command, the model being gone from the table by then.
    require(Path(args.game).is_dir() and (repo / args.palette_pack).is_dir(), f'The game folder ({args.game}) or the palette\'s pack ({args.palette_pack}) is missing')
    shown = _run(['git', '-C', repo, 'show', f'{args.base}:{Path(args.table).as_posix()}'])
    require(shown.returncode == 0, f'The published table could not be read at {args.base}: ' + shown.stderr.decode(errors='replace')[-300:])
    dated = _run(['git', '-C', repo, 'log', '-1', '--format=%h %cs', args.base])  # which table "published" was read from: a base not fetched lately is an old one
    published = shown.stdout.decode('cp1252'); text = table.read_bytes().decode('cp1252'); data = catalog.load(record); taken = {}; shifted = set()
    first = placeables.rows(text)  # told as the table had them: a second model's row has moved by the time it is taken out
    for name in args.model:
        text, row, moved = placeables.withdraw(text, name, published); taken[name] = first[name]; shifted |= set(moved)
        entries = [entry for entry in data['placeables'] if entry['model'] == name]
        require(len(entries) == 1 and entries[0]['row'] == row, f'{name} is not in the catalog at row {row}: the table and the catalog disagree (envkit packed)')
        require(entries[0].get('pack', args.pack) == args.pack, f'{name} is in {entries[0].get("pack")} in the catalog, not {args.pack}: name its pack with --pack')
        data['placeables'] = [{**entry, 'row': moved.get(entry['model'], entry['row'])} for entry in data['placeables'] if entry['model'] != name]
    written = game_bytes(text, table.name); data = catalog.checked(data)  # before the first write: a catalog refused after the table was written would leave the two apart
    others = set(models) | {entry['model'] for entry in data['placeables']} | {model.lower() for group in data['tileGroups'] for model in group.get('models', [])}
    gone = sorted(path for path in pack.iterdir() if path.is_file() and any(_owned(path.stem.lower(), name, others) for name in args.model))
    # A names file that still lists a withdrawn blueprint fails its kit's tests (tilekit.test_names): said here, changed by hand.
    listed = sorted({path.relative_to(repo).as_posix() for path in repo.glob('docs/tilesets/*/names.json') for name in args.model
                     if f'"resref": "{name}"' in path.read_text(encoding='utf-8-sig')})
    # A moved row of another game set: `command_blueprints` writes this set's blueprints only, so its blueprint is given its new row here.
    foreign = {repo / entry.get('pack', args.pack) / f'{entry["blueprint"]}.utp': entry['row'] for entry in data['placeables']
               if entry['model'] in shifted and entry['model'] not in models and entry.get('blueprint')}
    lost = sorted(path.relative_to(repo).as_posix() for path in foreign if not path.is_file())
    require(not lost, 'The blueprints of these moved rows are missing, so they could not be given their new rows: ' + ', '.join(lost))
    with tempfile.TemporaryDirectory() as scratch:
        read, write = _gff(scratch) if foreign else (None, None); again = {}
        for path, row in foreign.items():  # all read and given their rows before the first write
            document = read(path); require(isinstance(document.get('Appearance'), dict), f'{path.name} states no row (Appearance), so it could not be given its new one')
            document['Appearance']['value'] = row; again[path] = document
        table.write_bytes(written); catalog.save(record, data)
        for path in gone:
            path.unlink()
        done = []
        try:
            for path, document in again.items():
                write(document, path); done.append(path)
        except Exception as failure:  # said with what finishes the job, as for this set's blueprints below
            left = ', '.join(sorted(path.relative_to(repo).as_posix() for path in again if path not in done))
            raise ValueError(f'The props are withdrawn, but these blueprints of other game sets still state their old rows ({failure}): {left}. '
                             'Run `envkit blueprints` with the game set of each, and with this one') from failure
    print(json.dumps({'withdrawn': taken, 'removed': [path.name for path in gone], 'rowsRewritten': sorted(path.name for path in foreign), 'publishedAt': f'{args.base} ' + dated.stdout.decode(errors='replace').strip(),
                      'stillListedIn': listed}), flush=True)
    try:
        command_blueprints(args)  # the moved rows' blueprints name their old rows until this has run
    except Exception as failure:
        raise ValueError(f'The props are withdrawn, but the blueprints were not written again ({failure}): run `envkit blueprints` with the same --models and --game, '
                         'or the moved rows\' blueprints name their old rows') from failure


def packed(models, source, text, data, pack, *, read=None, palette=None, built=None, home=None, own=None):
    """[what is wrong] with a game set's placeables as the repository holds them: each model's row, label and sound in the
    table (`text`), its catalog entry (`data`), its model and blueprint in `pack`, and with `read` (a GFF reader) the
    row and name its blueprint states, with `palette` ({resref: category}) its place there, and with `built`
    (folders `game` converted into, the last that holds a model being its latest; `home` says where a built file
    ships) the bytes of every file against that conversion. Also a catalog entry of this set with no model in it, and a file in the pack under the set's common
    prefix (`own`, or what its models' names all begin with) that is no known model's. Written from the checks made by hand on Happenstance's 33 props (2026-12-04)."""
    import os
    from . import convert, placeables
    pack = Path(pack); wrong = []; rows = placeables.listed(text); sounds = placeables.sounds(text); lights = placeables.lit(text); entries = {entry['model']: entry for entry in data['placeables']}
    placed = {name: model['placeable'] for name, model in models.items() if model.get('placeable')}
    for name, said in placed.items():
        label = placeables.PREFIX + said['label']; row = rows.get(name); entry = entries.get(name)
        if row is None:
            wrong.append(f'{name}: no row in the table'); continue
        if row[1] != label:
            wrong.append(f'{name}: row {row[0]} is labelled {row[1]}, the game set says {label}')
        if 'sound' in said and sounds.get(name) != said['sound']:  # the table takes a set's sound only when the model is registered again (`command_placeables`) or by `envkit sounds`
            wrong.append(f'{name}: row {row[0]} sounds as row {sounds.get(name)} of placeableobjsnds.2da, the game set says {said["sound"]}')
        # A cast light is a node of the model (`convert.light_lines`): a row that names one lights the prop twice, with a
        # flare, and from where its offset lies however a static prop is turned (docs/envkit/lights.md).
        if name in lights:
            wrong.append(f'{name}: row {row[0]} names a light ({lights[name]}): a light is a node of the model, and its row names none (envkit relight)')
        node = convert.light_node(name) if said.get('light') else None; model_file = pack / f'{name}.mdl'
        held = model_file.read_bytes() if model_file.is_file() else None; has_node = held is not None and convert.light_node(name).encode('ascii') in held
        if held is not None and has_node != bool(node):
            wrong.append(f'{name}: its model in {pack.name} has ' + ('no light node and the game set states a light (envkit relight, or convert it again)' if node else 'a light node and the game set states no light (convert it again)'))
        elif node and has_node:
            # The node's name says a light is there, not which: one moved or recoloured in the set since would stay as
            # it was in the pack with nothing said (review of PR 275, 2026-12-17).
            other = [what for what, mark in zip(('place', 'colour'), convert.light_marks(said['light'])) if mark not in held]
            if other:
                wrong.append(f'{name}: its model in {pack.name} casts a light of another {" and ".join(other)} than the game set states (envkit relight, or convert it again)')
        if entry is not None and entry.get('cast') != node:
            wrong.append(f'{name}: the catalog says it casts {entry.get("cast")}, not {node}')
        if 'skin' in models[name] and not _skinned(pack, models[name]['skin']):
            wrong.append(f'{name}: shows the pictures of {models[name]["skin"]} (skin), which {pack.name} does not hold')
        # What its shipped materials name, whatever the set says now: a model registered alone after its set changed left
        # another's material naming maps that had gone with it (review, 2026-12-08).
        wrong += [f'{name}: {one}, which {pack.name} does not hold' for one in _unnamed(pack, name)]
        if entry is None:
            wrong.append(f'{name}: not in the catalog'); continue
        for key, value in (('row', row[0]), ('label', label), ('pack', pack.name)) + ((('category', said['category']),) if 'category' in said else ()):
            if entry.get(key, pack.name if key == 'pack' else None) != value:
                wrong.append(f'{name}: the catalog says {key} {entry.get(key)}, not {value}')
        if not (pack / f'{name}.mdl').is_file():
            wrong.append(f'{name}: no model in {pack.name}')
        if 'category' in said:
            sheet = pack / f'{name}.utp'
            if not sheet.is_file():
                wrong.append(f'{name}: no blueprint in {pack.name}')
            elif read is not None:
                try:  # a blueprint that cannot be read is one thing wrong, and the rest are still checked
                    document = read(sheet); stated = (document['Appearance']['value'], document['TemplateResRef']['value'], document['PaletteID']['value'])
                except (ValueError, KeyError, TypeError) as failure:
                    wrong.append(f'{name}: its blueprint could not be read ({failure})'); stated = None
                if stated is not None and stated != (row[0], name, said['category']):
                    wrong.append(f'{name}: its blueprint states row, name and category {stated}, not {(row[0], name, said["category"])}')
                # A prop given lit parts, a fire or a light after its blueprint was made kept a static one, which no
                # script reaches: four desks of the furnishings, two of them casting a light (review of PR 275, 2026-12-18).
                static = (document.get('Static') or {}).get('value') if stated is not None else None; wanted = said.get('static', not convert.scripted(models[name]))
                if static is not None and bool(static) != bool(wanted):
                    wrong.append(f'{name}: its blueprint is {"" if static else "not "}static, and the game set makes it {"" if wanted else "not "}static (envkit blueprints)')
            if palette is not None and palette.get(name) != said['category']:
                wrong.append(f'{name}: the palette lists it under {palette.get(name)}, not {said["category"]}')
        if built:
            holds = [Path(folder) / name for folder in built if (Path(folder) / name / 'compiled' / f'{name}.mdl').is_file()]
            if not holds:
                wrong.append(f'{name}: converted in none of the folders given')
            else:  # the last folder named that holds it: the latest conversion
                folder = holds[-1]; made = [folder / 'compiled' / f'{name}.mdl', *(path for path in sorted((folder / 'source').glob('*')) if path.suffix in ('.pwk', '.mtr', '.dds', '.txi'))]
                # A model given its node by `envkit relight` was compiled again from the pack's own, and is no longer
                # the bytes of a conversion made before lights were nodes: its triangles were held to the pack's then
                # (`relight.differences`), and its other files are compared as ever (review of PR 275, 2026-12-17).
                report = folder / 'report.json'; before_nodes = report.is_file() and not json.loads(report.read_text(encoding='utf-8')).get('lightNode')  # no report says nothing of when: the model is compared
                if node and has_node and before_nodes:
                    made = made[1:]
                differ = [path.name for path in made if not (shipped := (home(path) if home else pack / path.name)).is_file() or shipped.read_bytes() != path.read_bytes()]
                if differ:
                    wrong.append(f'{name}: the pack does not hold these as {folder.parent} converted them: ' + ', '.join(differ))
    wrong += [f'{entry["model"]}: catalogued from this set (row {entry["row"]}) and not in it' for entry in data['placeables'] if entry.get('source') == source and entry['model'] not in placed]
    prefix = own or (os.path.commonprefix(list(placed)) if len(placed) > 1 else '')  # what the set's names begin with: `ek_hs_`
    if own or len(prefix) >= 4:  # found from the names, it must be long enough to be the set's own and not the kit's (`ek_`)
        wrong += [f'{resref}: listed in the palette and not catalogued' for resref in sorted(palette or {}) if resref.startswith(prefix) and resref not in entries]
        known = set(models) | set(entries) | {convert.HALO_OUT}
        parts = {f'{name}p{index}' for name in models for index in range(1, convert.MAX_PARTS + 1)} | {f'{name}q{index}' for name in models for index in range(2, models[name].get('pages', 0) ** 2 + 1)}
        parts |= {f'{name}q{index}' for name in set(entries) - set(models) for index in range(2, convert.MAX_PAGES ** 2 + 1)}  # another set's, whose pages are not known here
        stray = sorted({path.name for path in pack.iterdir() if path.is_file() and path.stem.lower().startswith(prefix)
                        and not any(_owned(path.stem.lower(), name, ()) for name in known | parts)})
        wrong += [f'{name}: a file in {pack.name} that is no known model\'s' for name in stray]
    return wrong


def command_sounds(args):
    """Give each of a game set's placeables that has a row the sound its set states (`placeables.sounded`). A placed
    object holds only its row's number, so a published row's sound may be corrected; this does it without the built
    model `envkit placeables` wants (twenty-four published rows were set by one-off scripts, 2026-12-05)."""
    from . import convert, placeables
    models = convert.load_models(args.models); table = Path(args.repo) / args.table
    require(table.is_file(), 'The placeables table is missing: ' + str(table))
    unknown = [name for name in args.model if not models.get(name, {}).get('placeable')]
    require(not unknown, 'The game set gives these no placeable row: ' + ', '.join(unknown))
    text = table.read_bytes().decode('cp1252'); there = placeables.rows(text); before = placeables.sounds(text)
    wanted = {name: model['placeable']['sound'] for name, model in models.items()
              if model.get('placeable') and 'sound' in model['placeable'] and name in there and (not args.model or name in args.model)}
    missing = [name for name in args.model if name not in there]
    require(not missing, 'These have no row yet (envkit placeables): ' + ', '.join(missing))
    changed = {name: [before.get(name), sound] for name, sound in wanted.items() if before.get(name) != sound}
    if changed:
        table.write_bytes(game_bytes(placeables.sounded(text, wanted), table.name))
    print(json.dumps({'table': args.table, 'changed': changed}, indent=1), flush=True)


def command_packed(args):
    """Check a game set's placeables as the repository holds them (`packed`) and fail where anything is wrong. The
    blueprints and the palette are read with nwn_gff; `--built` also compares every shipped file with a conversion."""
    import tempfile
    from . import blueprints, catalog, convert, placeables
    models = convert.load_models(args.models); repo = Path(args.repo); pack, table, record = repo / args.pack, repo / args.table, repo / args.catalog
    require(pack.is_dir() and table.is_file() and record.is_file(), 'The pack, the table or the additions catalog is missing')
    data, _, origin = _catalogued(args)
    with tempfile.TemporaryDirectory() as scratch:
        read, _ = _gff(scratch); shelf = repo / args.palette_pack / blueprints.PALETTE; listed = shelf.is_file()
        wrong = packed(models, origin['source'], table.read_bytes().decode('cp1252'), data, pack, read=read,
                       palette=blueprints.listing(read(shelf)) if listed else None, built=args.built, home=lambda path: _home(args, path))
    if not listed:  # no palette read is no palette checked: never a pass
        wrong.append(f'the standard palette is not at {Path(args.palette_pack, blueprints.PALETTE).as_posix()}, so no place in it was checked (--palette-pack)')
    placed = sum(1 for model in models.values() if model.get('placeable'))
    print(json.dumps({'models': placed, 'problems': wrong}, indent=1), flush=True)
    require(not wrong, f'{len(wrong)} things are wrong with the packed props of {Path(args.models).name}')


def command_library(args):
    """Write what the placeable library says: the labels of the placeables table, a blueprint for each entry and the
    standard palette (`library`), and take back the blueprints it wrote for entries since removed (`library.WRITTEN`).
    Everything is worked out before the first file is written."""
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    from . import blueprints, catalog, library
    repo = Path(args.repo); shelf = repo / args.palette_pack; table = repo / args.table; entries = library.load(repo / library.PATH); data = catalog.load(repo / args.catalog)
    text = library.relabelled(table.read_bytes().decode('cp1252'), entries).encode('cp1252'); names = {entry['blueprint'] for entry in entries}
    taken = names & {path.stem.lower() for folder in repo.glob('srn_*') if folder != shelf for path in folder.glob('*.utp')}
    require(not taken, 'Other packs hold blueprints of these names: ' + ', '.join(sorted(taken)[:5]))
    require(shelf.resolve() == (repo / 'srn_placeable').resolve(), 'The record of written blueprints (' + library.WRITTEN + ') is of srn_placeable alone')
    gone = library.stale(repo, entries)
    with tempfile.TemporaryDirectory() as scratch:
        read, write = _gff(scratch); palette = _palette(args.game, shelf, data, entries, scratch, read)
        found = _run([_tool('nwn_resman_grep'), '--root', args.game, '--no-ovr', '-p', '.utp']).stdout.decode(errors='replace').split()
        own = {Path(one).stem.lower() for one in found if one.lower().endswith('.utp')}; require(own, 'The blueprints of the game could not be listed from ' + str(args.game))
        require(not own & names, 'The game has blueprints of these names: ' + ', '.join(sorted(own & names)[:5]))

        def one(entry):
            staged = Path(scratch) / f'{entry["blueprint"]}.utp'; write(blueprints.blueprint(entry['blueprint'], entry['row'], entry['name'], entry['category']), staged)
            return staged.name, staged.read_bytes()
        with ThreadPoolExecutor(6) as pool:
            made = dict(pool.map(one, entries))
        for name, content in made.items():
            if not (shelf / name).is_file() or (shelf / name).read_bytes() != content:
                (shelf / name).write_bytes(content)
        write(palette, shelf / blueprints.PALETTE)
    for name in gone:
        (shelf / f'{name}.utp').unlink(missing_ok=True)
    table.write_bytes(text); (repo / library.WRITTEN).write_text(library.record(entries), encoding='utf-8', newline='\n')
    print(json.dumps({'named': len(entries), 'palette': len(blueprints.listing(palette)), 'removed': gone}), flush=True)
