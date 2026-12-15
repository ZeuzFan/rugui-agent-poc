#!/usr/bin/env python3
"""Prepare or check an offline, review-only handoff. No network or plan writes."""
import argparse
from decimal import InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__:
    from .validate_plan import parse_json, validate
else:
    from validate_plan import parse_json, validate


def prepare(data):
    """Accept original plan bytes, including drafts; export only review fields."""
    plan = parse_json(data.decode('utf-8'))
    errors = validate(plan, 'proposal')
    if errors:
        raise ValueError('; '.join(errors))
    board = plan.get('storyboard')
    if board is None:
        raise ValueError('storyboard: a draft or selected storyboard is required for shot review')
    if board.get('run_id') != plan['run_id']:
        raise ValueError('storyboard.run_id: verify the original task before handing off a legacy draft')
    option = next(item for item in plan['options'] if item['id'] == board['option_id'])
    context = {
        'scope': 'review-only', 'run_id': plan['run_id'], 'proposal_revision': plan['proposal_revision'],
        'storyboard_revision': board['revision'], 'option_id': board['option_id'],
        'plan_sha256': sha256(data).hexdigest(),
    }
    shots = []
    used_sources = set()
    for item in board['shots']:
        # Preserve declared decimal times exactly, including sub-second cuts.
        shot = {key: item[key] for key in ('id', 'instruction', 'purpose', 'shows_product', 'source_ids', 'blocker') if key in item}
        shot.update(start=str(item['start']), end=str(item['end']))
        shots.append(shot)
        used_sources.update(item['source_ids'])
    return {
        'context': context, 'route': plan['route'], 'selected': plan.get('selection') is not None,
        'concept': {key: option[key] for key in ('title', 'hook', 'zoom')},
        'sources': [{key: item[key] for key in ('id', 'role', 'use')}
                    for item in plan['assets'] if item['id'] in used_sources],
        'duration_seconds': str(plan['duration_seconds']), 'shots': shots,
    }


def check(packet, response):
    """A complete review may report blockers. It never implies consent to produce."""
    if not isinstance(response, dict) or set(response) != {'context', 'findings'}:
        raise ValueError('reply: only context and findings are allowed')
    if packet['context'] != response['context']:
        raise ValueError('context: stale or mismatched run, revision, option, fingerprint or scope')
    pending = {shot['id']: shot for shot in packet['shots']}
    findings = response['findings']
    if not isinstance(findings, list):
        raise ValueError('findings: expected an array')
    counts = dict(ok=0, revise=0, blocked=0)
    for i, finding in enumerate(findings):
        if not isinstance(finding, dict) or set(finding) != {'shot_id', 'status', 'evidence', 'next_action'}:
            raise ValueError(f'findings[{i}]: expected only shot_id, status, evidence and next_action')
        if not all(isinstance(value, str) and value.strip() for value in finding.values()):
            raise ValueError(f'findings[{i}]: all fields require non-empty text')
        shot_id, status = finding['shot_id'], finding['status']
        if shot_id not in pending:
            raise ValueError(f'findings[{i}]: unknown or repeated shot {shot_id!r}')
        if status not in counts:
            raise ValueError(f'findings[{i}]: expected ok, revise or blocked')
        if pending.pop(shot_id).get('blocker') and status != 'blocked':
            raise ValueError(f'findings[{i}]: a declared blocker cannot be cleared by a reviewer')
        counts[status] += 1
    if pending:
        raise ValueError('findings: missing shots ' + ', '.join(pending))
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--check-reply', type=Path, help='Check a review against the original, unchanged plan')
    args = parser.parse_args(argv)
    try:
        packet = prepare(args.plan.read_bytes())
        if args.check_reply is None:
            print(json.dumps(packet, ensure_ascii=False, indent=2))
        else:
            response = parse_json(args.check_reply.read_text(encoding='utf-8'))
            print(json.dumps({'review_only': True, 'findings': check(packet, response)}))
    except (OSError, ValueError, InvalidOperation, RecursionError) as exc:
        print(f'Cannot hand off: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
