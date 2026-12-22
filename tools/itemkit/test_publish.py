"""Weapon publication: package survey, collision and table rules, reviewer pairs, on small synthetic archives."""
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.itemkit import publish as P


def gff(kind, fields):
    """A single-struct GFF V3.2 with BYTE (0) and DWORD (4) fields."""
    labels = b''.join(name.encode('ascii').ljust(16, b'\0') for name, _, _ in fields)
    entries = b''.join(struct.pack('<3I', t, i, v) for i, (_, t, v) in enumerate(fields))
    indices = struct.pack(f'<{len(fields)}I', *range(len(fields)))
    s, f = 56, 68; l = f + 12*len(fields); d = l + 16*len(fields)
    header = kind + b'V3.2' + struct.pack('<12I', s, 1, f, len(fields), l, len(fields), d, 0, d, len(indices), d + len(indices), 0)
    return header + struct.pack('<3I', 0xFFFFFFFF, 0, len(fields)) + entries + labels + indices


def erf(kind, entries, reverse=False):
    """An ERF V1.0 archive of {(resref, type): bytes}; `reverse` stores the resource table in the opposite key order."""
    count = len(entries); keys = 160; resources = keys + 24*count; data = resources + 8*count
    header = kind + b'V1.0' + struct.pack('<8I', 0, 0, count, 0, keys, resources, 0, 0) + struct.pack('<I', 0xFFFFFFFF) + b'\0'*116
    key, table, body = b'', [b''] * count, b''
    for i, ((resref, rtype), payload) in enumerate(entries.items()):
        resource = count - 1 - i if reverse else i
        key += resref.encode('ascii').ljust(16, b'\0') + struct.pack('<IHH', resource, rtype, 0)
        table[resource] = struct.pack('<II', data + len(body), len(payload)); body += payload
    return header + key + b''.join(table) + body


TABLE = (b'2DA V2.0\n\n     label        MaxRange   ItemClass\n'
         b'1    longsword    121        WSwLs\n22   dagger       100        WSwDg\n')


def tga(width, height):
    """An uncompressed RGBA TGA of the given size (header and zero pixels)."""
    return struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 32, 8) + bytes(4*width*height)


