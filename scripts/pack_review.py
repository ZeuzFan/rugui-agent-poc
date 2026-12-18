"""Check evidence against a freshly computed pack. No uploads, approvals or publication."""
from decimal import InvalidOperation
from hashlib import sha256
from pathlib import Path

if __package__:
    from .pack_rules import obj, parse_json, require, text
    from .validate_plan import validate
else:
    from pack_rules import obj, parse_json, require, text
    from validate_plan import validate


CHECKS = ('appearance', 'rights_and_facts', 'brand', 'channel_fit', 'human')


def template(plan):
    entries = {}
    for task in plan['tasks']:
        checks = list(CHECKS)
        name = task['id']
        if name == 'video':
            checks += ['playback', 'export_specs', 'logo_and_subtitles']
        if name.startswith('model'):
            checks += ['same_model', 'true_scale']
        if name.endswith('-marked'):
            checks.append('matches_clean')
        if name == 'campaign':
            checks.append('mechanism_and_wecom')
        files = {}
        for unit in task['outputs']:
            files[unit] = {'path': '', 'sha256': ''}
            if name == 'video':
                files[unit]['plan'] = {'path': '', 'sha256': ''}
        entries[name] = {'mode': task['mode'], 'emotion': task['facts'].get('emotion'),
                         'checks': dict.fromkeys(checks, 'not-checked'), 'reviewer': '',
                         'evidence': '', 'files': files}
    return {'context': plan['context'].copy(), 'reviews': entries}


def verify_file(root, record, label):
    location = Path(text(record.get('path'), label + '.path'))
    require(not location.is_absolute() and '..' not in location.parts, label + ': 请用交付目录内相对路径')
    file = (root / location).resolve(strict=True)
    require(root in file.parents and file.is_file() and file.stat().st_size > 0,
            label + ': 文件不在交付目录或为空')
    digest = sha256()
    with file.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    require(record.get('sha256') == digest.hexdigest(), label + ': SHA-256 不匹配，需重新验收')
    return file


def check_video(plan, file, target):
    video = parse_json(file.read_text(encoding='utf-8'))
    issues = validate(video, 'production')
    require(not issues, 'video: ' + '; '.join(issues))
    ctx = plan['context']
    for field in ('run_id', 'route'):
        require(video[field] == ctx[field], 'video.' + field + ': 与内容包不一致')
    expected = {'brief_sha256': ctx['brief_sha256'], 'target': target, 'product_id': ctx['product_id']}
    require(video.get('pack_context') == expected, 'video.pack_context: 交付版本、渠道或产品不匹配')
    allowed = {ctx['white_id'], *plan['product']['view_ids']}
    for asset in video['assets']:
        if asset['role'] == 'product':
            require(asset['id'] in allowed, 'video: 不能混入其他产品素材')
        if asset['role'] == 'reference':
            require(asset['id'] == plan['product']['reference_only'], 'video: A 路线参考 ID 不符')
    if video['storyboard']['production_mode'] in ('generation', 'hybrid'):
        require(plan['external_ai_provider'], 'video: 本版本按外部生成核验，缺服务使用许可')


def verify(plan, report, root):
    """Validate declared checks and file identity. Actual pixels and human consent are not inferred."""
    root = root.resolve(strict=True)
    obj(report, 'review', 'context reviews')
    expected = template(plan)
    require(report.get('context') == expected['context'], 'context: 输入已变或跨版本，重新生成任务与验收单')
    actual = report.get('reviews')
    require(isinstance(actual, dict) and set(actual) == set(expected['reviews']), 'reviews: 不得少交、增交或更换模块')
    problems, manifest = {}, {}
    for task in plan['tasks']:
        name = task['id']
        issues = list(task['blockers'])
        sample = expected['reviews'][name]
        try:
            record = obj(actual[name], name, 'mode emotion reviewer evidence checks files')
            require(set(record) == set(sample), '验收字段不完整')
            for field in ('mode', 'emotion'):
                require(record[field] == sample[field], field + ': 故事授权或情感线不符')
            checks = record['checks']
            require(isinstance(checks, dict) and set(checks) == set(sample['checks']), '验收项目不完整')
            outstanding = [k for k, value in checks.items() if value != 'pass']
            if outstanding:
                issues.append('未通过或未检查：' + '、'.join(outstanding))
            files = record['files']
            require(isinstance(files, dict) and set(files) == set(sample['files']), '交付数量或类别不符')
            if not issues:
                text(record['reviewer'], 'reviewer')
                text(record['evidence'], 'evidence')
                seen = set()
                for unit, file in files.items():
                    obj(file, unit, 'path sha256 plan' if name == 'video' else 'path sha256')
                    verify_file(root, file, unit)
                    if unit.endswith(('.clean', '.marked')) or name == 'video' or unit.startswith('inner-'):
                        require(file['sha256'] not in seen, unit + ': 不得用完全相同的文件凑数')
                        seen.add(file['sha256'])
                    if unit.endswith('.marked'):
                        clean = name[:-len('-marked')]
                        require(clean in manifest, '先通过对应的无水印组')
                        require(file['sha256'] not in manifest[clean].values(), unit + ': 与无水印文件相同')
                    if name == 'video':
                        board = obj(file.get('plan'), 'video.plan', 'path sha256')
                        board_path = verify_file(root, board, 'video.plan')
                        require(board['sha256'] != file['sha256'], '视频和分镜不可为同一文件')
                        check_video(plan, board_path, unit)
                manifest[name] = {k: v['sha256'] for k, v in files.items()}
        except (ValueError, OSError, RuntimeError, InvalidOperation) as exc:
            issues.append(str(exc))
        if issues:
            problems[name] = issues
    return {'context': plan['context'], 'result': 'needs-review' if problems else 'records-complete',
            'blockers': problems, 'verified_files': manifest, 'publication': 'not-authorized'}
