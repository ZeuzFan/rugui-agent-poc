#!/usr/bin/env python3
"""Validate a Rugui Agent POC planning handoff offline; never renders or authorizes a run."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys

STAGES = ("proposal", "storyboard", "production")
ROUTES = ("reference-led", "concept-led")
ROLES = ("product", "reference", "brand", "unknown")
USES = ("analysis-only", "cleared-for-run", "pending")
PRODUCTION_MODES = ("local-edit", "generation", "hybrid")


def validate(plan, stage):
    """Return path-specific errors for a parsed plan at the requested stage."""
    if stage not in STAGES:
        raise ValueError(f"unknown stage: {stage}")
    if not isinstance(plan, dict):
        return ["plan: expected an object"]
    errors = []

    def record(value, path):
        if isinstance(value, dict):
            return value
        errors.append(f"{path}: expected an object")
        return {}

    def array(value, path, *, nonempty=False):
        if not isinstance(value, list) or (nonempty and not value):
            errors.append(f"{path}: expected {'a non-empty' if nonempty else 'an'} array")
            return []
        return value

    def text(value, path):
        if isinstance(value, str) and value.strip() and value == value.strip():
            return value
        errors.append(f"{path}: expected non-empty text without outer whitespace")
        return None

    def fields(item, path, *names):
        for name in names:
            text(item.get(name), f"{path}.{name}")

    def choice(value, choices, path):
        if value not in choices:
            errors.append(f"{path}: expected one of {', '.join(choices)}")

    def seconds(value, path):
        if type(value) in (int, float, Decimal):
            number = Decimal(str(value))
            if number.is_finite() and number >= 0:
                return number
        errors.append(f"{path}: expected finite, non-negative seconds")
        return None

    def inventory(value, path, *, nonempty=False):
        indexed = {}
        for index, raw in enumerate(array(value, path, nonempty=nonempty)):
            item_path = f"{path}[{index}]"
            item = record(raw, item_path)
            key = text(item.get("id"), f"{item_path}.id")
            if key is None:
                continue
            if key in indexed:
                errors.append(f"{item_path}.id: duplicate ID {key!r}")
                continue
            indexed[key] = (item, item_path)
        return indexed

    def known_id(key, indexed, path):
        if not isinstance(key, str) or key not in indexed:
            errors.append(f"{path}: unknown ID {key!r}")
            return False
        return True

    def match(item, key, expected, path):
        actual = text(item.get(key), f"{path}.{key}")
        if actual is not None and actual != expected:
            errors.append(f"{path}.{key}: must match {expected!r} for the current handoff")

    run_id = text(plan.get("run_id"), "plan.run_id")
    revision = text(plan.get("proposal_revision"), "plan.proposal_revision")
    fields(plan, "plan", "route_reason")
    route = plan.get("route")
    choice(route, ROUTES, "route")
    duration = seconds(plan.get("duration_seconds"), "duration_seconds")
    if duration == 0:
        errors.append("duration_seconds: must be greater than zero")

    assets = inventory(plan.get("assets"), "assets")
    for item, path in assets.values():
        choice(item.get("role"), ROLES, f"{path}.role")
        choice(item.get("use"), USES, f"{path}.use")
        fields(item, path, "note")
        if item.get("role") in ("reference", "unknown") and item.get("use") == "cleared-for-run":
            errors.append(f"{path}.use: a reference or unknown asset is not a production source")

    options = inventory(plan.get("options"), "options", nonempty=True)
    story_signatures = {}
    for item, path in options.values():
        fields(item, path, "title", "mechanism", "premise", "hook", "story", "zoom", "feasibility", "brand_fit")
        # Catch a renamed copy, not semantic similarity or artistic quality.
        core = [item.get(k) for k in ("hook", "story", "zoom")]
        if route == "concept-led" and all(isinstance(v, str) for v in core):
            signature = tuple(" ".join(v.casefold().split()) for v in core)
            if signature in story_signatures:
                errors.append(f"{path}: same hook, story and zoom as {story_signatures[signature]}")
            else:
                story_signatures[signature] = path

    recommendation = record(plan.get("recommendation"), "recommendation")
    known_id(recommendation.get("option_id"), options, "recommendation.option_id")
    fields(recommendation, "recommendation", "reason")

    # Planning may proceed without either a target-product image or an accessible reference.
    # A reference-led production handoff needs an applicable observed transfer.
    transfers = plan.get("reference_transfers", [])
    needs_transfer = stage == "production" and route == "reference-led"
    transfer_statuses = []
    for i, raw in enumerate(array(transfers, "reference_transfers")):
        path = f"reference_transfers[{i}]"
        item = record(raw, path)
        ref_id = item.get("reference_id")
        if known_id(ref_id, assets, f"{path}.reference_id") and assets[ref_id][0].get("role") != "reference":
            errors.append(f"{path}.reference_id: expected a reference asset")
        fields(item, path, "evidence", "adaptation")
        transfer_status = item.get("status")
        choice(transfer_status, ("supported", "needs-capture", "requires-generation", "not-transferable"), f"{path}.status")
        transfer_statuses.append(transfer_status)

    selection = plan.get("selection")
    selected_id = None
    if selection is None:
        if stage != "proposal":
            errors.append("selection: record the user's choice or explicit delegation; recommendation is not selection")
    else:
        selection = record(selection, "selection")
        selected_id = selection.get("option_id")
        known_id(selected_id, options, "selection.option_id")
        match(selection, "run_id", run_id, "selection")
        match(selection, "proposal_revision", revision, "selection")
        choice(selection.get("basis"), ("user-selected", "user-delegated"), "selection.basis")
        fields(selection, "selection", "decision")

    board = plan.get("storyboard")
    if board is None:
        if stage != "proposal":
            errors.append("storyboard: record a timed storyboard for the selected direction")
        return errors
    board = record(board, "storyboard")
    board_id = board.get("option_id")
    board_revision = text(board.get("revision"), "storyboard.revision")
    known_id(board_id, options, "storyboard.option_id")
    # A legacy unselected sketch can still be read, never promoted or handed off
    # as a selected board without explicitly identifying its run.
    if stage != "proposal" or selection is not None or "run_id" in board:
        match(board, "run_id", run_id, "storyboard")
    match(board, "proposal_revision", revision, "storyboard")
    if selected_id is not None and board_id != selected_id:
        errors.append("storyboard.option_id: must match the selected option")

    prev_end = Decimal(0)
    has_product = False
    shots = inventory(board.get("shots"), "storyboard.shots", nonempty=True)
    for shot, path in shots.values():
        fields(shot, path, "purpose", "instruction")
        start = seconds(shot.get("start"), f"{path}.start")
        end = seconds(shot.get("end"), f"{path}.end")
        if start is not None and prev_end is not None and start != prev_end:
            errors.append(f"{path}.start: must equal previous end ({prev_end} s); no gaps or overlaps")
        if start is not None and end is not None and end <= start:
            errors.append(f"{path}.end: must be later than start")
        prev_end = end

        blocker = shot.get("blocker")
        if blocker is not None:
            text(blocker, f"{path}.blocker")
            if stage == "production":
                errors.append(f"{path}.blocker: resolve before production")
        shows_product = shot.get("shows_product")
        if type(shows_product) is not bool:
            errors.append(f"{path}.shows_product: expected true or false")
        has_product |= shows_product is True
        cleared_product = False
        seen_sources = set()
        for i, source_id in enumerate(array(shot.get("source_ids"), f"{path}.source_ids")):
            source_path = f"{path}.source_ids[{i}]"
            if not known_id(source_id, assets, source_path):
                continue
            if source_id in seen_sources:
                errors.append(f"{source_path}: repeated source ID {source_id!r} in this shot")
                continue
            seen_sources.add(source_id)
            asset = assets[source_id][0]
            if asset.get("role") not in ("product", "brand"):
                errors.append(f"{source_path}: reference or unknown is not a render input")
            if asset.get("use") != "cleared-for-run" and (stage == "production" or not blocker):
                errors.append(f"{source_path}: source not cleared; in a draft, name the blocker")
            cleared_product |= asset.get("role") == "product" and asset.get("use") == "cleared-for-run"
        if shows_product is True and not cleared_product:
            if stage == "production":
                errors.append(f"{path}.source_ids: add a cleared product source before production")
            elif not blocker:
                errors.append(f"{path}.source_ids: a product shot needs a cleared product source or a draft blocker")

    if shots and duration is not None and prev_end is not None and prev_end != duration:
        errors.append(f"storyboard.shots: last shot ends at {prev_end} s; expected {duration} s")
    if stage == "production":
        if not has_product:
            errors.append("storyboard.shots: production needs at least one real product shot")
        mode = board.get("production_mode")
        choice(mode, PRODUCTION_MODES, "storyboard.production_mode")
        if needs_transfer:
            compatible = ("supported", "requires-generation") if mode in ("generation", "hybrid") else ("supported",)
            if not any(status in compatible for status in transfer_statuses):
                errors.append("reference_transfers: record a transferable trait supported by the chosen production mode")
        approval = plan.get("production_approval")
        if isinstance(approval, dict):
            match(approval, "run_id", run_id, "production_approval")
            match(approval, "option_id", selected_id, "production_approval")
            match(approval, "proposal_revision", revision, "production_approval")
            match(approval, "storyboard_revision", board_revision, "production_approval")
            choice(approval.get("production_mode"), PRODUCTION_MODES, "production_approval.production_mode")
            if mode in PRODUCTION_MODES and approval.get("production_mode") != mode:
                errors.append("production_approval.production_mode: must match the storyboard's production mode")
            # Free text can describe denial or review-only consent. Do not use
            # text matching to infer authorization in any language.
            choice(approval.get("scope"), ("produce",), "production_approval.scope")
            fields(approval, "production_approval", "evidence")
        else:
            errors.append("production_approval: record authorization for the chosen storyboard revision")
    return errors


def reject_constant(value):
    raise ValueError(f"non-finite JSON number: {value}")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key!r}")
        result[key] = value
    return result


def parse_json(data):
    return json.loads(data, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_fields)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Planning JSON file")
    parser.add_argument("--stage", choices=STAGES, default="proposal")
    args = parser.parse_args(argv)
    try:
        plan = parse_json(args.plan.read_text(encoding="utf-8"))
    except (OSError, ValueError, InvalidOperation, RecursionError) as exc:
        print(f"Could not read plan: {exc}", file=sys.stderr)
        return 1
    errors = validate(plan, args.stage)
    if errors:
        print("\n".join(f"- {error}" for error in errors), file=sys.stderr)
        return 1
    print(f"{args.stage}: plan checks passed (declared data only; not render, clearance, or approval verification)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