def bioware_dds(width, height, channels=4):
    """A BioWare DDS header and zeroed DXT blocks for a whole mip chain."""
    block = 8 if channels == 3 else 16; sizes = []; x, y = width, height
    while True:
        sizes.append(max(1, (x + 3)//4) * max(1, (y + 3)//4) * block)
        if (x, y) == (1, 1): break
        x, y = max(1, x//2), max(1, y//2)
    return struct.pack('<4If', width, height, channels, sizes[0], 1.0) + bytes(sum(sizes))


def make_run(root, blueprint='srabc', base=22, part=111, parts=None, tamper=False, replaces=None, dds=None, lone_dds=False, bad_dds=False):
    run = root/'run-fit-v1'; native = run/'native/attempt-1/native'; native.mkdir(parents=True)
    models = {p: f'wswdg_{p}_{part:03}' for p in 'bmt'}
    twin = {(f'i{models["b"]}', 2033): bioware_dds(32, 64 if bad_dds else 96)} if (
        dds if dds is not None else bad_dds or any(n.endswith('.dds') for n in replaces or ())) else {}
    if lone_dds: twin[(f'i{models["m"]}', 2033)] = bioware_dds(32, 96)
    hak = erf(b'HAK ', {**{(m, 2002): f'model {m}'.encode() for m in models.values()}, (f'i{models["b"]}', 3): tga(32, 96), (f'{blueprint}_11', 3): b'diffuse', **twin})
    (native/f'{blueprint}h.hak').write_bytes(hak)
    record = {'hak': {'path': f'X:/elsewhere/{blueprint}h.hak', 'sha256': hashlib.sha256(hak).hexdigest()}, 'baseItem': base,
              'identity': {'blueprint': blueprint, 'displayName': 'Test Knife'},
              'allocation': {'models': models, **({'replacesStock': replaces} if replaces else {})}}
    (native/'native.json').write_text(json.dumps(record), encoding='utf-8')
    if tamper: (native/f'{blueprint}h.hak').write_bytes(hak + b'x')
    parts = parts or (part, part, part)
    uti = gff(b'UTI ', [('BaseItem', 4, base), *[(f'ModelPart{i}', 0, v) for i, v in zip((1, 2, 3), parts)]])
    modules = run/'fixture/attempt-2/fixture/userdir/modules'; modules.mkdir(parents=True)
    (modules/f'{blueprint}m.mod').write_bytes(erf(b'MOD ', {(blueprint, 2025): uti, ('other', 2025): b'not this one'}))
    return run


def make_repo(root, existing=()):
    (root/'srn_weapon').mkdir(); (root/'srn_2da').mkdir(); (root/'docs/items').mkdir(parents=True)
    for name in existing: (root/'srn_weapon'/name).write_bytes(b'published')
    (root/'srn_2da/baseitems.2da').write_bytes(TABLE)
    P.dump(root/P.PUBLICATION, {'items': [], 'resources': [], 'groupingPlan': {'families': [{'id': 'F1', 'baseItemId': 22}]}}, False)
    return root


def creature(tag, x, y):
    return {'Tag': {'value': tag}, 'TemplateResRef': {'value': tag}, 'FirstName': {'value': {'0': 'x'}},
            'XPosition': {'value': x}, 'YPosition': {'value': y}}


class ArchiveTests(unittest.TestCase):
    def test_payloads_follow_each_keys_resource_id(self):
        entries = {('model', 2002): b'mdl bytes', ('image', 3): b'tga bytes'}
        for reverse in (False, True):
            self.assertEqual(P.read_erf(erf(b'HAK ', entries, reverse=reverse)), entries)


class SurveyTests(unittest.TestCase):
    def test_survey_takes_the_verified_package_and_its_own_blueprint(self):
        with tempfile.TemporaryDirectory() as folder:
            package = P.survey('knife', make_run(Path(folder)))
            self.assertEqual((package.blueprint, package.base_item, package.appearance), ('srabc', 22, 111))
            self.assertEqual(sorted(package.files), ['iwswdg_b_111.tga', 'srabc.uti', 'srabc_11.tga',
                                                     'wswdg_b_111.mdl', 'wswdg_m_111.mdl', 'wswdg_t_111.mdl'])
            self.assertEqual(package.files['wswdg_m_111.mdl'], (b'model wswdg_m_111', 'srabch.hak'))

    def test_survey_refuses_a_changed_package_or_a_mismatched_blueprint(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, 'missing or changed'): P.survey('knife', make_run(Path(folder), tamper=True))
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, 'model parts'): P.survey('knife', make_run(Path(folder), parts=(111, 111, 101)))


class TableTests(unittest.TestCase):
    def test_only_rows_below_the_appearance_change_and_only_their_maxrange_token(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder)); package = P.survey('knife', make_run(Path(folder)))
            needs = P.maxrange_needs(repo, [package]); self.assertEqual(needs, {22: (100, 111)})
            after = P.extend_maxrange(TABLE, needs)
            self.assertEqual(after, TABLE.replace(b'dagger       100 ', b'dagger       111 '))
            self.assertEqual(len(after), len(TABLE))

    def test_an_appearance_below_minrange_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder))
            (repo/P.BASEITEMS).write_bytes(TABLE.replace(b'ItemClass\n', b'ItemClass   MinRange\n').replace(b'WSwDg\n', b'WSwDg       120\n'))
            with self.assertRaisesRegex(P.PublishError, 'below row 22 MinRange 120'): P.plan(repo, [('knife', make_run(Path(folder)))])

    def test_a_wider_number_takes_the_padding_after_it(self):
        self.assertEqual(P.extend_maxrange(TABLE, {22: (100, 1111)}), TABLE.replace(b'dagger       100 ', b'dagger       1111'))
        tight = TABLE.replace(b'100        WSwDg', b'100 WSwDg')            # one separator space: nothing to take
        with self.assertRaisesRegex(P.PublishError, 'no padding'): P.extend_maxrange(tight, {22: (100, 1111)})


