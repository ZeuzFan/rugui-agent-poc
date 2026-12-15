# Video acceptance review

Record pass, fail, or not checked with evidence and a repair action for each applicable item. A storyboard-only delivery cannot pass video checks.

- Product fidelity: shape, proportions, color, material, stones/components, logos and markings match the supplied references; no invented details or geometry drift during motion.
- Zoom-in quality: the chosen detail remains recognizable and sufficiently sharp; no unsupported micro-detail, texture crawling, abrupt crop, or clipping.
- Brand consistency: lighting, palette, composition, motion, and text match the identified approved profile; unknown rules are clearly noted.
- Creative intent: for A, did the intended transferable trait survive without passing the reference off as the product? For B, is the selected hook legible and does its close-up deliver the intended answer or emotion? Compare against the actual approved direction and storyboard revision.
- Temporal quality: check playback for flicker, morphing, jumps, unintended motion and transition artifacts. Sample the start, midpoint and end of dissolves: two offset crops of the same product can produce a false double image. Prefer a continuous move on a single source or a clean cut when outlines do not align. A still-frame check is not full playback.
- Brief compliance: message, required shots/details, exact duration or agreed tolerance, aspect ratio, resolution and format match the run brief.
- Audio/text if requested: readability, spelling, logo placement, synchronization, audio levels, ending and supplied usage constraints. Open the actual delivery player and pause on the final frame with controls visible. Move captions above any player overlay and repeat the check on the re-export.
- Delivery: export opens and plays; source mapping, settings and unresolved issues accompany it. Mark checks unavailable in the host as not checked.

Passing technical review does not imply user approval or permission to publish.

## Optional local export check

For a short, constant-frame-rate file, use the actual brief values (these are examples):

```sh
python3 scripts/check_export.py clip.mp4 --seconds 15 --fps 24 --size 720x960
```

Requires a local FFmpeg with `-enc_time_base demux` and `-fps_mode passthrough` (tested on 7.1); pass `--ffmpeg /path/to/ffmpeg` if not on PATH. It decodes the first video stream and compares frame count (nearest frame), dimensions and presentation times to the requested cadence. Nonzero exit means the export did not pass or could not be verified. Do not use this check to certify variable-rate media, audio, brand fidelity, application previews, or permission to publish.

Record the file/revision, expected vs. observed specs, sampled timestamps, actual playback platform, unresolved issues and the reviewer’s disposition. Flag a prototype separately from a selected, authorized production. Never fill in user approval on the reviewer’s behalf.
