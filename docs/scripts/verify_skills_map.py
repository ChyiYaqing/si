#!/usr/bin/env python3
"""Verify a pstack skills map (.drawio or baseline JSON) against the repo's skills."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_SKILLS_DIR = REPO_ROOT / "plugins" / "pstack" / "skills"
PORT_SKILLS_DIRS = {
    "pstack-claude": REPO_ROOT / "plugins" / "pstack-claude" / "skills",
    "pstack-codex": REPO_ROOT / "plugins" / "pstack-codex" / "skills",
    "pstack-gemini": REPO_ROOT / "plugins" / "pstack-gemini" / "skills",
}

PHANTOM_SKILLS = {
    "thermo-nuclear-code-quality-review",
    "make-pr-easy-to-review",
    "fix-merge-conflicts",
    "get-pr-comments",
    "fix-ci",
    "what-did-i-get-done",
}

BASELINE_SCREENSHOT_SKILLS = {
    "how", "why", "teach", "figure-it-out", "show-me-your-work",
    "architect", "arena", "interrogate",
    "tdd", "typescript-best-practices", "deslop", "no-comments",
    "create-verification-skill", "swarm", "blast-radius", "benchmark-checklist",
    "thermo-nuclear-code-quality-review",
    "make-pr-easy-to-review", "babysit", "fix-merge-conflicts", "get-pr-comments", "fix-ci",
    "poteto-mode", "setup-pstack", "poteto-help",
    "recall", "ketchup", "bro", "what-did-i-get-done",
    "technical-writing", "unslop",
    "reflect", "correct", "automate-me", "maintain-verification-skill",
    "make-bot-ui",
    "principle-laziness-protocol", "principle-subtract-before-you-add",
    "principle-minimize-reader-load", "principle-outcome-oriented-execution",
    "principle-migrate-callers-then-delete-legacy-apis",
    "principle-foundational-thinking", "principle-redesign-from-first-principles",
    "principle-attack-the-premise", "principle-experience-first",
    "principle-exhaust-the-design-space",
    "principle-model-the-domain", "principle-boundary-discipline",
    "principle-type-system-discipline", "principle-make-operations-idempotent",
    "principle-separate-before-serializing-shared-state",
    "principle-prove-it-works", "principle-fix-root-causes",
    "principle-sequence-verifiable-units", "principle-test-behavior-not-implementation",
    "principle-explain-the-number",
    "principle-build-the-lever", "principle-guard-the-context-window",
    "principle-never-block-on-the-human", "principle-encode-lessons-in-structure",
}


def load_repo_skills() -> tuple[set[str], set[str]]:
    upstream = {
        p.name for p in UPSTREAM_SKILLS_DIR.iterdir()
        if p.is_dir() and (p / "SKILL.md").exists()
    }
    port_only: set[str] = set()
    for d in PORT_SKILLS_DIRS.values():
        if d.exists():
            s = {p.name for p in d.iterdir() if p.is_dir() and (p / "SKILL.md").exists()}
            port_only |= (s - upstream)
    return upstream, port_only


def strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    return re.sub(r"\s+", " ", text).strip()


def verify_drawio(path: Path) -> tuple[bool, dict]:
    upstream, port_only = load_repo_skills()
    tree = ET.parse(path)
    root = tree.getroot()

    found_skills: set[str] = set()
    found_port_skills: set[str] = set()
    found_phantoms: set[str] = set()
    found_playbooks: set[str] = set()

    # Track card boxes, badges, legend items, notes, and headers to detect overlaps & bounds
    card_boxes: list[tuple[str, float, float, float, float]] = []
    badge_boxes: list[tuple[str, float, float, float, float]] = []
    text_boxes: list[tuple[str, float, float, float, float]] = []
    leg_badges: list[tuple[str, float, float, float, float]] = []
    leg_texts: list[tuple[str, float, float, float, float]] = []
    note_boxes: list[tuple[str, float, float, float, float]] = []
    text_warnings: list[str] = []

    model_el = root.find(".//mxGraphModel")
    page_w = float(model_el.attrib.get("pageWidth", 0)) if model_el is not None else 0
    page_h = float(model_el.attrib.get("pageHeight", 0)) if model_el is not None else 0

    for cell in root.iter("mxCell"):
        cid = cell.attrib.get("id", "")
        val = cell.attrib.get("value", "")
        plain = strip_html(val)
        m_title = re.search(r"<span[^>]*>(.*?)</span>", val, re.S)
        visible_title = strip_html(m_title.group(1)) if m_title else plain

        # Check explicit skill ids AND verify visible title matches the exact skill name
        if cid.startswith("skill:"):
            name = cid.split(":", 1)[1].split("#", 1)[0]
            found_skills.add(name)
            if visible_title != name:
                text_warnings.append(f"Title mismatch on {cid}: visible '{visible_title}' != '{name}'")
            if name == "babysit":
                found_phantoms.add("babysit")
        elif cid.startswith("principle:"):
            name = cid.split(":", 1)[1].split("#", 1)[0]
            found_skills.add(f"principle-{name}")
            if visible_title != name:
                text_warnings.append(f"Title mismatch on {cid}: visible '{visible_title}' != '{name}'")
        elif cid.startswith("port-skill:"):
            name = cid.split(":", 1)[1].split("#", 1)[0]
            found_port_skills.add(name)
            if visible_title != name:
                text_warnings.append(f"Title mismatch on {cid}: visible '{visible_title}' != '{name}'")
            if name == "babysit":
                found_phantoms.add("babysit")
        elif cid.startswith("playbook:"):
            name = cid.split(":", 1)[1].split("#", 1)[0]
            found_playbooks.add(name)

        # Scan all visible text for phantom skills (case-insensitive)
        plain_low = plain.lower()
        for ph in PHANTOM_SKILLS:
            if ph in plain_low:
                found_phantoms.add(ph)

        # Check geometry for card nodes, badges, legend, notes, and group headers
        geom = cell.find("mxGeometry")
        if geom is not None and cell.attrib.get("vertex") == "1" and cid != "canvas-bg":
            x = float(geom.attrib.get("x", 0))
            y = float(geom.attrib.get("y", 0))
            w = float(geom.attrib.get("width", 0))
            h = float(geom.attrib.get("height", 0))
            if page_w > 0 and page_h > 0:
                if x < 0 or y < 0 or x + w > page_w + 0.5 or y + h > page_h + 0.5:
                    text_warnings.append(f"Out of canvas bounds: {cid} ({x},{y},{w},{h}) vs {page_w}x{page_h}")
            if cid.startswith(("skill:", "principle:", "port-skill:", "playbook:", "extra:", "ref:")):
                card_boxes.append((cid, x, y, x + w, y + h))
                if w <= 0 or h <= 0:
                    text_warnings.append(f"Invalid geometry on {cid}: {w}x{h}")
            elif cid.startswith("badge-"):
                badge_boxes.append((cid, x, y, x + w, y + h))
            elif cid.startswith("grp-"):
                text_boxes.append((cid, x, y, x + w, y + h))
            elif cid.startswith("leg-bdg-"):
                leg_badges.append((cid, x, y, x + w, y + h))
            elif cid.startswith("leg-txt-"):
                leg_texts.append((cid, x, y, x + w, y + h))
            elif cid.startswith("note-"):
                note_boxes.append((cid, x, y, x + w, y + h))

    def boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
        return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

    overlaps: list[str] = []
    for i in range(len(card_boxes)):
        id1, *b1 = card_boxes[i]
        for j in range(i + 1, len(card_boxes)):
            id2, *b2 = card_boxes[j]
            if boxes_overlap(tuple(b1), tuple(b2)):
                overlaps.append(f"{id1} overlaps {id2}")
    for bid, *bb in badge_boxes:
        for tid, *tb in text_boxes:
            if boxes_overlap(tuple(bb), tuple(tb)):
                overlaps.append(f"{bid} overlaps header {tid}")
    for i in range(len(badge_boxes)):
        id1, *b1 = badge_boxes[i]
        for j in range(i + 1, len(badge_boxes)):
            id2, *b2 = badge_boxes[j]
            if boxes_overlap(tuple(b1), tuple(b2)):
                overlaps.append(f"{id1} overlaps {id2}")
    for bid, *bb in leg_badges:
        for tid, *tb in leg_texts:
            if boxes_overlap(tuple(bb), tuple(tb)):
                overlaps.append(f"{bid} overlaps legend text {tid}")
    for nid, *nb in note_boxes:
        for cid2, *cb in card_boxes:
            if boxes_overlap(tuple(nb), tuple(cb)):
                overlaps.append(f"{nid} overlaps card {cid2}")

    missing_upstream = sorted(upstream - found_skills)
    extra_upstream = sorted(found_skills - upstream)
    missing_port = sorted(port_only - found_port_skills)
    extra_port = sorted(found_port_skills - port_only)
    ok = (
        not missing_upstream
        and not extra_upstream
        and not missing_port
        and not extra_port
        and not found_phantoms
        and not overlaps
        and not text_warnings
    )
    report = {
        "target": str(path),
        "upstream_expected": len(upstream),
        "upstream_found": len(found_skills & upstream),
        "port_expected": sorted(port_only),
        "port_found": sorted(found_port_skills),
        "playbooks_shown": sorted(found_playbooks),
        "missing_upstream": missing_upstream,
        "extra_upstream": extra_upstream,
        "missing_port": missing_port,
        "extra_port": extra_port,
        "phantom_skills": sorted(found_phantoms),
        "overlaps": overlaps,
        "warnings": text_warnings,
        "verdict": "VERIFIED" if ok else "NOT VERIFIED",
    }
    return ok, report


def verify_baseline() -> tuple[bool, dict]:
    upstream, port_only = load_repo_skills()
    missing_upstream = sorted(upstream - BASELINE_SCREENSHOT_SKILLS)
    extra_in_screenshot = sorted(BASELINE_SCREENSHOT_SKILLS - upstream)
    non_port_extras = sorted(item for item in extra_in_screenshot if item not in port_only)
    playbook_as_skill = [item for item in non_port_extras if item == "babysit"]
    external_or_nonexistent = [item for item in non_port_extras if item != "babysit"]
    port_untagged = sorted(set(extra_in_screenshot) & port_only)
    ok = not missing_upstream and not non_port_extras
    report = {
        "target": "baseline_screenshot_2026-12-21_15.08.43.png",
        "extraction_method": "manual_visual_transcription_not_ocr",
        "upstream_expected": len(upstream),
        "upstream_matched": len(upstream & BASELINE_SCREENSHOT_SKILLS),
        "missing_upstream": missing_upstream,
        "external_or_nonexistent_skills": external_or_nonexistent,
        "playbook_listed_as_skill": playbook_as_skill,
        "port_only_untagged": port_untagged,
        "additional_factual_errors": [
            "ketchup is grayed out as unavailable despite being an active cross-platform pstack skill",
            "babysit description claims 'watch PR until it merges', but Babysit playbook stops at merge-ready and never merges",
            "Stage 1 bottom note is visually truncated ('...and the Multi-phase') and omits in-your-own-words / reframe / sharpen",
            "Stage 5 is titled 'Deploy' with zero deploy skills and mentions 'Shipping' in its note without showing a Shipping node",
            "Stage 6 claims 'No skills for this stage in pstack map' despite maintain-verification-skill, maintain-formal-verification-skill, correct, no-prose, reflect",
        ],
        "verdict": "VERIFIED" if ok else "NOT VERIFIED",
    }
    return ok, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify pstack skills map accuracy.")
    parser.add_argument("--baseline", action="store_true", help="Check baseline screenshot inventory.")
    parser.add_argument("drawio", nargs="?", help="Path to .drawio XML file to verify.")
    args = parser.parse_args()

    if args.baseline:
        ok, report = verify_baseline()
    elif args.drawio:
        ok, report = verify_drawio(Path(args.drawio))
    else:
        parser.error("Provide --baseline or a .drawio path.")

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
