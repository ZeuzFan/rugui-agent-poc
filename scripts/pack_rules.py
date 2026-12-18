"""Business rules for a single Rugui Agent POC content pack. No network or media I/O."""
from datetime import date, timedelta
from hashlib import sha256
import re

if __package__:
    from .validate_plan import parse_json, ROUTES
else:
    from validate_plan import parse_json, ROUTES

SCHEMA = 'rugui-pack/0.3'
CHANNELS = ('video', 'xiaohongshu', 'wechat', 'moments', 'douyin', 'channels', 'campaign')
SCENES = {'fictional': '节点 · 虚构设计', 'custom': '真实客订', 'unconfirmed': '来源待确认 · 仅内部选片'}
MODES = {'product-only': '只展示产品，不写客户情境或故事',
         'fictional': '品牌虚构叙事，不冒充客订', 'verified-story': '只使用本渠道获准的真实情境与原情感线',
         'model-only': '仅做比例展示，不扮演客户或重演故事'}
# Defaults are a pilot production floor, not permanent channel or brand settings.
DEFAULTS = {'still': 1, 'macro': 1, 'detail': 1, 'wear': 1, 'model': 2, 'video': 1, 'inner': 3}
MILESTONES = ((30, '确定产品、故事范围和活动机制'), (15, '完成商片、视频与图文物料'), (3, '人工核稿和排期'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def obj(value, label, allowed):
    require(isinstance(value, dict), f'{label}: 应为对象')
    unknown = set(value) - set(allowed.split())
    require(not unknown, f'{label}: 未知字段 {sorted(unknown)}')
    return value


def text(value, label):
    require(isinstance(value, str) and value.strip() == value and value and not any(ord(c) < 32 for c in value),
            f'{label}: 应为单行非空文本')
    return value


def key(value, label):
    require(isinstance(value, str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}', value),
            f'{label}: 请用短 ID，不传路径、链接或客户信息')
    return value


def items(values, label, check=text):
    require(isinstance(values, list), f'{label}: 应为列表')
    for value in values:
        check(value, label)
    require(len(set(values)) == len(values), f'{label}: 不允许重复')
    return values


def iso(value, label):
    try:
        parsed = date.fromisoformat(text(value, label))
    except ValueError:
        raise ValueError(f'{label}: 应为有效的 YYYY-MM-DD') from None
    require(parsed.isoformat() == value, f'{label}: 应为 YYYY-MM-DD')
    return parsed


def select_product(catalog):
    """Only consider active products; a matching topic breaks into the rotation first."""
    obj(catalog, 'catalog', 'hot_tags products')
    hot = set(items(catalog.get('hot_tags', []), 'hot_tags'))
    rows = catalog.get('products')
    require(isinstance(rows, list), 'products: 应为列表')
    seen, ranked = set(), []
    for row in rows:
        obj(row, 'product', 'id active tags last_used')
        pid = key(row.get('id'), 'product.id')
        require(pid not in seen and type(row.get('active')) is bool, 'product: 重复 ID 或 active 非布尔值')
        seen.add(pid)
        if not row['active']:
            continue
        matched = sorted(hot.intersection(items(row.get('tags', []), 'tags')))
        last = row.get('last_used')
        if last is not None:
            iso(last, 'last_used')
        ranked.append((not matched, last or '', pid, matched))
    require(ranked, '没有启用的候选产品；不要自动改走虚构路线')
    _, _, product, matches = min(ranked)
    return {'product_id': product, 'basis': 'topic-match' if matches else 'rotation',
            'matched_tags': matches, 'scope': 'suggestion-only'}


def calendar(event):
    if event is None:
        return [], False
    obj(event, 'event', 'name date major campaign long_holiday extra_days')
    text(event.get('name'), 'event.name')
    day = iso(event.get('date'), 'event.date')
    for flag in ('major', 'campaign', 'long_holiday'):
        require(type(event.get(flag, False)) is bool, f'event.{flag}: 应为布尔值')
    require('major' in event, 'event.major: 需要明确是否为大节点')
    extra = event.get('extra_days', 0)
    require(type(extra) is int and 0 <= extra <= 365, 'event.extra_days: 需要 0–365 的整数')
    require(not event.get('long_holiday') or extra > 0, 'event.extra_days: 长假请明确提前天数')
    schedule = []
    require(day.toordinal() > 32 + extra, 'event.date: 不足以进行节点倒排')
    for days, action in MILESTONES:
        due = day - timedelta(days=days + extra)
        if days == 30 and not (event['major'] or event.get('campaign')):
            action = '确定产品和故事范围'
        remind = due - timedelta(days=max(due.weekday() - 4, 0))
        schedule.append({'milestone': f'T-{days}', 'due': due.isoformat(),
                         'remind_on': remind.isoformat(), 'action': action})
    return schedule, event['major'] or event.get('campaign', False)


def validate_brief(b):
    obj(b, 'brief', 'schema run_id revision source event route reference_id product visual_id '
                    'watermark_id logo_id logo_required model_id quantities channels clearances video_targets '
                    'brand_revision visual_notes')
    require(b.get('schema') == SCHEMA, f'schema: 需要 {SCHEMA}')
    for name in ('run_id', 'revision'):
        key(b.get(name), name)
    source = b.get('source')
    require(source in tuple(SCENES), 'source: fictional / custom / unconfirmed')
    require(source != 'fictional' or b.get('event') is not None, 'fictional: 必须有明确节点；无图不等于虚构设计')
    require(b.get('route') in ROUTES, 'route: reference-led / concept-led')
    require(type(b.get('logo_required', False)) is bool, 'logo_required: 应为布尔值')
    items(b.get('visual_notes', []), 'visual_notes')
    for name in ('reference_id', 'visual_id', 'watermark_id', 'logo_id', 'model_id', 'brand_revision'):
        if b.get(name) is not None:
            key(b[name], name)
    product = obj(b.get('product'), 'product', 'id label white_id view_ids locks scale_ref series emotion story_core')
    key(product.get('id'), 'product.id')
    text(product.get('label'), 'product.label')
    for name in ('white_id', 'scale_ref'):
        if product.get(name) is not None:
            key(product[name], 'product.' + name)
    views = items(product.get('view_ids', []), 'view_ids', key)
    asset_ids = views + [v for v in (product.get('white_id'), b.get('reference_id'), b.get('logo_id')) if v]
    require(len(asset_ids) == len(set(asset_ids)), '素材 ID 冲突：主白底图、辅图、参考、标识须分开')
    items(product.get('locks', []), 'product.locks')
    for name in ('series', 'emotion', 'story_core'):
        if product.get(name) is not None:
            text(product[name], 'product.' + name)
    require(source == 'fictional' or not product.get('story_core'), 'story_core: 仅虚构设计可填；客订只传获准故事编号')
    channels = items(b.get('channels', list(CHANNELS[:-1])), 'channels')
    require(all(c in CHANNELS[:-1] for c in channels), 'channels: 未识别渠道；活动由节点单独决定')
    quantities = obj(b.get('quantities', {}), 'quantities', ' '.join(DEFAULTS))
    for name, n in quantities.items():
        require(type(n) is int and (2 if name == 'model' else 1) <= n <= 100,
                f'quantities.{name}: 数量不合法（模特至少两张，其余至少一份；单批上限 100）')
    targets = b.get('video_targets', [])
    items(targets, 'video_targets', key)
    if targets:
        require('video' in channels and len(targets) == quantities.get('video', 1),
                'video_targets: 每条视频必须对应一个唯一的渠道版本 ID')
    return product, channels, {**DEFAULTS, **quantities}


def decisions(b, p):
    """Read a scoped decision, not a truthy flag. Never distribute evidence or client text."""
    extra = {'white': 'white_id', 'images': 'asset_ids', 'story': 'channels emotion story_id',
             'visual': 'visual_id white_id route', 'model': 'model_id', 'mechanism': 'event_date event_name',
             'external_ai': 'provider asset_ids'}
    permissions = obj(b.get('clearances', {}), 'clearances', ' '.join(extra))
    granted = {}
    for name, info in permissions.items():
        if info is None:
            continue
        obj(info, name, 'status ref product_id ' + extra[name])
        require(info.get('status') in ('approved', 'pending', 'denied', 'revoked'), f'{name}.status: 无效')
        if info['status'] != 'approved':
            continue
        key(info.get('ref'), name + '.ref')
        require(info.get('product_id') == p['id'], f'{name}.product_id: 授权与产品不符')
        if name in ('white', 'model', 'visual'):
            field = name + '_id'
            expected = p.get(field) if name == 'white' else b.get(field)
            require(expected and info.get(field) == expected, f'{name}: 授权与当前版本不符')
        if name in ('images', 'external_ai'):
            ids = items(info.get('asset_ids'), name + '.asset_ids', key)
            product_ids = {p.get('white_id'), *p.get('view_ids', [])}
            require(ids and set(ids) == product_ids, f'{name}: 必须与本次使用的白底图及辅图逐项相符')
        if name == 'visual':
            require(info.get('white_id') and info['white_id'] == p.get('white_id') and info.get('route') == b['route'],
                    'visual: 白底图或创作路线变更，重新确认视觉样板')
        if name == 'story':
            require(b['source'] == 'custom', 'story: 仅真实客订可使用客户故事')
            key(info.get('story_id'), 'story.story_id')
            require(info.get('emotion') and info['emotion'] == p.get('emotion'), 'story.emotion: 不得改写真实情感线')
            allowed = items(info.get('channels'), 'story.channels')
            require(allowed and all(c in CHANNELS for c in allowed), 'story.channels: 逐渠道列明故事授权范围')
        if name == 'mechanism':
            require(b.get('event') and b['event']['date'] == info.get('event_date')
                    and b['event']['name'] == info.get('event_name'), 'mechanism: 需要本节点负责人的规则确认')
        if name == 'external_ai':
            key(info.get('provider'), 'external_ai.provider')
        granted[name] = info
    return granted


def build(raw):
    """Derive a private, non-executing pack and least-data task cards from the original bytes."""
    b = parse_json(raw.decode('utf-8'))
    p, channels, count = validate_brief(b)
    schedule, campaign = calendar(b.get('event'))
    rights = decisions(b, p)
    fictional = b['source'] == 'fictional'
    story = rights.get('story', {})
    white = p.get('white_id')
    ctx = {'schema': SCHEMA, 'run_id': b['run_id'], 'revision': b['revision'],
           'brief_sha256': sha256(raw).hexdigest(), 'source': b['source'], 'product_id': p['id'],
           'white_id': white, 'visual_id': b.get('visual_id'), 'route': b['route'],
           'brand_revision': b.get('brand_revision')}
    blockers = []
    if b['source'] == 'unconfirmed':
        blockers.append('确认产品来源，不得冒充客订或虚构故事')
    if fictional:
        for k, title in [('series', '系列名'), ('emotion', '情感线'), ('story_core', '一句话故事核')]:
            if not p.get(k):
                blockers.append('补齐' + title)
    if not white or 'white' not in rights:
        blockers.append('确认唯一白底基准图')
    if not p.get('locks'):
        blockers.append('记录不可改变的外观点')
    if 'images' not in rights:
        blockers.append('确认本次产品图使用范围')
    if b['route'] == 'reference-led' and not b.get('reference_id'):
        blockers.append('A 路线需要单独的参考素材')
    if b.get('logo_required') and not b.get('logo_id'):
        blockers.append('补原版 Logo；禁止重绘')
    if 'visual' not in rights:
        blockers.append('人工选定本次视觉样板')
    tasks = []
    exclusions = []
    if set(channels) != set(CHANNELS[:-1]):
        exclusions.append('本次仅排选定范围，不将部分交付称为全渠道内容包')
    if not campaign:
        exclusions.append('本次不含营销活动')
    content = {'label': p['label'], 'locks': p.get('locks', []), 'view_ids': p.get('view_ids', []),
               'logo_id': b.get('logo_id'), 'logo_required': b.get('logo_required', False),
               'reference_only': b.get('reference_id'),
               'visual_notes': b.get('visual_notes', [])}
    if fictional:
        content.update(series=p.get('series'), emotion=p.get('emotion'), story_core=p.get('story_core'))
    if b.get('event'):
        content['event'] = {n: b['event'][n] for n in ('name', 'date', 'major')}

    def task(name, title, guide, outputs, *, missing=(), inputs=None):
        mode = 'fictional' if fictional else 'product-only'
        facts = dict(content, **(inputs or {}))
        if name in ('model', 'model-marked') and not fictional:
            mode = 'model-only'
        if name in story.get('channels', []):
            mode = 'verified-story'
            facts.update(emotion=p['emotion'], story_id=story['story_id'])
        tasks.append({'id': name, 'title': title, 'guide': guide, 'mode': mode, 'facts': facts,
                      'outputs': outputs, 'blockers': list(blockers) + list(missing)})

    def units(name):
        return [f'{name}-{i:02d}' for i in range(1, count[name]+1)]

    def photos(name, title, ids, missing=(), inputs=None):
        task(name, title + ' · 无水印', 'studio.md', [s+'.clean' for s in ids], missing=missing, inputs=inputs)
        mark = b.get('watermark_id')
        task(name+'-marked', title + ' · 同版水印', 'studio.md', [s+'.marked' for s in ids],
             missing=list(missing) + ([] if mark else ['补水印原件或已确认的水印模板']),
             inputs=dict(inputs or {}, watermark_id=mark))

    photos('studio', '产品静物、微距、特写', units('still') + units('macro') + units('detail'))
    model_channels = [c for c in channels + (['campaign'] if campaign else [])
                      if fictional or c in story.get('channels', [])]
    if fictional or model_channels:
        missing = []
        if 'model' not in rights:
            missing.append('确认同一模特基准及使用许可')
        if not p.get('scale_ref'):
            missing.append('补尺寸或真实佩戴比例依据')
        photos('model', '上身局部及同模特多状态', units('wear') + units('model'), missing,
               {'scale_ref': p.get('scale_ref'), 'model_id': b.get('model_id'), 'only_for': model_channels})
    else:
        exclusions.append('本次渠道无故事授权：只用产品图，不安排上身、模特或客户情境')
    modules = {
        'video': ('渠道视频及分镜', 'video-workflow.md', b.get('video_targets') or units('video')),
        'xiaohongshu': ('小红书图文', 'editorial-workflow.md', ['cover', *units('inner'), 'title', 'body', 'tags']),
        'wechat': ('公众号长图文', 'editorial-workflow.md', ['article']),
        'moments': ('朋友圈转发图', 'editorial-workflow.md', ['share-card']),
        'douyin': ('抖音标题及封面', 'editorial-workflow.md', ['title', 'cover']),
        'channels': ('视频号标题及封面', 'editorial-workflow.md', ['title', 'cover']),
    }
    for name in channels:
        missing = ['确认渠道、画幅和导出规格，登记视频版本 ID'] if name == 'video' and not b.get('video_targets') else []
        task(name, *modules[name], missing=missing)
    if campaign:
        task('campaign', '节点营销活动', 'campaign.md', ['rules', 'stages', 'materials', 'wecom', 'review-plan'],
             missing=[] if 'mechanism' in rights else ['等待活动负责人确认机制，不代拟已定规则'],
             inputs={'mechanism_ref': rights.get('mechanism', {}).get('ref')})
    return {'context': ctx, 'scope': 'plan-only', 'source_step': 'design' if fictional else 'intake',
            'product': content, 'schedule': schedule, 'campaign': campaign, 'tasks': tasks, 'excluded': exclusions,
            'story_channels': [name for name in story.get('channels', []) if name in {t['id'] for t in tasks}],
            'common_blockers': blockers, 'external_ai_provider': rights.get('external_ai', {}).get('provider'),
            'publication': 'not-authorized'}