class PlanTests(unittest.TestCase):
    def test_a_name_already_in_srn_weapon_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder), existing=['srabc_11.tga'])
            with self.assertRaisesRegex(P.PublishError, 'srabc_11.tga'): P.plan(repo, [('knife', make_run(Path(folder)))])

    def test_a_broken_dds_already_in_srn_weapon_is_refused_before_any_write(self):
        with tempfile.TemporaryDirectory() as folder:
            run = make_run(Path(folder)); (Path(folder)/'repo').mkdir(); repo = make_repo(Path(folder)/'repo')
            (repo/'srn_weapon/iold_10.tga').write_bytes(tga(32, 32)); (repo/'srn_weapon/iold_10.dds').write_bytes(bioware_dds(32, 32)[:-1])
            before = {p: p.read_bytes() for p in repo.rglob('*') if p.is_file()}
            with self.assertRaisesRegex(P.PublishError, r"already holds DDS twins.*iold_10.dds.*whole mip chain"):
                P.publish(repo, [('knife', run)], ['ok'], 'Seen.', None, dry_run=True)
            self.assertEqual({p: p.read_bytes() for p in repo.rglob('*') if p.is_file()}, before)

    def test_dry_run_reports_the_plan_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            run = make_run(Path(folder)); (Path(folder)/'repo').mkdir(); repo = make_repo(Path(folder)/'repo')
            before = {p: p.read_bytes() for p in Path(folder).rglob('*') if p.is_file()}
            result = P.publish(repo, [('knife', run)], ['looks good'], 'Seen in game.', None, dry_run=True)
            self.assertEqual(result['maxRange'], {'22': {'before': 100, 'after': 111}})
            self.assertEqual({p: p.read_bytes() for p in Path(folder).rglob('*') if p.is_file()}, before)
            with self.assertRaisesRegex(P.PublishError, "user's words"): P.publish(repo, [('knife', run)], [], 'Seen.', None, dry_run=True)
            with self.assertRaisesRegex(P.PublishError, "user's words"): P.publish(repo, [('knife', run)], ['  '], 'Seen.', None, dry_run=True)
            with self.assertRaisesRegex(P.PublishError, 'not a YYYY-MM-DD'):
                P.publish(repo, [('knife', run)], ['ok'], 'Seen.', None, today='13/11/2026', dry_run=True)

    def test_a_failed_publication_puts_the_tree_back(self):
        with tempfile.TemporaryDirectory() as folder:
            run = make_run(Path(folder)); (Path(folder)/'repo').mkdir(); repo = make_repo(Path(folder)/'repo')
            (repo/P.MODULE).mkdir(parents=True); (repo/P.MODULE/'c.nss').write_bytes(b'kept')
            before = {p: p.read_bytes() for p in repo.rglob('*') if p.is_file()}

            def fail(repo, planned, tools, work):             # after the copy, table and record writes
                (repo/P.MODULE/'sw2_m0.utc').write_bytes(b'new'); (repo/P.MODULE/'c.nss').write_bytes(b'changed')
                raise RuntimeError('compile failed')
            with mock.patch.object(P, 'Tools', lambda repo, nwn: None), mock.patch.object(P, 'update_publication', lambda *a: None), \
                 mock.patch.object(P, 'stock_names', lambda root: set()), \
                 mock.patch.object(P, 'reviewer_plan', lambda repo, packages: ([], [])), mock.patch.object(P, 'add_reviewers', fail):
                with self.assertRaisesRegex(RuntimeError, 'compile failed'): P.publish(repo, [('knife', run)], ['ok'], 'Seen.', 'nwn')
            self.assertEqual({p: p.read_bytes() for p in repo.rglob('*') if p.is_file()}, before)

    def test_no_room_for_reviewers_is_refused_before_any_write(self):
        with tempfile.TemporaryDirectory() as folder:
            run = make_run(Path(folder)); (Path(folder)/'repo').mkdir(); repo = make_repo(Path(folder)/'repo')
            (repo/P.MODULE).mkdir(parents=True); (repo/P.MODULE/'sr_it_floor.git').write_bytes(b'git'); (repo/P.MODULE/'sr_it_floor.are').write_bytes(b'are')
            area = {b'git': {'Creature List': [{'Tag': f'sw{n + 1}_{s}0', 'XPosition': 25.0, 'YPosition': row[0 if s == 'm' else 1]}
                                               for n, row in enumerate(P.ROWS) for s in 'mf']},
                    b'are': {'Width': 3}}                                   # a 30 m area, every row already full at x 25
            before = {p: p.read_bytes() for p in repo.rglob('*') if p.is_file()}
            real = P.crm.parse_gff
            with mock.patch.object(P.crm, 'parse_gff', lambda data: area.get(data) or real(data)), mock.patch.object(P, 'Tools', lambda repo, nwn: None), \
                 mock.patch.object(P, 'stock_names', lambda root: set()):
                with self.assertRaisesRegex(P.PublishError, 'No room'): P.publish(repo, [('knife', run)], ['ok'], 'Seen.', 'nwn', dry_run=True)
                with self.assertRaisesRegex(P.PublishError, 'No room'): P.publish(repo, [('knife', run)], ['ok'], 'Seen.', 'nwn')
            self.assertEqual({p: p.read_bytes() for p in repo.rglob('*') if p.is_file()}, before)

    def test_the_reviewer_plan_reads_the_areas_other_objects_and_size(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder); (repo/P.MODULE).mkdir(parents=True)
            (repo/P.MODULE/'sr_it_floor.git').write_bytes(b'git'); (repo/P.MODULE/'sr_it_floor.are').write_bytes(b'are')
            south = {'m': P.ROWS[0][0], 'f': P.ROWS[0][1]}
            area = {b'git': {'Creature List': [{'Tag': f'sw1_{s}0', 'XPosition': 5.0, 'YPosition': south[s]} for s in 'mf'],
                             'Placeable List': [{'Tag': 'crate', 'X': 8.5, 'Y': south['f']}]},   # on the next southern spot
                    b'are': {'Width': 8, 'Height': 8}}
            packages = [P.Package('i', Path('.'), 'Item', 'bp', 1, 111, Path('h'), Path('m'))]
            with mock.patch.object(P.crm, 'parse_gff', lambda data: area[data]):
                pair, = P.reviewer_plan(repo, packages)[1]
                self.assertEqual((pair['x'], pair['y']), (P.ROW_START, {'m': P.ROWS[1][0], 'f': P.ROWS[1][1]}))   # crate: next row
                area[b'are']['Height'] = 2                                         # 20 m: only the southern row is inside
                with self.assertRaisesRegex(P.PublishError, 'No room'): P.reviewer_plan(repo, packages)

    def test_ranged_weapons_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder))
            (repo/P.BASEITEMS).write_bytes(TABLE.replace(b'ItemClass\n', b'ItemClass   RangedWeapon\n').replace(b'WSwDg\n', b'WSwDg       20\n'))
            with self.assertRaisesRegex(P.PublishError, 'Ranged weapons'): P.plan(repo, [('knife', make_run(Path(folder)))])

    def test_thrown_weapon_is_its_own_ammunition(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder))
            (repo/P.BASEITEMS).write_bytes(TABLE.replace(b'ItemClass\n', b'ItemClass   RangedWeapon\n').replace(b'WSwDg\n', b'WSwDg       22\n'))
            packages, *_ = P.plan(repo, [('knife', make_run(Path(folder)))])
            self.assertEqual([(p.item, p.thrown) for p in packages], [('knife', True)])

    def test_thrown_weapon_is_handed_out_in_a_stack(self):
        text = (' int count=1;if(name=="srold")count=20;\nCreateItemOnObject("sr_cl36_1",pc);SetLocalInt(pc,"SW2_ITEMS",1);}\n'
                'Equip("sw1_m0","srold",INVENTORY_SLOT_RIGHTHAND,0);\nSendMessageToPC(pc,"Seventeen weapon/finish NPC pairs and more");\n}')
        pairs = [{'package': P.Package('i', Path('.'), 'Item', name, 63, 51, Path('h'), Path('m'), thrown=thrown), 'prefix': 'sw2_', 'index': n, 'x': 1.0}
                 for n, (name, thrown) in enumerate((('srstar', True), ('srblade', False)))]
        out = P.enter_script(text, pairs, 19)
        self.assertIn('if(name=="srold"||name=="srstar")count=20;', out); self.assertNotIn('name=="srblade"', out)
        self.assertIn('CreateItemOnObject("srstar",pc,20);', out); self.assertIn('CreateItemOnObject("srblade",pc);', out)
        with self.assertRaisesRegex(P.PublishError, 'hands out a stack'): P.enter_script(text.replace('count=20', 'count=5'), pairs, 19)

    def test_items_outside_the_right_hand_or_three_parts_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder))
            (repo/P.BASEITEMS).write_bytes(TABLE.replace(b'ItemClass\n', b'ItemClass   EquipableSlots\n').replace(b'WSwDg\n', b'WSwDg       0x00020\n'))
            with self.assertRaisesRegex(P.PublishError, 'right hand'): P.plan(repo, [('knife', make_run(Path(folder)))])
        with tempfile.TemporaryDirectory() as folder:
            run = make_run(Path(folder)); native = next(run.glob('native/attempt-*/native/native.json'))
            record = json.loads(native.read_text(encoding='utf-8')); record['allocation']['models'] = {'whole': 'ashlw_014'}
            native.write_text(json.dumps(record), encoding='utf-8')
            with self.assertRaisesRegex(P.PublishError, r"three-part \(b/m/t\) weapons; the package has \['whole'\]"): P.survey('shield', run)


