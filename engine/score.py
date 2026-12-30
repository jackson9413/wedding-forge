"""The scorecard: five axes, named structural caps, profiles and a fix plan."""
from __future__ import annotations

from .rules import AXES, AXIS_LABELS, SEVERITY_ORDER

PROFILES = {
    "general": {"budget": 25, "guests": 25, "timeline": 20, "vendors": 15, "day_of": 15},
    "budget_audit": {"budget": 40, "guests": 15, "timeline": 15, "vendors": 15, "day_of": 15},
    "guest_focused": {"budget": 20, "guests": 40, "timeline": 15, "vendors": 10, "day_of": 15},
    "timeline_sprint": {"budget": 15, "guests": 10, "timeline": 40, "vendors": 25, "day_of": 10},
    "vendor_review": {"budget": 20, "guests": 15, "timeline": 20, "vendors": 35, "day_of": 10},
    "day_of_ops": {"budget": 15, "guests": 15, "timeline": 15, "vendors": 15, "day_of": 40},
}

SEVERITY_PENALTY = {"critical": 25, "high": 14, "medium": 7, "low": 3, "note": 0}

GAIN_BASE = {"critical": 9.0, "high": 6.0, "medium": 3.5, "low": 1.5, "note": 0.0}

VERDICTS = [
    (90, "ready_to_plan", "Ready to plan"),
    (78, "nearly_ready", "Nearly ready"),
    (65, "needs_work", "Needs work"),
    (50, "needs_attention", "Needs attention"),
    (0, "at_risk", "At risk"),
]


def _clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))


def axis_scores(ctx, findings):
    budget = ctx["budget"]
    hc = ctx["headcount"]
    tl = ctx["timeline"]
    ros = ctx["run_of_show"]
    brief = ctx["brief"]

    scores = {a: 100.0 for a in AXES}
    for f in findings:
        scores[f["axis"]] -= SEVERITY_PENALTY.get(f["severity"], 0)

    if budget["over_budget"]:
        scores["budget"] -= 8
    if budget["catering_gap"] and budget["catering_gap"] > 0:
        scores["budget"] -= 6
    if not budget["has_total"]:
        scores["budget"] -= 10
    if hc["undecided"] and hc["invited_total"]:
        scores["guests"] -= min(10.0, hc["undecided"] / float(hc["invited_total"]) * 40)
    if ctx["seating"]["waste_pct"] > 15:
        scores["guests"] -= 3
    if tl["overdue"]:
        scores["timeline"] -= min(14.0, 3.5 * len(tl["overdue"]))
    if tl["days_to_wedding"] is not None and 0 < tl["days_to_wedding"] < 90:
        scores["timeline"] -= 6
    if not ros["has_times"]:
        scores["day_of"] -= 12
    inquiries = len([v for v in brief.vendors if v.status == "inquiry"])
    if inquiries:
        scores["vendors"] -= min(8.0, 2.0 * inquiries)

    return {a: round(_clamp(scores[a]), 1) for a in AXES}


def structural_caps(ctx, findings):
    budget = ctx["budget"]
    hc = ctx["headcount"]
    tl = ctx["timeline"]
    ros = ctx["run_of_show"]
    seat = ctx["seating"]
    ids = set(f["id"] for f in findings)
    caps = []

    def cap(cid, reason, axis=None, axis_cap=None, overall_cap=None):
        caps.append({
            "id": cid, "reason": reason, "axis": axis,
            "axis_cap": axis_cap, "overall_cap": overall_cap,
        })

    if not budget["has_total"]:
        cap("no-total-budget", "No total budget to measure against", "budget", 20, 50)
    elif budget["over_budget"]:
        if budget["over_by_pct"] > 15:
            cap("over-budget-15", "Over budget by more than 15 percent", "budget", 40, 58)
        else:
            cap("over-budget", "Over the stated total budget", "budget", 50, 70)
    if "budget-no-contingency" in ids:
        cap("no-contingency", "No contingency to absorb the overrun", "budget", 50, 78)
    if "guests-none" in ids:
        cap("no-guest-list", "No guest list to plan against", "guests", 20, 50)
    if seat["unplaced_count"]:
        cap("unseated-guests", "Guests with no seat at all", "guests", 40, 60)
    if any(c["type"] == "keep_apart" for c in seat["conflicts"]):
        cap("unresolved-seating-conflict", "A seating conflict could not be resolved", "guests", 45, 66)
    if any(c["type"] == "child_alone" for c in seat["conflicts"]):
        cap("children-without-adult", "Children seated with no adult", "guests", 62, 82)
    if "timeline-no-date" in ids:
        cap("no-date", "No wedding date, so nothing can be scheduled", "timeline", 15, 45)
    if "timeline-date-past" in ids:
        cap("date-in-past", "The wedding date is in the past", "timeline", 10, 40)
    if "timeline-short-fuse" in ids:
        cap("short-fuse", "Core vendors missing with under 90 days left", "timeline", 35, 55)
    if "timeline-missing-venue" in ids:
        cap("no-venue", "The venue is not booked", "timeline", 40, 58)
    if not ros["has_times"]:
        cap("no-day-of-times", "No ceremony or reception time", "day_of", 30, 68)
    criticals = len([f for f in findings if f["severity"] == "critical"])
    highs = len([f for f in findings if f["severity"] == "high"])
    if criticals >= 2:
        cap("two-criticals", "Two or more critical findings", None, None, 42)
    elif criticals == 1:
        cap("one-critical", "One critical finding", None, None, 55)
    if highs >= 4:
        cap("four-highs", "Four or more high findings", None, None, 62)
    return caps


