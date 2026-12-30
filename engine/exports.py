"""Exports: Markdown report, JSON bundle, CSVs and an iCalendar of the deadlines."""
from __future__ import annotations

import csv
import io
import json

SEVERITY_LABEL = {
    "critical": "CRITICAL", "high": "HIGH", "medium": "MEDIUM",
    "low": "LOW", "note": "NOTE",
}


def _money(value):
    if value is None:
        return "-"
    return "$%s" % format(int(round(value)), ",d")


def to_json(report):
    return json.dumps(report, indent=2, default=str)


def to_markdown(report):
    score = report["score"]
    hc = report["headcount"]
    budget = report["budget"]
    tl = report["timeline"]
    ros = report["run_of_show"]
    seat = report["seating"]
    event = report["event"]
    out = []
    add = out.append

    add("# Wedding plan review")
    add("")
    add("**Score: %s / 100 - %s**  " % (score["overall"], score["verdict_label"]))
    add("Profile: %s  " % score["profile"])
    add("Wedding date: %s (%s days away)  " % (tl["wedding_date"] or "not set",
                                               tl["days_to_wedding"] if tl["days_to_wedding"] is not None else "-"))
    add("Venue: %s  " % (event.get("venue") or "not set"))
    add("Generated: %s" % report["generated_at"])
    add("")

    add("## Headcount")
    add("")
    add("| Measure | Value |")
    add("| --- | --- |")
    add("| Invited (named + plus ones) | %d |" % hc["invited_total"])
    add("| Confirmed | %d |" % hc["confirmed"])
    add("| Undecided | %d |" % hc["undecided"])
    add("| Declined | %d |" % hc["declined"])
    add("| Expected to attend | %d |" % hc["expected"])
    add("| Children | %d |" % hc["children"])
    add("| Venue capacity | %s |" % (hc["venue_capacity"] or "not set"))
    add("| Tables needed | %d at %d seats |" % (hc["tables_needed"], hc["seats_per_table"]))
    if hc["dietary"]:
        add("| Dietary meals | %s |" % ", ".join("%s x%d" % (k, v) for k, v in sorted(hc["dietary"].items())))
    add("")

    add("## Scorecard")
    add("")
    add("| Axis | Score | Weight |")
    add("| --- | --- | --- |")
    for axis, data in score["axes"].items():
        add("| %s | %s | %d%% |" % (data["label"], data["score"], data["weight"]))
    add("")
    if score["caps_applied"]:
        add("Structural caps applied:")
        add("")
        for cap in score["caps_applied"]:
            add("- %s: %s capped at %s (was %s)" % (cap["id"], cap["reason"], cap["to"], cap["from"]))
        add("")
    if score["caps"]:
        add("Caps that applied to this plan: %s"
            % ", ".join("%s (%s)" % (c["id"], c["reason"]) for c in score["caps"]))
        add("")

    add("## Findings (%d)" % len(report["findings"]))
    add("")
    for severity in ("critical", "high", "medium", "low", "note"):
        group = [f for f in report["findings"] if f["severity"] == severity]
        if not group:
            continue
        add("### %s (%d)" % (SEVERITY_LABEL[severity], len(group)))
        add("")
        for f in group:
            add("**%s** - %s" % (f["title"], f["axis_label"]))
            add("")
            add("- Evidence: %s" % f["evidence"])
            add("- Why it matters: %s" % f["why"])
            add("- Fix: %s" % f["fix"])
            add("")

    add("## Fix plan")
    add("")
    add("Each step says the points it buys back. Projected score after each step is shown.")
    add("")
    add("| # | Step | Axis | Severity | Gain | Projected |")
    add("| --- | --- | --- | --- | --- | --- |")
    for i, step in enumerate(score["fix_plan"], 1):
        blocked = " (blocked)" if step["blocked_by"] else ""
        add("| %d | %s%s | %s | %s | %s | %s |" % (
            i, step["title"], blocked, step["axis_label"], step["severity"],
            step["gain"], step["projected"]))
    add("")
    add("Projected score once the plan is worked through: **%s**" % score["projected_after_fixes"])
    add("")

    add("## Budget")
    add("")
    if budget["total_budget"]:
        variance = budget["variance"]
        if variance is None:
            gap = "no variance yet"
        elif variance > 0:
            gap = "over by " + _money(variance)
        elif variance < 0:
            gap = "under by " + _money(-variance)
        else:
            gap = "exactly on budget"
        add("Total budget %s, planned %s, %s"
            % (_money(budget["total_budget"]), _money(budget["planned"]), gap))
        add("")
        add("| Category | Amount | Share | Usual range |")
        add("| --- | --- | --- | --- |")
        bench = {b["category"]: b for b in budget["benchmarks"]}
        for line in budget["lines"]:
            b = bench.get(line["category"])
            if b:
                add("| %s | %s | %.1f%% | %.0f-%.0f%% |" % (
                    line["label"], _money(line["amount"]), b["share_pct"], b["low_pct"], b["high_pct"]))
            else:
                add("| %s | %s | - | - |" % (line["label"], _money(line["amount"])))
        add("")
        add("Cost per guest: %s" % _money(budget["cost_per_guest"]))
        add("")
    else:
        add("No total budget in the brief.")
        add("")
    if report["catering"]["priced"]:
        c = report["catering"]
        add("Catering: %s a person, %d service charge, %d gratuity, %d tax -> %s for %d guests (%s a guest)"
            % (_money(c["per_person"]), int(c["service_charge_rate"] * 100),
               int(c["gratuity_rate"] * 100), int(c["tax_rate"] * 100),
               _money(c["total"]), hc["expected"], _money(c["per_guest"])))
        add("")
    if budget["cut_plan"]:
        add("Cut plan to close the gap:")
        add("")
        for cut in budget["cut_plan"]:
            add("- %s: %s - %s" % (cut["label"], _money(cut["amount"]), cut["reason"]))
        add("")

    add("## Timeline")
    add("")
    add("| Task | Due | Status | Why |")
    add("| --- | --- | --- | --- |")
    for task in tl["tasks"]:
        due = task["due"] or "-"
        status = task["status"]
        if status == "overdue" and task["days_until"] is not None:
            status = "overdue by %d days" % abs(task["days_until"])
        add("| %s | %s | %s | %s |" % (task["name"], due, status, task["why"]))
    add("")

    add("## Run of show")
    add("")
    if ros["entries"]:
        add("| Time | What |")
        add("| --- | --- |")
        for entry in ros["entries"]:
            add("| %s | %s |" % (entry["time"], entry["label"]))
        add("")
    if ros.get("sun"):
        sun = ros["sun"]
        add("Sun in %s: sunrise %s, sunset %s, golden hour from %s"
            % (sun.get("place"), sun.get("sunrise"), sun.get("sunset"), sun.get("golden_hour_start")))
        add("")
    if ros["gap_hours"] is not None:
        add("Gap between the ceremony and the reception: %.2f hours" % ros["gap_hours"])
        add("")

    add("## Seating chart")
    add("")
    add("%d tables, %d seats used of %d (%d empty), %d mixed tables"
        % (seat["table_count"], seat["seats_used"], seat["capacity"],
           seat["waste_seats"], seat["mixed_tables"]))
    add("")
    for table in seat["tables"]:
        names = []
        for member in table["members"]:
            label = member["name"]
            if member["plus_one"]:
                label += " (+1)"
            if member["kind"] == "child":
                label += " [child]"
            if member["meal"]:
                label += " [%s]" % member["meal"]
            if member["needs"]:
                label += " (%s)" % ", ".join(member["needs"])
            names.append(label)
        add("**Table %d** (%d of %d seats): %s"
            % (table["id"], table["seats_used"], table["capacity"], ", ".join(names) or "empty"))
        add("")
    if seat["conflicts"]:
        add("Conflicts:")
        add("")
        for conflict in seat["conflicts"]:
            add("- %s" % conflict["detail"])
        add("")

    if report.get("warnings"):
        add("## Parser warnings")
        add("")
        for warning in report["warnings"]:
            add("- %s" % warning)
        add("")

    return "\n".join(out)