class StockReplacementTests(unittest.TestCase):
    """A package that takes a base-game slot overrides stock names only when its contract recorded them."""
    STOCK = {'wswdg_b_111.mdl', 'wswdg_m_111.mdl', 'wswdg_t_111.mdl', 'iwswdg_b_111.tga', 'iwswdg_b_111.dds'}
    RECORDED = sorted(STOCK)

    def test_stock_names_come_from_the_installs_key_indexes(self):
        from tools.itemkit.test_native_stack import key
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(P.PublishError, 'No KEY index'): P.stock_names(root)
            (root/'data').mkdir(); (root/'lang/en/data').mkdir(parents=True)
            key(root/'data/nwn_base.key', [('wswdg_b_011', 2002), ('iwswdg_b_011', 3)]); key(root/'lang/en/data/nwn_retail.key', [('dialog', 2025)])
            self.assertEqual(P.stock_names(root), {'wswdg_b_011.mdl', 'iwswdg_b_011.tga', 'dialog.uti'})

    def test_an_unrecorded_stock_override_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = make_repo(Path(folder))
            with self.assertRaisesRegex(P.PublishError, r"did not record as a stock replacement.*'wswdg_b_111.mdl'"):
                P.plan(repo, [('knife', make_run(Path(folder)))], self.STOCK)
            self.assertEqual(P.plan(repo, [('knife', make_run(Path(folder)/'x'))], set())[2], {})     # no stock hit: nothing to record

    def test_a_recorded_stock_replacement_is_published_and_recorded(self):
        with tempfile.TemporaryDirectory() as folder:
            run = make_run(Path(folder), replaces=self.RECORDED); (Path(folder)/'repo').mkdir(); repo = make_repo(Path(folder)/'repo')
            packages, _, overrides = P.plan(repo, [('knife', run)], self.STOCK)
            hits = ['iwswdg_b_111.dds', 'iwswdg_b_111.tga', 'wswdg_b_111.mdl', 'wswdg_m_111.mdl', 'wswdg_t_111.mdl']   # with the crunched DDS twin
            self.assertEqual(overrides, {'knife': hits})
            with mock.patch.object(P, 'stock_names', lambda root: self.STOCK):
                result = P.publish(repo, [('knife', run)], ['ok'], 'Seen.', 'nwn', dry_run=True)
            self.assertEqual(result['items'][0]['replacesStock'], hits); self.assertIn('checked', result['stockCheck'])
            self.assertIn('skipped', P.publish(repo, [('knife', run)], ['ok'], 'Seen.', None, dry_run=True)['stockCheck'])
            pub = {'items': [], 'resources': [], 'sources': {}, 'groupingPlan': {'families': [{'id': 'F1', 'baseItemId': 22}]},
                   'approvalEvidence': {'userStatements': []}, 'clientReview': 'x', 'blueprintPublicationPolicy': 'y'}
            P.dump(repo/P.PUBLICATION, pub, False)
            record = P.update_publication(repo, packages, {}, ['ok'], 'Seen.', 'policy', overrides)
            self.assertEqual(record['items'][0]['replacesStock'], self.RECORDED)
            self.assertEqual(sorted(r['sourceResource'] for r in record['resources'] if r.get('replacesStock')), hits)

    def test_a_recorded_replacement_must_name_the_packages_own_files(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, r"does not carry: \['iwswdg_b_091.dds', 'wswdg_b_091.mdl'\]"):
                P.survey('knife', make_run(Path(folder), replaces=['iwswdg_b_091.dds', 'wswdg_b_091.mdl'], dds=False))
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn('iwswdg_b_111.dds', P.survey('knife', make_run(Path(folder), dds=True)).files)   # every package's twins
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, r"twin of the package's own TGA: \['iwswdg_m_111.dds'\]"):
                P.survey('knife', make_run(Path(folder), lone_dds=True))
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, r"not sound BioWare DDS.*'iwswdg_b_111.dds': '32x64 differs from its TGA 32x96'"):
                P.survey('knife', make_run(Path(folder), bad_dds=True))


