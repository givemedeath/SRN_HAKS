"""The credit cap holds across paid calls, and only a triangle-bounded model at or under its ceiling (100k, or 200k for a
remeshed building) is taken off Meshy."""
import argparse
import contextlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from . import meshy


def glb(path, triangle_counts):
    """A binary glTF whose primitives claim the given triangle counts (the count is read from the accessors alone)."""
    document = {'accessors': [{'count': count * 3} for count in triangle_counts],
                'meshes': [{'primitives': [{'indices': index, 'attributes': {'POSITION': index}}]}
                           for index in range(len(triangle_counts))]}
    body = json.dumps(document).encode(); body += b' ' * (-len(body) % 4)
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'glTF' + struct.pack('<II', 2, 20 + len(body)) + struct.pack('<II', len(body), 0x4E4F534A) + body)
    return path


class FakeMeshy:
    """Stands in for the CLI: records every call, never spends."""

    def __init__(self, status='SUCCEEDED', credits=20, triangle_counts=(9000,), answer=True):
        self.calls = []; self.status = status; self.credits = credits; self.triangle_counts = triangle_counts; self.answer = answer

    def __call__(self, arguments, folder):
        self.calls.append(arguments)
        if arguments[1] == 'create':
            return (0, {'result': {'task': {'id': 'task-' + arguments[arguments.index('--operation-id') + 1]}}}) if self.answer else (1, {})
        if arguments[:3] == ['api', 'POST', '/text-to-3d']:  # answers with the task itself, and its id again as `result`
            return 0, {'ok': True, 'result': {'http_status': 202, 'path': '/text-to-3d', 'body': {'id': 'task-words', 'status': 'PENDING', 'consumed_credits': 20, 'result': 'task-words'}}}
        if arguments[1] == 'wait':
            Path(arguments[arguments.index('--save-json') + 1]).parent.mkdir(parents=True, exist_ok=True)
            Path(arguments[arguments.index('--save-json') + 1]).write_text('{}', encoding='utf-8')
            return (0 if self.status == 'SUCCEEDED' else 1), {'result': {'task': {'id': arguments[2], 'status': self.status,
                                                                             'consumed_credits': self.credits}}}
        if arguments[0] == 'download':
            glb(Path(arguments[arguments.index('--output-dir') + 1]) / 'model.glb', self.triangle_counts)
            return 0, {}
        raise AssertionError('Unexpected call ' + ' '.join(arguments))


class MeshyTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)
        self.image = self.root / 'ref.png'; self.image.write_bytes(b'png')
        self.ledger = meshy.Ledger.create(self.root / 'ledger.json', 50)

    def test_the_shared_ledger_lies_in_the_tool_root_and_every_change_leaves_the_days_copy(self):
        self.assertEqual(meshy.shared_ledger(root=self.root / 'tools'), (self.root / 'tools').resolve() / 'envkit' / 'meshy-ledger.json')
        self.ledger.reserve('a-prop', 'crate', 'prop', [])
        with self.ledger.changing():
            self.ledger.data['cap'] = 60; self.ledger.save(today='2000-01-01')  # a day that is never today
        copies = meshy.copies(self.ledger.path)
        self.assertEqual(copies, self.root / 'ledger-copies')
        self.assertEqual(json.loads((copies / '2000-01-01.json').read_text(encoding='utf-8')), json.loads(self.ledger.path.read_text(encoding='utf-8')))
        self.assertEqual(len(list(copies.iterdir())), 2)  # the reservation wrote today's

    def test_a_copy_that_cannot_be_written_does_not_undo_the_change_it_copies(self):
        meshy.copies(self.ledger.path).write_text('in the way', encoding='utf-8')  # a file where the folder goes
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            self.ledger.reserve('a-prop', 'crate', 'prop', [])
        self.assertIn('not its copy', said.getvalue())
        self.assertEqual(meshy.Ledger(self.ledger.path).entry('a-prop')['state'], 'reserved')

    def test_a_lost_ledger_is_read_back_from_its_copies_and_not_started_empty(self):
        self.ledger.reserve('a-prop', 'crate', 'prop', [])
        self.ledger.path.unlink()
        with self.assertRaisesRegex(ValueError, 'No ledger at .*read it back from the latest copy'):
            meshy.Ledger(self.ledger.path)
        with self.assertRaisesRegex(ValueError, 'No new ledger at .*read it back.*moved away'):
            meshy.Ledger.create(self.ledger.path, 50)
        with self.assertRaisesRegex(ValueError, r'never\.json$'):
            meshy.Ledger(self.root / 'never.json')

    def test_the_cli_works_under_the_shared_ledger_unless_one_is_named(self):
        from . import __main__ as cli
        with mock.patch.object(meshy, 'shared_ledger', return_value=self.root / 'shared.json') as shared:
            self.assertEqual(cli.ledger_path(argparse.Namespace(ledger=None)), self.root / 'shared.json')
            self.assertEqual(cli.ledger_path(argparse.Namespace(ledger=str(self.ledger.path))), self.ledger.path)
            with self.assertRaisesRegex(ValueError, 'leave it out'):
                cli.ledger_path(argparse.Namespace(ledger=''))  # an unset variable, not the shared cap
            self.assertEqual(shared.call_count, 1)
        with mock.patch('tools.shared_tools.tools_root', side_effect=ValueError('Git metadata unavailable; supply an explicit tools root')):
            with self.assertRaisesRegex(ValueError, 'SRN_TOOLS_ROOT at one, or name the ledger with --ledger'):
                meshy.shared_ledger()
        asked = argparse.Namespace(action='status', ledger=None)  # `meshy status` with no ledger named says which one it read
        with mock.patch.object(meshy, 'shared_ledger', return_value=self.ledger.path), mock.patch('builtins.print') as said:
            cli.command_meshy(asked)
        self.assertEqual(json.loads(said.call_args_list[-1].args[0])['ledger'], str(self.ledger.path))

    def test_arguments_bound_the_triangles_of_everything_that_can_be_downloaded(self):
        prop = meshy.prop_arguments(self.image, 6000)
        self.assertEqual(prop[prop.index('--model-type') + 1], 'smart-topology')
        self.assertEqual(prop[prop.index('--target-polycount') + 1], '6000')
        with self.assertRaisesRegex(ValueError, 'prop target'):
            meshy.prop_arguments(self.image, 20000)
        remesh = meshy.remesh_arguments('task-1', 100000)
        self.assertEqual(remesh[remesh.index('--target-polycount') + 1], '92000')  # asks low: a remesh overshoots
        with self.assertRaisesRegex(ValueError, 'ceiling'):
            meshy.remesh_arguments('task-1', 250000)
        large = meshy.remesh_arguments('task-1', 200000)  # a larger building may have 200k
        self.assertEqual(large[large.index('--target-polycount') + 1], '184000')
        building = meshy.building_arguments([self.image, self.image, self.image])
        self.assertNotIn('--target-polycount', building)
        with self.assertRaisesRegex(ValueError, 'one to four'):
            meshy.building_arguments([self.image] * 5)

    def test_the_cap_counts_estimates_until_meshy_reports_and_refuses_the_call_that_would_pass_it(self):
        run = FakeMeshy(credits=20)
        meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=run)
        meshy.submit(self.ledger, 'b', 'shack', 'building', meshy.building_arguments([self.image]), self.root / 'work', run=run)
        self.assertEqual(meshy.Ledger(self.ledger.path).committed(), 50)
        before = len(run.calls)
        with self.assertRaisesRegex(ValueError, 'cap would be exceeded'):
            meshy.submit(self.ledger, 'c', 'atm', 'prop', meshy.prop_arguments(self.image, 5000), self.root / 'work', run=run)
        self.assertEqual(len(run.calls), before)  # refused before anything was sent
        with self.assertRaisesRegex(ValueError, 'already used'):
            meshy.submit(self.ledger, 'a', 'vending', 'remesh', meshy.remesh_arguments('task-a', 9000), self.root / 'work', run=run)

    def test_the_cap_is_raised_with_the_approval_it_rests_on_and_never_lowered(self):
        self.ledger.raise_cap(120, 'user 2026-11-12: cap raised to cover the yard', today='2026-11-12')
        again = meshy.Ledger(self.ledger.path)
        self.assertEqual((again.data['cap'], again.data['raises']), (120, [{'from': 50, 'to': 120, 'reason': 'user 2026-11-12: cap raised to cover the yard', 'date': '2026-11-12'}]))
        for cap, reason, said in ((120, 'again', 'a raise goes above it'), (90, 'less', 'a raise goes above it'), (200, ' ', 'the approval it rests on'), (200.5, 'half', 'the approval it rests on')):
            with self.assertRaisesRegex(ValueError, said):
                again.raise_cap(cap, reason)
        self.assertEqual(meshy.Ledger(self.ledger.path).data['cap'], 120)

    def test_a_ledger_held_during_a_wait_does_not_drop_entries_added_meanwhile(self):
        run = FakeMeshy()
        held = meshy.Ledger(self.ledger.path)
        meshy.submit(held, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=run)
        other = meshy.Ledger(self.ledger.path)  # a second process submits while the first is still waiting
        meshy.submit(other, 'b', 'atm', 'prop', meshy.prop_arguments(self.image, 5000), self.root / 'work', run=run)
        meshy.wait(held, 'a', self.root / 'work', run=run)
        self.assertEqual([row['key'] for row in meshy.Ledger(self.ledger.path).data['entries']], ['a', 'b'])

    def test_reservations_made_at_once_cannot_pass_the_cap_or_drop_each_other(self):
        import threading
        from tools.headkit.gpu_lock import locked
        refused = []

        def reserve(number):
            try:
                meshy.Ledger(self.ledger.path).reserve(f'k{number}', 'vending', 'prop', [])
            except ValueError as error:
                refused.append(str(error))
        threads = [threading.Thread(target=reserve, args=(number,)) for number in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        after = meshy.Ledger(self.ledger.path)  # a cap of 50 holds two props of 20, however the six calls fall
        self.assertEqual((len(after.data['entries']), after.committed(), len(refused)), (2, 40, 4))
        self.assertTrue(all('cap would be exceeded' in message for message in refused))
        impatient = meshy.Ledger(self.ledger.path); impatient.PATIENCE = 0.1
        with locked(self.ledger.path):  # another call is in the middle of its change
            with self.assertRaisesRegex(ValueError, 'held by another call'):
                impatient.update('k0', state='submitted')

    def test_an_unanswered_submission_stays_counted_and_uncertain(self):
        with self.assertRaisesRegex(ValueError, 'uncertain'):
            meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work',
                         run=FakeMeshy(answer=False))
        self.assertEqual((self.ledger.entry('a')['state'], self.ledger.committed()), ('uncertain', 20))

    def test_a_prop_is_made_from_a_description_under_the_same_cap(self):
        # User, 2026-12-24: "use text to model for these two instead of image to model".
        words = 'a "gold" dragon,\n  50% worn'; run = FakeMeshy(triangle_counts=(10000,))
        arguments = meshy.text_arguments(words, 10000)
        self.assertEqual(arguments, ['--prompt', 'a "gold" dragon, 50% worn', '--target-polycount', '10000'])
        self.assertEqual(meshy.submit(self.ledger, 'words', 'dragon', 'text', arguments, self.root / 'work', run=run), 'task-words')
        call = run.calls[0]; body = json.loads(Path(call[-1][1:]).read_text(encoding='utf-8'))
        self.assertEqual(call[:-1], ['api', 'POST', '/text-to-3d', '--v2', '--data'])  # by file: cmd.exe rewrites quotes and per cent signs
        self.assertEqual((body['prompt'], body['target_polycount'], body['ai_model'], body['should_texture']), ('a "gold" dragon, 50% worn', 10000, 'meshy-t3-preview', True))
        row = self.ledger.entry('words'); self.assertEqual((row['state'], self.ledger.committed(), meshy.sent_target(row), meshy.sent_images(row)), ('submitted', 20, 10000, None))
        meshy.wait(self.ledger, 'words', self.root / 'work', run=run); self.assertEqual(run.calls[1][:3], ['text-to-3d', 'wait', 'task-words'])
        self.assertEqual(sum(meshy.download(self.ledger, 'words', self.root / 'work', self.root / 'bank', run=run).values()), 10000)  # a working model
        for wrong, count in ((' ', 10000), ('a' * 801, 10000), ('a crate', 99), ('a crate', 15001)):
            with self.assertRaises(ValueError):
                meshy.text_arguments(wrong, count)

    def test_a_submission_meshy_refuses_gives_its_reservation_back(self):
        def full(arguments, folder):  # the plan's queue is full: Meshy answers, and creates nothing
            return 1, {'ok': False, 'error': {'http_status': 429, 'message': 'NoMorePendingTasks'}}
        with self.assertRaisesRegex(ValueError, 'Meshy refused a: NoMorePendingTasks'):
            meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=full)
        self.assertEqual((meshy.Ledger(self.ledger.path).data['entries'], self.ledger.committed()), ([], 0))

        def remembered(arguments, folder):  # the CLI keeps a refused operation id and answers for Meshy the next time
            return 1, {'ok': False, 'result': {'submission': {'state': 'rejected', 'task_id': None}, 'task': None},
                       'error': {'code': 'operation_conflict', 'http_status': None, 'message': 'already rejected'}}
        with self.assertRaisesRegex(ValueError, 'use a new one'):
            meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=remembered)
        self.assertEqual(self.ledger.committed(), 0)

    def test_a_call_refused_before_it_is_sent_gives_its_reservation_back(self):
        def refuse(arguments, folder):
            raise meshy.NotSent('npm not found')
        with self.assertRaisesRegex(ValueError, 'npm not found'):
            meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=refuse)
        self.assertEqual((meshy.Ledger(self.ledger.path).data['entries'], self.ledger.committed()), ([], 0))
        with self.assertRaises(TypeError):  # no work folder: refused before anything is reserved
            meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), None, run=FakeMeshy())
        self.assertEqual(meshy.Ledger(self.ledger.path).data['entries'], [])
        meshy.submit(self.ledger, 'a', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=FakeMeshy())  # the key is free

    def test_an_incomplete_download_leaves_no_folder_in_the_way_of_the_retry(self):
        run = FakeMeshy()
        meshy.submit(self.ledger, 'p', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=run)
        meshy.wait(self.ledger, 'p', self.root / 'work', run=run)

        def cut_short(arguments, folder):
            bank = Path(arguments[arguments.index('--output-dir') + 1]); bank.mkdir(parents=True); (bank / 'texture_0.png').write_bytes(b'x')
            return 1, {}
        with self.assertRaisesRegex(ValueError, 'Download incomplete'):
            meshy.download(self.ledger, 'p', self.root / 'work', self.root / 'bank', run=cut_short)
        self.assertFalse((self.root / 'bank').exists())
        self.assertEqual(list(meshy.download(self.ledger, 'p', self.root / 'work', self.root / 'bank', run=run).values()), [9000])

    def test_a_download_says_where_the_task_record_lies_when_it_is_not_here(self):
        run = FakeMeshy()  # one ledger serves every worktree, and the record lies in the one that waited
        meshy.submit(self.ledger, 'p', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=run)
        meshy.wait(self.ledger, 'p', self.root / 'work', run=run)
        self.assertTrue(Path(self.ledger.entry('p')['task']).is_absolute())  # every worktree reads this ledger
        Path(self.ledger.entry('p')['task']).unlink()
        with self.assertRaisesRegex(ValueError, 'task record of p is not here.*worktree that waited'):
            meshy.download(self.ledger, 'p', self.root / 'work', self.root / 'bank', run=run)
        self.assertFalse((self.root / 'bank').exists())

    def test_a_full_detail_generation_is_never_downloaded_but_its_remesh_is(self):
        run = FakeMeshy(credits=30, triangle_counts=(60000, 31000))
        task = meshy.submit(self.ledger, 'gen', 'shack', 'building', meshy.building_arguments([self.image]), self.root / 'work', run=run)
        meshy.wait(self.ledger, 'gen', self.root / 'work', run=run)
        with self.assertRaisesRegex(ValueError, 'remesh gen first'):
            meshy.download(self.ledger, 'gen', self.root / 'work', self.root / 'bank-gen', run=run)
        run.triangle_counts = (1873900,)  # as a master it comes down whole, with no ceiling, and is marked as one
        self.assertEqual(list(meshy.download(self.ledger, 'gen', self.root / 'work', self.root / 'master-gen', master=True, run=run).values()),
                         [1873900])
        self.assertTrue(self.ledger.entry('gen')['master'])
        run.triangle_counts = (60000, 31000); run.credits = 5
        meshy.submit(self.ledger, 'rm', 'shack', 'remesh', meshy.remesh_arguments(task, 100000), self.root / 'work', run=run)
        meshy.wait(self.ledger, 'rm', self.root / 'work', run=run)
        counts = meshy.download(self.ledger, 'rm', self.root / 'work', self.root / 'bank-rm', run=run)
        self.assertEqual(list(counts.values()), [91000]); self.assertIs(self.ledger.entry('rm')['accepted'], True)
        self.assertEqual(self.ledger.committed(), 35)
        run.triangle_counts = (150000, 31000)  # a remesh asked to stay under 100k is held to it, though a larger building's may pass it
        with self.assertRaisesRegex(ValueError, 'exceeds 100000'):
            meshy.download(self.ledger, 'rm', self.root / 'work', self.root / 'bank-rm-large', run=run)
        self.assertIs(self.ledger.entry('rm')['accepted'], False)
        meshy.submit(self.ledger, 'rm2', 'shack', 'remesh', meshy.remesh_arguments(task, 200000), self.root / 'work', run=run)
        meshy.wait(self.ledger, 'rm2', self.root / 'work', run=run)
        self.assertIs(meshy.download(self.ledger, 'rm2', self.root / 'work', self.root / 'bank-rm2', run=run) and self.ledger.entry('rm2')['accepted'], True)
        run.triangle_counts = (190000, 31000)
        with self.assertRaisesRegex(ValueError, 'exceeds 200000'):
            meshy.download(self.ledger, 'rm2', self.root / 'work', self.root / 'bank-rm2-over', run=run)
        self.assertEqual([meshy._ceiling({'operation': 'remesh', 'arguments': meshy.remesh_arguments(task, asked)}) for asked in (60000, 100000, 123457, 200000)],
                         [100000, 100000, 123457, 200000])
        self.assertEqual(meshy._ceiling({'operation': 'prop', 'arguments': []}), 100000)
        with self.assertRaisesRegex(ValueError, 'already a reduced model'):
            meshy.download(self.ledger, 'rm', self.root / 'work', self.root / 'master-rm', master=True, run=run)

    def test_a_model_over_the_ceiling_is_reported_not_accepted(self):
        run = FakeMeshy(triangle_counts=(103196,))
        meshy.submit(self.ledger, 'p', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=run)
        meshy.wait(self.ledger, 'p', self.root / 'work', run=run)
        with self.assertRaisesRegex(ValueError, 'exceeds 100000'):
            meshy.download(self.ledger, 'p', self.root / 'work', self.root / 'bank', run=run)
        self.assertIs(self.ledger.entry('p')['accepted'], False)  # on record, so its folder is not taken for a working model

    def test_a_failed_task_is_settled_at_what_meshy_charged(self):
        run = FakeMeshy(status='FAILED', credits=0)
        meshy.submit(self.ledger, 'p', 'vending', 'prop', meshy.prop_arguments(self.image, 6000), self.root / 'work', run=run)
        with self.assertRaisesRegex(ValueError, 'FAILED'):
            meshy.wait(self.ledger, 'p', self.root / 'work', run=run)
        self.assertEqual((self.ledger.entry('p')['state'], self.ledger.committed()), ('failed', 0))

    def test_arguments_cmd_would_rewrite_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'cannot contain'):
            meshy.run_cli(['image-to-3d', 'create', '--texture-prompt', 'red & blue'], self.root / 'x')


if __name__ == '__main__':
    unittest.main()
