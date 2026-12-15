# Optional structured planning handoff

Use this JSON contract when a run needs a machine-checkable handoff. The Agent still interprets intent, examines the assets, proposes or adapts ideas, and verifies feasibility and real authorization. The checker does not read the media, infer intent from keywords, judge ideas, grant permission, call tools, or render. The Markdown workflow works without Python.

## Stages

```sh
python3 scripts/validate_plan.py plan.json --stage proposal
python3 scripts/validate_plan.py plan.json --stage storyboard
python3 scripts/validate_plan.py plan.json --stage production
```

- `proposal` (default): inventory, options and recommendation. May be reference-only, missing product assets, or include an exploratory storyboard for the current revision. A recommendation does not fill `selection`.
- `storyboard`: direction chosen or explicitly delegated, with a timed board pinned to the current proposal revision and option. May contain labeled placeholders or unresolved shot blockers; passing this stage does not make the storyboard ready to render.
- `production`: the above, plus at least one product shot and cleared product sources wherever the product is shown, no shot blockers, and recorded authorization for the exact storyboard revision. Route A needs at least one compatible trait: `supported`, or `requires-generation` in a generation/hybrid run. Check real tools, specs, rights, budget and current user scope separately before executing.

Exit `0` means the declared package passes the requested check; exit `1` lists validation or file errors. Review the generated media separately. Record approval only when it exists, never merely to make validation pass.

## Fields

| Field | Contract |
| --- | --- |
| `run_id`, `proposal_revision`, `route`, `route_reason`, `duration_seconds` | Text IDs/reason and `reference-led` or `concept-led`; positive numeric duration in seconds, e.g. `15`. Increment proposal revision for changes to the direction or combined options. |
| `assets` | Array (may be empty). Each: `id`, `role` (`product`, `reference`, `brand`, `unknown`), `use` (`analysis-only`, `cleared-for-run`, `pending`), and `note` (specific content/region and limitations). Reference and unknown assets cannot be render inputs. Inventory a licensed design or graphic for actual use separately; a sketch does not prove the real product's geometry. |
| `options` | Nonempty array. Each: unique `id`, `title`, `mechanism`, `premise`, `hook`, `story`, `zoom`, `feasibility`, and `brand_fit`. Put missing assets, method and risk into `feasibility`. Three genuinely different B options are the default, not a fixed schema count. Renaming an otherwise identical hook/story/zoom triple fails; semantic originality still needs a reviewer. |
| `recommendation` | `option_id`, `reason`. No approval is implied. |
| `reference_transfers` | Optional observations for an intended technique. Each: `reference_id` (must be a reference asset), `evidence`, `adaptation`, `status` (`supported`, `needs-capture`, `requires-generation`, `not-transferable`). Use a draft blocker if a chosen shot depends on an unresolved transfer; discarded options need not be resolved. |
| `selection` | Omit/null for pending or supply `run_id`, `option_id`, `proposal_revision`, `basis` (`user-selected`, `user-delegated`), and `decision` (the real decision and rationale/source). |
| `storyboard` | Omit/null or supply `run_id`, `option_id`, `proposal_revision`, `revision`, and ordered `shots`. Before production set `production_mode` to `local-edit`, `generation`, or `hybrid` (production method, not creative route). Each shot: `id`, numeric `start` and `end` in seconds, `purpose`, `instruction`, `shows_product` (boolean), `source_ids` (unique within a shot, render inputs only), and optional `blocker` (text explaining a missing item). Time spans must cover `[0, duration_seconds]` without gaps/overlaps; transitions are accounted for **inside** these spans. An intentionally source-free text/background shot can use `[]`. A placeholder product shot requires a `blocker` until it has a cleared product source. Change storyboard revision after meaningful timing, scope, or shot changes. |
| `production_approval` | Only after confirmation: match `run_id`, `option_id`, `proposal_revision`, `storyboard_revision`, and `production_mode`. Use the exact `scope` value `produce` and separate `evidence` describing the actual user authorization and limits. Review, recommendation and selection do not count. An old task or revision’s approval cannot be reused. No implied publishing, public repository upload, or external generation. |

See the [per-video brief](video-brief.md) for full project specs and [workflow](video-workflow.md) for handoff and review. The repository's `examples/` contains synthetic planning examples; private material and decisions stay in a private workspace.

## Migrating early v0.2 drafts

An old *unselected* exploratory board without a run ID remains readable at `proposal` only. Check the original task before copying its `run_id` onto a selection, board or approval. Never infer `produce` from a free-text note. If the evidence does not cover the current task, option, revision and method, keep it as a draft and request confirmation before any production step. The checker cannot verify real consent or detect a misleading evidence description. Do not transfer a production approval into a [read-only review](review-handoff.md).