def make_firearm_run(root, placeholders=(), shown=99, hidden=19):
    """A Sling package (base 61) whose blueprint shows wbwsl_b_<shown> over hidden m/t parts <hidden>; it carries only
    the hidden models listed in `placeholders` (none: the shared pair)."""
    run = root/'firearm-package-fit-v1'; (run/'native').mkdir(parents=True)
    uti = gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, shown), ('ModelPart2', 0, hidden), ('ModelPart3', 0, hidden)])
    hak = erf(b'HAK ', {(f'wbwsl_b_{shown:03}', 2002): b'shown', **{(n, 2002): b'placeholder' for n in placeholders},
                        ('srgun_9', 2025): uti})
    (run/'native/srgunh.hak').write_bytes(hak)
    record = {'hak': {'path': 'X:/elsewhere/srgunh.hak', 'sha256': hashlib.sha256(hak).hexdigest()}, 'baseItem': 61,
              'identity': {'blueprint': 'srgun_9', 'displayName': 'Test Gun'},
              'allocation': {'itemClass': 'wbwsl', 'slot': 'b', 'placeholders': list(placeholders)}}
    (run/'native/native.json').write_text(json.dumps(record), encoding='utf-8')
    modules = run/'fixture/userdir/modules'; modules.mkdir(parents=True); (modules/'srgunm.mod').write_bytes(b'module')
    return run


class SharedPlaceholderTests(unittest.TestCase):
    def test_a_shared_placeholder_package_relies_on_shipped_hidden_parts(self):
        with tempfile.TemporaryDirectory() as folder:
            package = P.survey('gun', make_firearm_run(Path(folder)))
            self.assertEqual(sorted(package.shared), ['wbwsl_m_019', 'wbwsl_t_019'])
            (Path(folder)/'repo').mkdir(); repo = make_repo(Path(folder)/'repo')
            run = make_firearm_run(repo)
            with self.assertRaisesRegex(P.PublishError, 'Shared placeholder models or icons neither'): P.plan(repo, [('gun', run)])
            for name in ('wbwsl_m_019.mdl', 'wbwsl_t_019.mdl'): (repo/'srn_weapon'/name).write_bytes(b'published')
            with self.assertRaisesRegex(P.PublishError, 'iwbwsl_m_019.tga'): P.plan(repo, [('gun', run)])   # icons too
            for name in ('iwbwsl_m_019.tga', 'iwbwsl_t_019.tga'): (repo/'srn_weapon'/name).write_bytes(b'published')
            with self.assertRaisesRegex(P.PublishError, 'Base items not in'):   # past the shared check
                P.plan(repo, [('gun', run)])

    def test_a_package_with_its_own_placeholders_must_carry_them(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, 'does not carry'):
                P.survey('gun', make_firearm_run(Path(folder), placeholders=('wbwsl_m_019',)))
        with tempfile.TemporaryDirectory() as folder:
            run = make_firearm_run(Path(folder)); hak = run/'native/srgunh.hak'
            entries = P.read_erf(hak.read_bytes()); del entries[('wbwsl_b_099', 2002)]; hak.write_bytes(erf(b'HAK ', entries))
            record = json.loads((run/'native/native.json').read_text()); record['hak']['sha256'] = hashlib.sha256(hak.read_bytes()).hexdigest()
            (run/'native/native.json').write_text(json.dumps(record))
            with self.assertRaisesRegex(P.PublishError, 'does not carry'): P.survey('gun', run)