def apply_caps(axes, caps):
    applied = []
    for c in caps:
        if c["axis"] and c["axis_cap"] is not None and axes[c["axis"]] > c["axis_cap"]:
            applied.append({
                "id": c["id"], "reason": c["reason"],
                "axis": c["axis"], "from": axes[c["axis"]], "to": c["axis_cap"],
            })
            axes[c["axis"]] = c["axis_cap"]
    return axes, applied


def verdict_for(score):
    for floor, key, label in VERDICTS:
        if score >= floor:
            return key, label
    return "at_risk", "At risk"


def build_fix_plan(ctx, findings, axes, weights, overall):
    blocked_by = {}
    ids = set(f["id"] for f in findings)
    if "budget-no-total" in ids:
        for f in findings:
            if f["axis"] == "budget" and f["id"] != "budget-no-total":
                blocked_by[f["id"]] = "budget-no-total"
    if "timeline-no-date" in ids:
        for f in findings:
            if f["axis"] == "timeline" and f["id"] != "timeline-no-date":
                blocked_by[f["id"]] = "timeline-no-date"
    if "guests-none" in ids:
        for f in findings:
            if f["axis"] == "guests" and f["id"] != "guests-none":
                blocked_by[f["id"]] = "guests-none"

    plan = []
    for f in findings:
        if f["severity"] == "note":
            continue
        weight = weights.get(f["axis"], 20) / 100.0
        gain = round(GAIN_BASE.get(f["severity"], 0) * weight, 1)
        plan.append({
            "id": f["id"],
            "title": f["title"],
            "axis": f["axis"],
            "axis_label": AXIS_LABELS[f["axis"]],
            "severity": f["severity"],
            "fix": f["fix"],
            "evidence": f["evidence"],
            "gain": gain,
            "blocked_by": blocked_by.get(f["id"]),
        })
    plan.sort(key=lambda p: (0 if not p["blocked_by"] else 1, -p["gain"],
                             SEVERITY_ORDER.get(p["severity"], 9)))
    projected = overall
    for step in plan:
        if step["blocked_by"]:
            step["projected"] = round(projected, 1)
            continue
        projected = min(100.0, projected + step["gain"])
        step["projected"] = round(projected, 1)
    return plan, round(projected, 1)


def score_review(ctx, findings, profile="general"):
    weights = PROFILES.get(profile, PROFILES["general"])
    axes = axis_scores(ctx, findings)
    caps = structural_caps(ctx, findings)
    axes, applied = apply_caps(axes, caps)
    overall = sum(axes[a] * weights[a] for a in AXES) / 100.0
    overall = round(_clamp(overall), 1)
    for c in caps:
        if c["overall_cap"] is not None and overall > c["overall_cap"]:
            overall = float(c["overall_cap"])
    key, label = verdict_for(overall)
    plan, projected = build_fix_plan(ctx, findings, axes, weights, overall)
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "note": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    return {
        "profile": profile,
        "overall": overall,
        "verdict": key,
        "verdict_label": label,
        "axes": {a: {"score": axes[a], "weight": weights[a], "label": AXIS_LABELS[a]} for a in AXES},
        "weights": dict(weights),
        "caps": caps,
        "caps_applied": applied,
        "counts": counts,
        "fix_plan": plan,
        "projected_after_fixes": projected,
        "profiles": sorted(PROFILES.keys()),
    }