def _csv(rows, headers):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def findings_csv(report):
    rows = []
    for f in report["findings"]:
        rows.append([f["id"], f["severity"], f["axis"], f["title"], f["evidence"], f["why"], f["fix"]])
    return _csv(rows, ["id", "severity", "axis", "title", "evidence", "why", "fix"])


def budget_csv(report):
    rows = []
    bench = {b["category"]: b for b in report["budget"]["benchmarks"]}
    for line in report["budget"]["lines"]:
        b = bench.get(line["category"], {})
        rows.append([line["category"], line["label"], line["amount"],
                     b.get("share_pct", ""), b.get("low_pct", ""), b.get("high_pct", "")])
    return _csv(rows, ["category", "label", "amount", "share_pct", "usual_low_pct", "usual_high_pct"])


def timeline_csv(report):
    rows = []
    for task in report["timeline"]["tasks"]:
        rows.append([task["name"], task["due"] or "", task["status"],
                     task["days_until"] if task["days_until"] is not None else "", task["why"]])
    return _csv(rows, ["task", "due", "status", "days_until", "why"])


def seating_csv(report):
    rows = []
    for table in report["seating"]["tables"]:
        for member in table["members"]:
            rows.append([table["id"], member["name"], member["side"], member["group"],
                         member["kind"], member["meal"], member["status"],
                         "yes" if member["plus_one"] else "", ", ".join(member["needs"])])
    return _csv(rows, ["table", "name", "side", "group", "kind", "meal", "rsvp", "plus_one", "needs"])