class FolderDdsTests(unittest.TestCase):
    def test_every_pack_dds_is_checked_against_its_tga_header_in_any_case(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'IWSWLS_B_051.TGA').write_bytes(tga(32, 96)); (root/'iwswls_b_051.dds').write_bytes(bioware_dds(32, 96))
            (root/'sr1_10.tga').write_bytes(tga(64, 64)); (root/'sr1_10.dds').write_bytes(bioware_dds(32, 32, 3))
            (root/'lone.dds').write_bytes(bioware_dds(32, 32)); (root/'model.mdl').write_bytes(b'model')
            names, bad = P.folder_dds_problems(root)
            self.assertEqual(names, ['iwswls_b_051.dds', 'lone.dds', 'sr1_10.dds'])
            self.assertEqual(bad, {'lone.dds': 'no TGA beside it', 'sr1_10.dds': '32x32 differs from its TGA 64x64'})

    def test_pbr_maps_a_material_names_are_not_twins(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'sr2_08.tga').write_bytes(tga(64, 64)); (root/'sr2_08.dds').write_bytes(b'DDS standard')
            (root/'sr2_08_n.dds').write_bytes(b'DDS standard')
            (root/'sr2_08.mtr').write_text('renderhint NormalAndSpecMapped\ntexture0 sr2_08\ntexture1 SR2_08_N\ntexture2 sr2_08_s.dds\ntexture4 null\n')
            (root/'sr2_08_s.dds').write_bytes(b'DDS standard')                       # named with its extension
            (root/'stray_n.dds').write_bytes(b'DDS standard')
            names, bad = P.folder_dds_problems(root)
            self.assertEqual(names, ['stray_n.dds'])
            self.assertEqual(bad, {'stray_n.dds': 'no TGA beside it'})


