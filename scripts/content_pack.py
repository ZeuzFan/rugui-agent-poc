#!/usr/bin/env python3
"""Rugui Agent POC: offline product selection, content-pack planning and review records."""
import argparse
import json
from pathlib import Path
import sys

if __package__:
    from .pack_rules import build, select_product, parse_json, SCENES, MODES
    from .pack_review import template, verify
else:
    from pack_rules import build, select_product, parse_json, SCENES, MODES
    from pack_review import template, verify


def as_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def task_cards(plan):
    """All cards are planning requests, never transport or executable permission."""
    ctx = plan['context']
    step = plan['source_step']
    cards = [
        {'id': step, 'title': '确定系列、情感线、故事核与白底原型' if step == 'design' else '核对来源、白底图和使用边界',
         'guide': 'product-source.md', 'facts': plan['product'], 'depends_on': [],
         'open_items': plan['common_blockers']},
        {'id': 'visual', 'title': '比较候选方向，选定一张视觉样板', 'guide': 'studio.md',
         'facts': plan['product'], 'depends_on': [step], 'open_items': plan['common_blockers']},
    ]
    for task in plan['tasks']:
        name = task['id']
        after = [name[:-len('-marked')]] if name.endswith('-marked') else ['visual']
        cards.append({**task, 'depends_on': after})
    cards.extend([
        {'id': 'review', 'title': '逐模块检查并人工判定', 'guide': 'pack-review.md',
         'depends_on': [t['id'] for t in plan['tasks']]},
        {'id': 'delivery', 'title': '本地归档，另行确认发送与发布', 'guide': 'pack-review.md', 'depends_on': ['review']},
    ])
    for card in cards:
        yield {'context': ctx, 'scope': 'plan-only', 'publication': 'not-authorized', **card}


def board(plan):
    c = plan['context']

    def md(v):
        return str(v).replace('\\', '\\\\').replace('|', '\\|').replace('<', '&lt;').replace('>', '&gt;').replace('[', '\\[')

    lines = ['# Rugui Agent POC · 一体化内容包', '', f"{c['run_id']} · {c['revision']} · **只排产，未制作或发布**", '',
             f"**{SCENES[c['source']]}** ｜ {'A · 模仿' if c['route']=='reference-led' else 'B · 创意'} ｜ "
             f"{c['product_id']} {md(plan['product']['label'])}", '',
             f"白底基准候选：{c['white_id'] or '待提供'}；辅助视角：{'、'.join(plan['product']['view_ids']) or '无'}；视觉样板：{c['visual_id'] or '待选'}。",
             '', '不可改变：' + ('；'.join(md(t) for t in plan['product']['locks']) or '待核对'), '',
             '本次视觉建议：' + ('；'.join(md(t) for t in plan['product']['visual_notes']) or '待提案，非固定品牌规则'), '',
             '## 本轮先做', '', '先完成' + ('系列设计与白底原型' if plan['source_step']=='design' else '产品核对') + '，再锁定一张视觉样板。', '']
    if plan['source_step'] == 'design':
        for field, name in [('series', '系列'), ('emotion', '情感线'), ('story_core', '故事核')]:
            lines.append(f"- {name}：{md(plan['product'].get(field) or '待拟定')}")
    lines.extend('- [ ] ' + x for x in plan['common_blockers'])
    if not plan['common_blockers']:
        lines.append('本次档案公共检查已齐；仍需核对真实授权和每个任务的条件。')
    lines += ['', '外部生成服务：' + (plan['external_ai_provider'] or '未授权，不上传') + '。费用、实际执行与发布需另行确认。', '']
    if plan['schedule']:
        lines.extend(['## 节点排期（未创建提醒）', ''])
        for entry in plan['schedule']:
            lines.append('- {milestone}　{due}　{action}；建议提醒日 {remind_on}'.format(**entry))
    lines += ['', '## 交付任务', '', '每个模块均需检查上方公共条件。下表列出额外缺项。', '',
              '| 任务 | 交付项数 | 表达边界 | 本模块还缺 |', '|---|---:|---|---|']
    for task in plan['tasks']:
        extra = task['blockers'][len(plan['common_blockers']):]
        lines.append(f"| [{task['title']}](tasks/{task['id']}.json) | {len(task['outputs'])} | {MODES[task['mode']]} | {'；'.join(extra) or '—'} |")
    lines += ['', '交付项包含文字字段及同图水印版本，不等于独立创意数量。', '']
    lines.append('渠道清单：小红书封面、内页、标题、正文、标签；公众号长图文；朋友圈转发图；抖音和视频号分别交标题及封面。仅做上表所选任务。')
    if plan['campaign']:
        lines.append('活动还需交负责人确认的机制、分阶段内容、物料、企微承接和复盘计划。')
    lines.append('')
    lines.extend('- ' + item for item in plan['excluded'])
    lines += ['', '## 交接', '', '先核对任务卡与原图，按授权范围制作；填验收单副本，失败只退回对应模块。未完工不标合格。',
              '', '[完整清单](plan.json) · [人工验收单模板](review-template.json)']
    return '\n'.join(lines) + '\n'


def write_plan(plan, out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    (out/'tasks').mkdir(mode=0o700)
    for name, value in [('plan', plan), ('review-template', template(plan))]:
        (out/(name + '.json')).write_text(as_json(value), encoding='utf-8')
    for card in task_cards(plan):
        (out/'tasks'/(card['id'] + '.json')).write_text(as_json(card), encoding='utf-8')
    (out/'WORKBOARD.md').write_text(board(plan), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    select = sub.add_parser('select', help='从启用款中优先匹配热点，否则按上次使用日期轮排')
    select.add_argument('catalog', type=Path)
    plan = sub.add_parser('plan', help='只生成本地计划，不制作、上传、提醒或发布')
    plan.add_argument('brief', type=Path)
    plan.add_argument('--out', type=Path, help='用全新目录存放中文看板、任务卡和验收模板')
    check = sub.add_parser('check', help='对照本轮 brief 检查人工验收记录和文件摘要')
    check.add_argument('brief', type=Path)
    check.add_argument('review', type=Path, help='文件路径以验收单所在目录为根')
    args = parser.parse_args(argv)
    try:
        if args.action == 'select':
            result = select_product(parse_json(args.catalog.read_text(encoding='utf-8')))
        else:
            plan = build(args.brief.read_bytes())
            if args.action == 'check':
                report = parse_json(args.review.read_text(encoding='utf-8'))
                result = verify(plan, report, args.review.parent)
                print(as_json(result), end='')
                return int(bool(result['blockers']))
            result = plan
            if args.out:
                write_plan(plan, args.out)
                result = {'scope': 'plan-only', 'board': str(args.out/'WORKBOARD.md'), 'tasks': len(plan['tasks']),
                          'blocked': [t['id'] for t in plan['tasks'] if t['blockers']]}
        print(as_json(result), end='')
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(f'无法处理：{exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
