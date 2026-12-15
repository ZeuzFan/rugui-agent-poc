#!/usr/bin/env python3
"""Check the first video stream of a local constant-frame-rate product clip."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys


def inspect_frames(report, fps, seconds, size):
    """Compare decoded presentation times with the brief, without resampling."""
    timebase = None
    dimensions = None
    count = 0
    start = None
    last = None
    problems = []
    for line in report.splitlines():
        if line.startswith('#tb 0:'):
            timebase = Fraction(line.partition(':')[2].strip())
        elif line.startswith('#dimensions 0:'):
            dimensions = line.partition(':')[2].strip()
        elif line and not line.startswith('#'):
            if not timebase or timebase <= 0 or timebase > 1 / fps:
                raise ValueError('missing or insufficient timestamp precision')
            _, _, pts, duration, *_ = line.split(',')
            pts, duration = int(pts), int(duration)
            if start is None:
                start = pts
            # Permit rounding to the input timebase, not a missing or repeated frame.
            offset = (pts - start) * timebase
            if last is not None and pts <= last:
                raise ValueError(f'non-increasing timestamp at frame {count}')
            if abs(offset - count / fps) > timebase / 2:
                raise ValueError(f'timestamp off the requested CFR grid at frame {count}')
            if duration <= 0 or abs(duration * timebase - 1 / fps) >= timebase:
                raise ValueError(f'unexpected frame duration at frame {count}')
            last = pts
            count += 1
    if not count or not dimensions:
        raise ValueError('no decoded frames or dimensions')
    expected = round(fps * seconds)
    if count != expected:
        problems.append(f'expected {expected} frames, decoded {count}')
    if size and dimensions != size:
        problems.append(f'expected {size}, decoded {dimensions}')
    return {'video_check': 'fail' if problems else 'pass', 'frames': count,
            'size': dimensions, 'fps': str(fps), 'seconds': float(count / fps), 'issues': problems}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--seconds', type=Fraction, required=True)
    parser.add_argument('--fps', type=Fraction, required=True, help='e.g. 24 or 30000/1001')
    parser.add_argument('--size', help='expected pixel dimensions, e.g. 720x960')
    parser.add_argument('--ffmpeg', default='ffmpeg', help='FFmpeg executable; tested with 7.1')
    args = parser.parse_args(argv)
    if args.fps <= 0 or args.seconds <= 0 or round(args.seconds * args.fps) < 1:
        parser.error('positive frame rate and a duration of at least one frame required')
    try:
        if not args.file.is_file():
            raise ValueError('a local video file is required')
        cmd = [args.ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file',
               '-i', str(args.file.resolve()), '-map', '0:v:0', '-fps_mode', 'passthrough',
               '-enc_time_base', 'demux', '-f', 'framecrc', '-']
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode:
            raise ValueError(proc.stderr.strip()[-500:] or 'FFmpeg could not decode the video')
        result = inspect_frames(proc.stdout, args.fps, args.seconds, args.size)
    except (OSError, ValueError, ZeroDivisionError, subprocess.TimeoutExpired) as exc:
        result = {'video_check': 'not verified', 'issues': [str(exc)]}
    result['file'] = args.file.name
    result['scope'] = 'Decoded video only. Audio, visual quality, approvals and player UI require separate checks.'
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['video_check'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