def fix_plan_csv(report):
    rows = []
    for i, step in enumerate(report["score"]["fix_plan"], 1):
        rows.append([i, step["title"], step["axis"], step["severity"], step["gain"],
                     step["projected"], step["blocked_by"] or "", step["fix"]])
    return _csv(rows, ["step", "title", "axis", "severity", "gain", "projected", "blocked_by", "fix"])


def _ics_escape(text):
    return str(text).replace("\\", "\\\\").replace(",", "\\").replace(";", "\\").replace("\n", "\\n")


def to_ics(report):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//wedding-forge//planning calendar//EN",
        "CALSCALE:GREGORIAN",
    ]
    stamp = report["generated_at"].replace("-", "").replace(":", "") + "Z"

    def event(uid, dtstart, summary, description, alarm_days=None):
        lines.append("BEGIN:VEVENT")
        lines.append("UID:%s@wedding-forge" % uid)
        lines.append("DTSTAMP:%s" % stamp)
        lines.append("DTSTART;VALUE=DATE:%s" % dtstart.replace("-", ""))
        lines.append("SUMMARY:%s" % _ics_escape(summary))
        if description:
            lines.append("DESCRIPTION:%s" % _ics_escape(description))
        if alarm_days:
            lines.append("BEGIN:VALARM")
            lines.append("TRIGGER:-P%dD" % alarm_days)
            lines.append("ACTION:DISPLAY")
            lines.append("DESCRIPTION:%s" % _ics_escape(summary))
            lines.append("END:VALARM")
        lines.append("END:VEVENT")

    for index, task in enumerate(report["timeline"]["tasks"]):
        if not task["due"] or task["status"] == "done":
            continue
        event("task-%d" % index, task["due"], task["name"], task["why"], 7)
    if report["timeline"]["wedding_date"]:
        event("wedding", report["timeline"]["wedding_date"], "The wedding", "Ceremony and reception")
    lines.append("END:VCALENDAR")
    return "\n".join(lines) + "\n"


EXPORTERS = {
    "md": ("report.md", "text/markdown", to_markdown),
    "markdown": ("report.md", "text/markdown", to_markdown),
    "json": ("report.json", "application/json", to_json),
    "csv": ("findings.csv", "text/csv", findings_csv),
    "budget-csv": ("budget.csv", "text/csv", budget_csv),
    "timeline-csv": ("timeline.csv", "text/csv", timeline_csv),
    "seating-csv": ("seating.csv", "text/csv", seating_csv),
    "plan-csv": ("fix-plan.csv", "text/csv", fix_plan_csv),
    "ics": ("plan.ics", "text/calendar", to_ics),
}


def export(report, fmt):
    if fmt not in EXPORTERS:
        raise KeyError(fmt)
    filename, mimetype, fn = EXPORTERS[fmt]
    return filename, mimetype, fn(report)
