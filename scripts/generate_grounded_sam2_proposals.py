#!/usr/bin/env python3
"""Create draft GroundingDINO + SAM 2 proposal records.

This is a safe scaffold for the future text-guided proposal workflow. It does
not write COCO annotations. For now it supports a manually supplied grounding
box, then asks SAM 2 to create a mask draft from that box.

Example:
    python3 scripts/generate_grounded_sam2_proposals.py \
      --filename example.jpg \
      --prompt "disposable vape" \
      --box 120,80,220,170
"""

from __future__ import annotations

import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from backend.services.ai_proposal_service import create_sam2_box_draft, generate_text_proposals, proposal_config


def parse_box(raw: str) -> list[float]:
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("--box must be formatted as x1,y1,x2,y2")
    try:
        return [float(part) for part in parts]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("--box values must be numbers") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate draft GroundingDINO + SAM 2 proposals without touching COCO.")
    parser.add_argument("--filename", required=True, help="Curated image filename to process.")
    parser.add_argument("--prompt", default="disposable vape", help="Text prompt associated with this draft proposal.")
    parser.add_argument("--box", type=parse_box, help="Optional grounding box formatted as x1,y1,x2,y2. Required until GroundingDINO is configured.")
    parser.add_argument("--show-config", action="store_true", help="Print current proposal config/status before running.")
    args = parser.parse_args()

    if args.show_config:
        config = proposal_config()
        print("AI proposal config:")
        print(f"  log_path: {config['log_path']}")
        print(f"  grounding: {config['grounding']['message']}")
        print(f"  sam2: {config['sam2']['message']}")

    if args.box:
        result = create_sam2_box_draft(args.filename, args.box, args.prompt, "script_box")
    else:
        result = generate_text_proposals([args.filename], [args.prompt], 1)

    print(result.get("message") or result.get("error") or "Proposal command completed.")
    proposal = result.get("proposal")
    if proposal:
        print(f"proposal_id: {proposal.get('proposal_id')}")
        print(f"status: {proposal.get('status')}")
        print(f"filename: {proposal.get('filename')}")
        print(f"prompt: {proposal.get('prompt')}")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

