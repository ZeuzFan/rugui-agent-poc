"""Exhaustive compound gates and seeded fractional timeline checks, offline only."""
from copy import deepcopy
from decimal import Decimal
from itertools import product
from random import Random
import unittest

from scripts.validate_plan import validate
if __package__:
    from .test_validate_plan import completed_plan, example
else:
    from test_validate_plan import completed_plan, example


class MatrixTests(unittest.TestCase):
    def test_compound_production_gates(self):
        # Expected outcomes are defined independently of the validator constants.
        base = completed_plan()
        ref = example('reference-only.json')
        modes = ['local-edit', 'generation', 'hybrid']
        statuses = ['supported', 'needs-capture', 'requires-generation', 'not-transferable']
        for route, mode, consent, status, scope, cleared in product(
            ['reference-led', 'concept-led'], modes, modes, statuses, ['produce', 'review-only'], [False, True]
        ):
            plan = deepcopy(base)
            plan['route'] = route
            plan['storyboard']['production_mode'] = mode
            plan['production_approval'].update(production_mode=consent, scope=scope)
            plan['assets'].extend(ref['assets'])
            plan['reference_transfers'] = [dict(ref['reference_transfers'][0], status=status)]
            if not cleared:
                plan['assets'][0]['use'] = 'pending'
            eligible = route == 'concept-led' or status == 'supported' or (
                status == 'requires-generation' and mode != 'local-edit')
            expected = eligible and mode == consent and scope == 'produce' and cleared
            with self.subTest(route=route, mode=mode, consent=consent, status=status, scope=scope, cleared=cleared):
                self.assertEqual(not validate(plan, 'production'), expected)

    def test_seeded_timeline_boundaries(self):
        rng = Random(20261213)
        plan = completed_plan()
        shots = plan['storyboard']['shots']
        for number in range(100):
            # 100 positive cases; for each, a one-millisecond gap and overlap.
            ends = [Decimal(n) / 1000 for n in sorted(rng.sample(range(100, 30001, 5), 3))]
            plan['duration_seconds'] = ends[-1]
            for shot, start, end in zip(shots, [0] + ends, ends):
                shot.update(start=start, end=end)
            for change in (0, -1, 1):
                shots[1]['start'] = ends[0] + Decimal(change) / 1000
                with self.subTest(number=number, change=change):
                    self.assertEqual(not validate(plan, 'production'), change == 0)
