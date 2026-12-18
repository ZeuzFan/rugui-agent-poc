from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.content_pack import build, board, task_cards, template, verify
from scripts.pack_rules import select_product
from tests.test_validate_plan import completed_plan

ROOT = Path(__file__).resolve().parents[1]


def sample(name='custom'):
    return json.loads((ROOT / 'examples' / f'pack-{name}.json').read_bytes())


def pack(brief):
    return build(json.dumps(brief, ensure_ascii=False).encode('utf-8'))


def index(plan):
    return {task['id']: task for task in plan['tasks']}


def ready():
    b = sample('scoped')
    del b['clearances']['story']
    del b['clearances']['mechanism']
    b['event'] = None
    return b


class PackTests(unittest.TestCase):
    def test_two_sources_times_two_routes(self):
        for source in ('custom', 'event'):
            for route in ('reference-led', 'concept-led'):
                with self.subTest(source=source, route=route):
                    b = sample(source)
                    b.update(route=route, reference_id='R1' if route == 'reference-led' else None)
                    plan = pack(b)
                    self.assertEqual(plan['source_step'], 'design' if source == 'event' else 'intake')
                    self.assertEqual(plan['context']['route'], route)
                    self.assertTrue({'studio', 'studio-marked', 'video', 'xiaohongshu', 'wechat',
                                     'moments', 'douyin', 'channels'} <= set(index(plan)))
                    self.assertEqual('campaign' in index(plan), source == 'event')
                    self.assertTrue(all(c['scope'] == 'plan-only' for c in task_cards(plan)))

    def test_unknown_origin_only_preflight(self):
        b = ready()
        b['source'] = 'unconfirmed'
        plan = pack(b)
        self.assertTrue(all(t['blockers'] and t['mode'] == 'product-only' for t in plan['tasks']))
        self.assertNotIn('model', index(plan))
        self.assertIn('确认产品来源', board(plan))

    def test_fictional_requires_event_and_concept(self):
        b = sample('event')
        for key in ('series', 'emotion', 'story_core'):
            b['product'].pop(key)
        text = board(pack(b))
        for name in ('系列名', '情感线', '故事核', '白底', 'Logo', '模特', '尺寸'):
            self.assertIn(name, text)
        b['event'] = None
        with self.assertRaisesRegex(ValueError, '节点'):
            pack(b)

    def test_explicit_story_not_inferred_from_relationship_or_file(self):
        for state in ('pending', 'revoked', 'denied', None):
            b = sample('scoped')
            if state:
                b['clearances']['story']['status'] = state
            else:
                b['clearances'].pop('story')
            p = pack(b)
            self.assertTrue(all(t['mode'] == 'product-only' for t in p['tasks']))
            self.assertNotIn('model', index(p))
            for private in ('DEMO-S1', '友情', 'DEMO-CONSENT'):
                self.assertNotIn(private, json.dumps(p, ensure_ascii=False))
                self.assertNotIn(private, json.dumps(list(task_cards(p)), ensure_ascii=False))
            self.assertIn('studio', index(p))

    def test_story_is_channel_specific_and_model_needs_clearance(self):
        p = pack(sample('scoped'))
        for card in task_cards(p):
            if card['id'] == 'wechat':
                self.assertEqual(card['mode'], 'verified-story')
                self.assertEqual(card['facts']['emotion'], '友情')
            else:
                self.assertNotIn('story_id', card.get('facts', {}))
                self.assertNotIn('emotion', card.get('facts', {}))
        self.assertTrue(index(p)['model']['blockers'])
        self.assertEqual(index(p)['model']['facts']['only_for'], ['wechat'])
        self.assertFalse(index(p)['studio']['blockers'])
        self.assertFalse(index(p)['campaign']['blockers'])
        self.assertIsNone(p['external_ai_provider'])

    def test_conflicting_or_incomplete_permissions(self):
        for name, field, value in [('story', 'emotion', '爱情'), ('story', 'channels', []),
                                   ('story', 'product_id', 'OTHER'), ('story', 'ref', ''),
                                   ('story', 'channels', ['all']), ('story', 'status', True),
                                   ('visual', 'white_id', 'OTHER'), ('visual', 'route', 'reference-led'),
                                   ('white', 'white_id', 'P2'), ('images', 'asset_ids', ['P2']),
                                   ('mechanism', 'event_name', '另一天')]:
            with self.subTest(name=name, field=field):
                b = sample('scoped')
                b['clearances'][name][field] = value
                with self.assertRaises(ValueError):
                    pack(b)

    def test_model_true_scale_and_watermark_are_independent(self):
        b = sample('scoped')
        b['clearances']['model'] = {'status': 'approved', 'ref': 'EXAMPLE', 'product_id': 'DEMO-02', 'model_id': 'DEMO-M1'}
        b.pop('watermark_id')
        t = index(pack(b))
        self.assertFalse(t['model']['blockers'])
        self.assertTrue(t['model-marked']['blockers'])
        self.assertTrue(t['studio-marked']['blockers'])
        self.assertEqual(t['model']['outputs'], ['wear-01.clean', 'model-01.clean', 'model-02.clean'])
        self.assertEqual(t['model']['mode'], 'model-only')
        b['product'].pop('scale_ref')
        self.assertTrue(index(pack(b))['model']['blockers'])
        b['channels'] = ['douyin']
        del b['video_targets']
        self.assertNotIn('model', index(pack(b)))

    def test_external_ai_independent_from_image_rights(self):
        b = ready()
        b['clearances']['external_ai'] = {**b['clearances']['images'], 'provider': 'fixture'}
        self.assertEqual(pack(b)['external_ai_provider'], 'fixture')
        b['clearances']['external_ai']['asset_ids'] = ['P1']
        with self.assertRaisesRegex(ValueError, 'external_ai'):
            pack(b)

    def test_real_event_keeps_real_product_and_requires_rules(self):
        b = ready()
        b['event'] = {'name': '测试日', 'date': '2027-01-20', 'major': True, 'campaign': False}
        plan = pack(b)
        self.assertEqual(plan['context']['source'], 'custom')
        self.assertEqual(plan['source_step'], 'intake')
        self.assertEqual(index(plan)['campaign']['mode'], 'product-only')
        self.assertTrue(index(plan)['campaign']['blockers'])
        self.assertFalse(index(plan)['studio']['blockers'])
        self.assertEqual([e['due'] for e in plan['schedule']], ['2026-12-21', '2027-01-05', '2027-01-17'])
        self.assertEqual(plan['schedule'][-1]['remind_on'], '2027-01-15')
        b['event']['major'] = False
        self.assertNotIn('campaign', index(pack(b)))
        b['event']['campaign'] = True
        self.assertIn('campaign', index(pack(b)))

    def test_holiday_lead_and_weekend(self):
        b = sample('event')
        plan = pack(b)
        self.assertEqual([e['due'] for e in plan['schedule']], ['2027-01-04', '2027-01-19', '2027-01-31'])
        self.assertEqual(plan['schedule'][-1]['remind_on'], '2027-01-29')
        b['event']['extra_days'] = 0
        with self.assertRaisesRegex(ValueError, '长假'):
            pack(b)

    def test_quantity_targets_and_no_reference(self):
        b = sample()
        b['route'] = 'reference-led'
        b['quantities'] = {'video': 2, 'inner': 6, 'macro': 4}
        b['video_targets'] = ['one', 'two']
        p = pack(b)
        t = index(p)
        self.assertTrue(any('参考素材' in item for item in p['common_blockers']))
        self.assertEqual(t['video']['outputs'], ['one', 'two'])
        self.assertEqual(len(t['studio']['outputs']), 6)
        self.assertEqual(len(t['xiaohongshu']['outputs']), 10)
        self.assertEqual(t['channels']['outputs'], ['title', 'cover'])
        b['video_targets'] = ['only-one']
        with self.assertRaisesRegex(ValueError, 'video_targets'):
            pack(b)

    def test_same_brand_and_appearance_across_modules(self):
        b = sample('scoped')
        b.update(brand_revision='demo-1', visual_notes=['测试构图，不是品牌规则'])
        p = pack(b)
        for card in task_cards(p):
            self.assertEqual(card['context']['brand_revision'], 'demo-1')
            self.assertEqual(card['context']['white_id'], 'P1')
            if 'facts' in card:
                self.assertEqual(card['facts']['visual_notes'], b['visual_notes'])
        self.assertIn('测试构图', board(p))

    def test_story_not_in_nonmatching_subset_and_no_unrequested_campaign(self):
        b = sample('scoped')
        del b['event']
        del b['clearances']['mechanism']
        b['channels'] = ['xiaohongshu', 'video']
        p = pack(b)
        self.assertEqual(set(index(p)), {'studio', 'studio-marked', 'xiaohongshu', 'video'})
        self.assertNotIn('DEMO-S1', json.dumps(p))
        self.assertNotIn('友情', board(p))

    def test_bad_input_fails_closed(self):
        for field, value in [('source', 'real-ish'), ('route', 'B'), ('channels', ['wechat', 'wechat']),
                             ('publish_now', True), ('revision', '../test'), ('clearances', {'story': True}),
                             ('quantities', {'inner': True}), ('quantities', {'model': 1}),
                             ('event', {'name': 'test', 'date': '2027-02-29', 'major': True}),
                             ('reference_id', 'P1'), ('logo_id', 'P2')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                pack({**sample(), field: value})
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            build(b'{"source":"custom","source":"fictional"}')
        b = sample()
        b['product']['story_core'] = 'private'
        with self.assertRaisesRegex(ValueError, 'story_core'):
            pack(b)

    def test_select_hot_then_rotation(self):
        b = sample('catalog')
        self.assertEqual(select_product(b)['product_id'], 'DEMO-02')
        b['hot_tags'] = ['no-match']
        self.assertEqual(select_product(b)['product_id'], 'DEMO-01')
        b['products'][0]['last_used'] = '2026-10-01'
        self.assertEqual(select_product(b)['product_id'], 'DEMO-02')
        for product in b['products']:
            product['active'] = False
        with self.assertRaisesRegex(ValueError, '没有启用'):
            select_product(b)

    def test_installable_cli_and_safe_resume(self):
        with TemporaryDirectory() as d:
            run = Path(d)/'run'
            subprocess.run([sys.executable, '-B', str(ROOT/'install.py'), '--skills-dir', d], check=True, capture_output=True)
            skill = Path(d)/'rugui-content'
            cmd = [sys.executable, '-B', str(skill/'scripts/content_pack.py')]
            for card in task_cards(pack(sample('scoped'))):
                self.assertTrue((skill / card['guide']).is_file())
            self.assertTrue((skill/'templates/content-brief.json').is_file())
            demo = ROOT/'examples/pack-custom.json'
            plan = cmd + ['plan', str(demo), '--out', str(run)]
            self.assertEqual(json.loads(subprocess.check_output(plan, cwd=d))['scope'], 'plan-only')
            self.assertEqual(subprocess.run(plan, capture_output=True, cwd=d).returncode, 2)
            result = subprocess.run(cmd+['check', str(demo), str(run/'review-template.json')], cwd=d, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)['result'], 'needs-review')
            self.assertTrue((run/'WORKBOARD.md').exists())
            self.assertTrue((run/'tasks'/'delivery.json').exists())
            self.assertEqual(json.loads(subprocess.check_output(cmd+['select', str(ROOT/'examples/pack-catalog.json')], cwd=d))['product_id'], 'DEMO-02')


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.brief = ready()
        self.board = completed_plan()
        self.brief['run_id'] = self.board['run_id']
        self.plan = pack(self.brief)
        self.report = template(self.plan)
        self.cards = self.report['reviews']
        for name, card in self.cards.items():
            card.update(reviewer='synthetic-reviewer', evidence='simulated review')
            card['checks'] = dict.fromkeys(card['checks'], 'pass')
            for unit, file in card['files'].items():
                # Byte fixtures test record integrity, not the ability to render or judge media.
                file.update(self.file(name + '-' + unit, (name + unit).encode()))
        self.video = self.cards['video']['files']['douyin-9x16-v1']
        self.board['pack_context'] = {'brief_sha256': self.plan['context']['brief_sha256'],
                                      'target': 'douyin-9x16-v1', 'product_id': 'DEMO-02'}
        self.update_board()

    def file(self, name, content):
        (self.root/name).write_bytes(content)
        return {'path': name, 'sha256': sha256(content).hexdigest()}

    def update_board(self):
        self.video['plan'] = self.file('video.json', json.dumps(self.board, default=float).encode())

    def result(self):
        return verify(self.plan, self.report, self.root)

    def test_complete_is_not_publishing(self):
        result = self.result()
        self.assertEqual(result['blockers'], {})
        self.assertEqual(result['result'], 'records-complete')
        self.assertEqual(result['publication'], 'not-authorized')

    def test_cannot_award_pass_by_overwriting_mode_or_removing_tasks(self):
        self.cards['wechat']['mode'] = 'verified-story'
        self.assertIn('wechat', self.result()['blockers'])
        self.cards.pop('wechat')
        with self.assertRaisesRegex(ValueError, 'reviews'):
            self.result()

    def test_no_human_no_pass(self):
        self.cards['studio']['checks']['human'] = 'not-checked'
        self.assertEqual(set(self.result()['blockers']), {'studio', 'studio-marked'})
        self.cards['moments']['reviewer'] = ''
        self.assertIn('moments', self.result()['blockers'])

    def test_stale_document_detected_even_with_same_version(self):
        self.brief['product']['locks'].append('新约束')
        with self.assertRaisesRegex(ValueError, 'context'):
            verify(pack(self.brief), self.report, self.root)

    def test_missing_changed_and_external_artifacts_rejected(self):
        path = self.root/self.cards['wechat']['files']['article']['path']
        path.write_text('changed')
        self.assertIn('wechat', self.result()['blockers'])
        path.unlink()
        self.assertIn('wechat', self.result()['blockers'])
        with TemporaryDirectory() as ext:
            outside = Path(ext)/'private'
            outside.write_text('outside')
            path.symlink_to(outside)
            self.assertIn('wechat', self.result()['blockers'])
        self.cards['wechat']['files']['article']['path'] = '../private'
        self.assertIn('wechat', self.result()['blockers'])

    def test_duplicate_and_missing_watermark_rejected(self):
        pair = self.cards['studio-marked']['files']
        pair['still-01.marked'] = self.cards['studio']['files']['still-01.clean']
        self.assertIn('studio-marked', self.result()['blockers'])
        pair.pop('macro-01.marked')
        self.assertIn('studio-marked', self.result()['blockers'])

    def test_video_cannot_reuse_approval_or_other_product(self):
        for edit in ('approval', 'source', 'target', 'run', 'hybrid'):
            with self.subTest(edit=edit):
                backup = deepcopy(self.board)
                if edit == 'approval':
                    del self.board['production_approval']
                elif edit == 'source':
                    self.board['assets'].append({'role': 'product', 'id': 'WRONG', 'note': 'unrelated', 'use': 'cleared-for-run'})
                elif edit == 'target':
                    self.board['pack_context']['target'] = 'other'
                elif edit == 'hybrid':
                    self.board['storyboard']['production_mode'] = self.board['production_approval']['production_mode'] = 'hybrid'
                else:
                    self.board['run_id'] = 'other'
                self.update_board()
                self.assertIn('video', self.result()['blockers'])
                self.board = backup
                self.update_board()
