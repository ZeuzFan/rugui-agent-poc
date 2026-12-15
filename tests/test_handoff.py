from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

from scripts.review_handoff import check, prepare

ROOT = Path(__file__).resolve().parents[1]


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = (ROOT / 'examples/selected-concept.json').read_bytes()
        self.packet = prepare(self.data)
        self.reply = {
            'context': deepcopy(self.packet['context']),
            'findings': [
                {'shot_id': shot['id'], 'status': 'blocked' if shot.get('blocker') else 'ok',
                 'evidence': shot.get('blocker', 'Plan states the front source; media was not inspected.'),
                 'next_action': 'Confirm clearance and inspect before production.'}
                for shot in self.packet['shots']
            ],
        }

    def test_read_only_roundtrip_is_not_production_clearance(self):
        self.assertEqual(check(self.packet, self.reply), {'blocked': 2, 'ok': 1, 'revise': 0})
        self.assertEqual(self.packet['shots'][0]['end'], '5.25')
        self.assertEqual(self.packet['context']['scope'], 'review-only')

    def test_no_export_of_private_fields_or_unselected_alternatives(self):
        plan = json.loads(self.data)
        plan['assets'][0]['path'] = 'PRIVATE_FILE'
        plan['assets'].append({'id': 'PRIVATE_INPUT', 'role': 'reference', 'use': 'analysis-only', 'note': 'PRIVATE'})
        plan['options'][1]['hook'] = 'PRIVATE_ALTERNATIVE'
        plan['production_approval'] = {'scope': 'PRIVATE_APPROVAL'}
        plan['storyboard']['shots'][0]['notes'] = 'PRIVATE_NOTES'
        packet = prepare(json.dumps(plan).encode())
        self.assertNotIn('PRIVATE_', json.dumps(packet))
        self.assertEqual(packet['sources'], [{'id': 'P1', 'role': 'product', 'use': 'cleared-for-run'}])

    def test_rejects_stale_or_wrong_scope_replies(self):
        for name in self.packet['context']:
            with self.subTest(name=name):
                changed = deepcopy(self.reply)
                changed['context'][name] = 'different'
                with self.assertRaisesRegex(ValueError, 'context'):
                    check(self.packet, changed)
        changed_plan = json.loads(self.data)
        changed_plan['storyboard']['shots'][0]['instruction'] = 'Different cut, same version label.'
        with self.assertRaisesRegex(ValueError, 'context'):
            check(prepare(json.dumps(changed_plan).encode()), self.reply)

    def test_rejects_missing_duplicate_unknown_and_unblocked_results(self):
        findings = self.reply['findings']
        for invalid in (findings[:2], findings + [findings[0]], [{**findings[0], 'shot_id': 'S9'}],
                        [{**findings[0], 'status': 'ok'}] + findings[1:]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check(self.packet, {**self.reply, 'findings': invalid})

    def test_reviewer_cannot_supply_new_authorization(self):
        with self.assertRaises(ValueError):
            check(self.packet, {**self.reply, 'production_approval': {'scope': 'produce'}})
        self.reply['findings'][0]['selection'] = 'B2'
        with self.assertRaises(ValueError):
            check(self.packet, self.reply)

    def test_cli_in_clean_project(self):
        with TemporaryDirectory() as d:
            base = Path(d)
            subprocess.run([sys.executable, str(ROOT / 'install.py'), '--skills-dir', d],
                           check=True, capture_output=True)
            cmd = [sys.executable, '-B', str(base / 'rugui-content/scripts/review_handoff.py'),
                   str(ROOT / 'examples/selected-concept.json')]
            self.assertEqual(json.loads(subprocess.check_output(cmd, cwd=d)), self.packet)
            path = base / 'result.json'
            path.write_text(json.dumps(self.reply), encoding='utf-8')
            outcome = json.loads(subprocess.check_output(cmd + ['--check-reply', str(path)], cwd=d))
            self.assertEqual(outcome, {'review_only': True, 'findings': {'blocked': 2, 'revise': 0, 'ok': 1}})

    def test_draft_can_be_reviewed_without_a_selection(self):
        plan = json.loads(self.data)
        del plan['selection']
        self.assertFalse(prepare(json.dumps(plan).encode())['selected'])
        del plan['storyboard']['run_id']
        with self.assertRaisesRegex(ValueError, 'storyboard.run_id'):
            prepare(json.dumps(plan).encode())
        del plan['storyboard']
        with self.assertRaisesRegex(ValueError, 'storyboard'):
            prepare(json.dumps(plan).encode())