class ReviewerTests(unittest.TestCase):
    def setUp(self):
        self.creatures = [creature(f'sw1_{s}{i}', 5.0 + 3.5*i, P.ROW_Y[s]) for s in 'mf' for i in range(2)]

    def test_selector_table_follows_the_groups(self):
        groups = P.groups_of(['sw1_m0', 'sw1_f0', 'sw1_m1', 'sw1_f1', 'sw2_m0', 'sw2_f0', 'sw2_target'])
        self.assertEqual(groups, [('sw1_', 2), ('sw2_', 1)])
        text = P.pairs_include(groups)
        self.assertIn('int SwPairCount(){return 3;}', text)
        self.assertIn('if(prefix=="sw2_")return 2;', text)
        self.assertIn('if(pair<3)return "sw2_";', text)
        with self.assertRaisesRegex(P.PublishError, 'complete pairs'): P.groups_of(['sw1_m0'])
        self.assertEqual(P.groups_of(['sw01_m0', 'sw01_f0']), [])     # the scripts read the literal prefix: no leading zero

    def test_new_pairs_fill_groups_of_five_along_the_southern_row(self):
        packages = [P.Package(f'i{n}', Path('.'), f'Item {n}', f'bp{n}', 1, 111, Path('h'), Path('m')) for n in range(7)]
        groups, pairs = P.plan_pairs(self.creatures, packages, 80.0)
        self.assertEqual(groups, [('sw1_', 2)])
        self.assertEqual([(p['prefix'], p['index']) for p in pairs], [('sw2_', i) for i in range(5)] + [('sw3_', 0), ('sw3_', 1)])
        self.assertEqual([p['x'] for p in pairs[:2]], [12.0, 15.5])
        with self.assertRaisesRegex(P.PublishError, 'No room'): P.plan_pairs(self.creatures, packages, 15.0)   # no row takes five
        nine = [creature(f'sw{n}_{s}0', 1.0 + n, P.ROW_Y[s]) for n in range(1, 10) for s in 'mf']
        _, tenth = P.plan_pairs(nine, packages[:1], 80.0); self.assertEqual(tenth[0]['prefix'], 'sw10_')   # wave 6
        many = [creature(f'sw{n}_{s}0', 1.0, P.ROW_Y[s]) for n in range(1, 100) for s in 'mf']
        with self.assertRaisesRegex(P.PublishError, 'sw1_ to sw99_'): P.plan_pairs(many, packages[:1], 80.0)

    def test_a_group_goes_to_a_new_northern_row_once_the_first_three_are_full(self):
        placed = [creature(f'sw{n + 1}_{s}0', 75.0, row[0 if s == 'm' else 1]) for n, row in enumerate(P.ROWS[:3]) for s in 'mf']
        packages = [P.Package(f'i{n}', Path('.'), f'Item {n}', f'bp{n}', 1, 111, Path('h'), Path('m')) for n in range(5)]
        _, pairs = P.plan_pairs(placed, packages, 80.0, 80.0)
        self.assertEqual({(p['y']['m'], p['y']['f']) for p in pairs}, {(47.0, 51.0)})
        # the inspection camera looks north from behind the player: the row starts east of its view, the five side by side
        first = min(p['x'] for p in pairs); self.assertEqual(sorted(p['x'] for p in pairs), [first + 3.5 * i for i in range(5)])
        self.assertGreater(first - P.CAMERA[0], (51.0 - P.CAMERA[1]) * P.CAMERA_SPREAD)
        self.assertLess(first - P.ROW_STEP - P.CAMERA[0], (51.0 - P.CAMERA[1]) * P.CAMERA_SPREAD + P.ROW_STEP / 2)   # no further than needed
        self.assertTrue(all(f <= 80.0 - P.ROW_STEP for _, f in P.ROWS))
        # the added rows stand two steps clear of the inspection spot
        self.assertTrue(all(min(row) - iy >= 2 * P.ROW_STEP for row in P.ROWS[3:] for _, iy in P.INSPECTION))

    def test_the_inspection_spot_is_where_the_module_script_puts_a_selected_pair(self):
        script = (Path(__file__).resolve().parents[2]/P.MODULE/'c.nss').read_text(encoding='utf8')
        for x, y in P.INSPECTION: self.assertIn(f'Vector({x},{y},0.0)', script)
        self.assertIn('SetCameraFacing(90.0,5.5,65.0)', script)          # CAMERA is derived from this

    def test_a_group_goes_whole_into_the_first_row_with_room(self):
        # The module as of 2026-11-13: the southern row has sw3_..sw7_ (20 pairs to x 71.5), sw1_ and sw2_ rows five each.
        (sm, sf), (am, af), (bm, bf) = P.ROWS[:3]; placed = []
        for g in range(3, 8):
            placed += [creature(f'sw{g}_{s}{i}', 5.0 + 3.5 * (4 * (g - 3) + i), sm if s == 'm' else sf) for s in 'mf' for i in range(4)]
        placed += [creature(f'sw1_{s}{i}', 5.0 + 3.5 * i, am if s == 'm' else af) for s in 'mf' for i in range(5)]
        placed += [creature(f'sw2_{s}{i}', 5.0 + 3.5 * i, bm if s == 'm' else bf) for s in 'mf' for i in range(5)]
        packages = [P.Package(f'i{n}', Path('.'), f'Item {n}', f'bp{n}', 1, 111, Path('h'), Path('m')) for n in range(6)]
        _, pairs = P.plan_pairs(placed, packages, 80.0)
        # five do not fit in the southern row's one spot: sw8_ goes whole to the sw1_ row after its five
        self.assertEqual([(p['prefix'], p['x'], p['y']['m']) for p in pairs[:5]], [('sw8_', 22.5 + 3.5 * i, am) for i in range(5)])
        self.assertEqual((pairs[5]['prefix'], pairs[5]['x'], pairs[5]['y']), ('sw9_', 75.0, {'m': sm, 'f': sf}))   # one fits south
        record = P.reviewer(placed[0], 'sw8_f0', 'Item 0', 'f', pairs[0]['x'], pairs[0]['y']['f'])
        self.assertEqual((record['XPosition']['value'], record['YPosition']['value']), (22.5, af))
        # an object in the sw1_ row's way sends the group on to the sw2_ row; an area too short for it refuses
        _, pairs = P.plan_pairs(placed, packages[:5], 80.0, 80.0, obstacles=[(30.0, af)])
        self.assertEqual({(p['x'], p['y']['m']) for p in pairs}, {(22.5 + 3.5 * i, bm) for i in range(5)})
        self.assertEqual(P.plan_pairs(placed, packages[:5], 80.0, 80.0, obstacles=[(30.0, af + 3.0)])[1][0]['y']['m'], am)   # 3 m off: clear
        moved = [creature('sw1_f4', 40.0, af) if c['Tag']['value'] == 'sw1_f4' else c for c in placed]   # female line runs further
        self.assertEqual(P.plan_pairs(moved, packages[:5], 80.0)[1][0]['x'], 43.5)
        with self.assertRaisesRegex(P.PublishError, 'No room'): P.plan_pairs(placed, packages[:5], 80.0, 25.0, obstacles=[(30.0, af)])

    def test_the_module_area_has_room_for_forty_pairs_after_wave_13(self):
        are = P.crm.parse_gff((Path(__file__).resolve().parents[2]/P.MODULE/'sr_it_floor.are').read_bytes())
        self.assertEqual(len(are['Tile_List']), are['Width'] * are['Height'])
        # Wave 13 (2026-12-22) left every row full to x 75, the last place in the 80 m the area was wide.
        placed = [creature(f'sw{n + 1}_{s}0', 75.0, row[0 if s == 'm' else 1]) for n, row in enumerate(P.ROWS) for s in 'mf']
        packages = [P.Package(f'i{n}', Path('.'), f'Item {n}', f'bp{n}', 1, 111, Path('h'), Path('m')) for n in range(40)]
        with self.assertRaisesRegex(P.PublishError, 'No room'): P.plan_pairs(placed, packages[:1], 80.0, 80.0)
        _, pairs = P.plan_pairs(placed, packages, are['Width'] * P.TILE, are['Height'] * P.TILE)
        spots = [(p['x'], y) for p in pairs for y in p['y'].values()]
        self.assertEqual(len(set(spots)), 80); self.assertGreater(min(x for x, _ in spots), 75.0)
        for x, y in spots:             # south of the inspection camera, or outside its view
            self.assertTrue(y < P.CAMERA[1] or abs(x - P.CAMERA[0]) > (y - P.CAMERA[1]) * P.CAMERA_SPREAD, (x, y))

    def test_a_group_no_row_takes_whole_is_split_over_the_rows_with_most_room(self):
        # Wave 13's case: two places in the first row, four in the second, one in the third, none further north.
        placed = [creature(f'sw{n + 1}_{s}0', x, row[0 if s == 'm' else 1])
                  for n, (row, x) in enumerate(zip(P.ROWS, (68.0, 61.0, 71.5, 75.0, 75.0, 75.0))) for s in 'mf']
        packages = [P.Package(f'i{n}', Path('.'), f'Item {n}', f'bp{n}', 1, 111, Path('h'), Path('m')) for n in range(8)]
        _, pairs = P.plan_pairs(placed, packages[:7], 80.0, 80.0)
        south, second, third = (row[0] for row in P.ROWS[:3])
        self.assertEqual([(p['prefix'], p['index'], p['x'], p['y']['m']) for p in pairs],
                         [('sw7_', i, 64.5 + 3.5 * i, second) for i in range(4)] + [('sw7_', 4, 71.5, south)]
                         + [('sw8_', 0, 75.0, south), ('sw8_', 1, 75.0, third)])
        self.assertEqual([p['package'].item for p in pairs], [f'i{n}' for n in range(7)])
        with self.assertRaisesRegex(P.PublishError, 'No room left in the comparison rows for 1 reviewer pairs from i7'):
            P.plan_pairs(placed, packages, 80.0, 80.0)

    def test_reviewer_copy_changes_only_identity_and_position(self):
        copy = P.reviewer(self.creatures[0], 'sw2_f0', 'Test Knife', 'f', 12.0, P.ROW_Y['f'])
        self.assertEqual((copy['Tag']['value'], copy['TemplateResRef']['value'], copy['FirstName']['value'], copy['YPosition']['value']),
                         ('sw2_f0', 'sw2_f0', {'0': 'Test Knife / female'}, 9.0))
        self.assertEqual(self.creatures[0]['Tag']['value'], 'sw1_m0')

    def test_enter_script_gives_equips_and_counts(self):
        text = ('void main(){\nCreateItemOnObject("old",pc);\nCreateItemOnObject("sr_cl36_1",pc);SetLocalInt(pc,"SW2_ITEMS",1);}\n'
                'Equip("sw1_m0","old",INVENTORY_SLOT_RIGHTHAND,0);\nSendMessageToPC(pc,"Seventeen weapon/finish NPC pairs and more");\n}')
        package = P.Package('i', Path('.'), 'Item', 'srnew', 1, 111, Path('h'), Path('m'))
        out = P.enter_script(text, [{'package': package, 'prefix': 'sw2_', 'index': 0, 'x': 1.0}], 21).split('\n')
        self.assertEqual(out[2], 'CreateItemOnObject("srnew",pc);')
        self.assertEqual(out[5:7], ['Equip("sw2_m0","srnew",INVENTORY_SLOT_RIGHTHAND,0);', 'Equip("sw2_f0","srnew",INVENTORY_SLOT_RIGHTHAND,0);'])
        self.assertEqual(out[7], 'SendMessageToPC(pc,"Twenty-one weapon/finish NPC pairs and more");')
        crlf = P.enter_script(text.replace('\n', '\r\n'), [{'package': package, 'prefix': 'sw2_', 'index': 0, 'x': 1.0}], 21)
        self.assertEqual(crlf, '\n'.join(out).replace('\n', '\r\n'))   # the stored scripts are CRLF; no bare LF is added
        # past ninety-nine pairs (wave 14) the count has spaces, and the next publication still finds it
        for total, words in ((100, 'One hundred'), (131, 'One hundred thirty-one'), (229, 'Two hundred twenty-nine')):
            text = P.enter_script(text, [{'package': package, 'prefix': 'sw2_', 'index': 0, 'x': 1.0}], total)
            self.assertIn(f'"{words} weapon/finish NPC pairs and more"', text)


if __name__ == '__main__':
    unittest.main()
