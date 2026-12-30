"""Orchestrator: brief in, full report out."""
from __future__ import annotations

import datetime

from .brief import parse_brief
from .compute import (budget_analysis, catering_costs, headcount, run_of_show,
                      seating_plan, timeline)
from .rules import build_findings
from .score import score_review


def review_brief(text, today=None, profile="general"):
    today = today or datetime.date.today()
    brief = parse_brief(text)
    hc = headcount(brief)
    catering = catering_costs(brief, hc)
    budget = budget_analysis(brief, hc, catering)
    tl = timeline(brief, today)
    ros = run_of_show(brief, today)
    seat = seating_plan(brief, hc)

    ctx = {
        "brief": brief,
        "headcount": hc,
        "catering": catering,
        "budget": budget,
        "timeline": tl,
        "run_of_show": ros,
        "seating": seat,
        "today": today,
    }
    findings = build_findings(ctx)
    score = score_review(ctx, findings, profile)

    return {
        "generated_at": datetime.datetime.now().replace(microsecond=0).isoformat(),
        "today": today.isoformat(),
        "profile": profile,
        "event": dict(brief.event),
        "headcount": hc,
        "catering": catering,
        "budget": budget,
        "timeline": tl,
        "run_of_show": ros,
        "seating": seat,
        "findings": findings,
        "score": score,
        "warnings": list(brief.warnings),
        "notes": brief.notes.strip(),
        "brief_text": brief.raw,
    }
