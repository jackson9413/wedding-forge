"""The rules engine: every finding carries evidence, why it matters and a fix."""
from __future__ import annotations

AXES = ["budget", "guests", "timeline", "vendors", "day_of"]

AXIS_LABELS = {
    "budget": "Budget integrity",
    "guests": "Guests and seating",
    "timeline": "Timeline readiness",
    "vendors": "Vendor readiness",
    "day_of": "Day of logistics",
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "note": 4}


def money(value):
    return "$%s" % format(int(round(value)), ",d")


def _f(value):
    return money(value)


def build_findings(ctx):
    brief = ctx["brief"]
    hc = ctx["headcount"]
    budget = ctx["budget"]
    catering = ctx["catering"]
    tl = ctx["timeline"]
    ros = ctx["run_of_show"]
    seat = ctx["seating"]
    out = []

    def add(fid, axis, severity, title, evidence, why, fix):
        out.append({
            "id": fid, "axis": axis, "axis_label": AXIS_LABELS[axis],
            "severity": severity, "title": title,
            "evidence": evidence, "why": why, "fix": fix,
        })

    # ---------------- budget ----------------
    if not budget["has_total"]:
        add("budget-no-total", "budget", "critical",
            "No total budget in the brief",
            "The [Budget] section has no Total line",
            "Without a total there is nothing to measure every other line against, so the whole plan "
            "cannot be judged and overruns stay invisible until a vendor asks for money.",
            "Pick one total number - the amount you have actually set aside - and put it on the "
            "Total line. Every other check on this page depends on it.")
    else:
        if budget["over_budget"]:
            severity = "critical" if budget["over_by_pct"] > 15 else "high"
            add("budget-over", "budget", severity,
                "The plan is over the total budget",
                "Total budget %s, planned spend %s (%s over, %.1f%%)"
                % (_f(budget["total_budget"]), _f(budget["planned"]),
                   _f(budget["variance"]), budget["over_by_pct"]),
                "The money committed to these lines is already more than you said you had. "
                "Whoever is closest to the deficit will pay for it, and that is usually the venue.",
                "Cut %s. The largest over-benchmark lines are listed in the cut plan below."
                % (_f(budget["variance"]),))
        if budget["contingency"] is None:
            add("budget-no-contingency", "budget", "high",
                "There is no contingency line",
                "No contingency category in the budget",
                "The last ten percent of a wedding budget always goes to overtime, a broken "
                "heater, an extra guest or a re-run ceremony. Without a contingency that money "
                "comes out of a line you already spent.",
                "Add a contingency of 5-10%% of the total (%s). Hold it and do not spend it early."
                % _f(budget["total_budget"] * 0.08))
        elif budget["contingency_share"] < 0.05:
            add("budget-low-contingency", "budget", "medium",
                "The contingency is smaller than 5 percent",
                "Contingency %s is %.1f%% of the %s total"
                % (_f(budget["contingency"]), budget["contingency_share"] * 100, _f(budget["total_budget"])),
                "A contingency under 5 percent is gone with the first overtime invoice.",
                "Move the contingency to 8 percent (%s) and protect it."
                % _f(budget["total_budget"] * 0.08))
        unallocated = budget["total_budget"] - budget["planned"]
        if unallocated > budget["total_budget"] * 0.15:
            add("budget-unallocated", "budget", "medium",
                "A large part of the budget is not on any line",
                "%s of the %s total is not assigned to a category"
                % (_f(unallocated), _f(budget["total_budget"])),
                "Unassigned money usually means forgotten money: ceremony space, a cake cutting "
                "knife, a shuttle for the venue, tips for the band.",
                "Give the unassigned %s a job, or lower the total to what you have actually planned."
                % _f(unallocated))
        if not any(l["category"] == "venue" for l in budget["lines"]):
            add("budget-no-venue", "budget", "high",
                "The venue is not in the budget",
                "No venue line among %d budget categories" % budget["categories_count"],
                "The venue is usually the biggest single line and the one that locks the date.",
                "Add the venue cost including the site fee, tax and any minimum spend.")
        over_bench = [b for b in budget["benchmarks"] if b["over"]]
        for b in over_bench[:3]:
            add("budget-line-over-%s" % b["category"], "budget", "medium",
                "%s is above its usual share of the budget" % b["label"],
                "%s is %s, which is %.1f%% of the total against a usual %.0f-%.0f%%"
                % (b["label"], _f(b["amount"]), b["share_pct"], b["low_pct"], b["high_pct"]),
                "When one line eats the budget the other lines get squeezed and the day feels "
                "cheap in exactly one place.",
                "Bring %s back toward %.0f%% of the total - about %s less - or accept it "
                "deliberately and cut somewhere else."
                % (b["label"], b["high_pct"], _f(b["amount"] - b["high_pct"] / 100.0 * budget["total_budget"])))
        if budget["cost_per_guest"] and not (40 <= budget["cost_per_guest"] <= 1500):
            add("budget-cost-per-guest", "budget", "medium",
                "The cost per guest looks out of range",
                "%s a guest across %d expected guests"
                % (_f(budget["cost_per_guest"]), hc["expected"]),
                "Most weddings land between roughly $40 and $1,500 a guest once food, drink, "
                "rentals and the venue are counted, so a number outside that band usually means a "
                "line is wrong or missing.",
                "Recalculate per guest from the lines above, or work out which line is off.")

    if catering["priced"]:
        if budget["catering_budget"] is not None and budget["catering_gap"] and budget["catering_gap"] > 1:
            add("budget-catering-gap", "budget", "high",
                "The catering line does not cover the real catering cost",
                "Catering budgeted %s but food, service charge, gratuity and tax come to %s"
                % (_f(budget["catering_budget"]), _f(catering["total"])),
                "Service charge, gratuity and tax are added on top of the per person price at most "
                "venues, so a budget that only carries the food price is short by thousands.",
                "Raise the catering line to %s, or negotiate the service charge and gratuity into "
                "the per person price." % _f(catering["total"]))
        if not catering["includes_service"] and not catering["service_charge_rate"]:
            add("budget-no-service-charge", "budget", "medium",
                "No service charge rate on the catering",
                "Catering is %s a person with no service charge stated"
                % _f(catering["per_person"]),
                "Venues usually add 18-23 percent service charge on top of the food, and that is "
                "not discretionary.",
                "Ask the caterer for the per person price with service charge, gratuity and tax "
                "included, and use that number in the budget.")
        if not catering["tax_rate"]:
            add("budget-no-tax", "budget", "low",
                "No sales tax rate on the catering",
                "Catering priced at %s a person with no tax rate"
                % _f(catering["per_person"]),
                "Tax on food and service runs several percent depending on the state.",
                "Look up the rate for the county where the venue sits and add it to the budget.")

    # ---------------- guests and seating ----------------
    if not hc["invited_named"]:
        add("guests-none", "guests", "critical",
            "There is no guest list",
            "The [Guests] section is empty",
            "Without guests there is no headcount, no table plan, no caterer count and no way to "
            "know if the venue is big enough.",
            "Add one row per invited guest: name, side, family group, type, RSVP status and notes.")
    else:
        if hc["over_capacity"]:
            add("guests-over-capacity", "guests", "critical",
                "More guests than the venue can hold",
                "%d expected against a venue capacity of %d (%d over)"
                % (hc["expected"], hc["venue_capacity"], hc["over_capacity_by"]),
                "A venue over its own capacity is a fire code problem and a queue at the door, and "
                "it usually means paying for the overflow you did not plan for.",
                "Move %d guests off the list, move the wedding to a bigger room, or get the "
                "venue's written approval for the overflow."
                % hc["over_capacity_by"])
        elif not hc["venue_capacity"]:
            add("guests-no-capacity", "guests", "medium",
                "The venue capacity is unknown",
                "No Capacity line for %s" % (brief.event.get("venue") or "the venue"),
                "Capacity is the number that decides whether the venue and the headcount fit.",
                "Ask the venue for its seated capacity and put it on the Capacity line.")
        if hc["invited_named"] and hc["confirmed"] == 0 and hc["declined"] == 0:
            add("guests-no-responses", "guests", "high",
                "No guest has replied yet",
                "%d guests are all still marked as invited" % hc["invited_named"],
                "Seating, meal counts and the catering guarantee all depend on responses, and "
                "without them every number on this page is a guess.",
                "Work through the RSVPs, or set the RSVP deadline in the timeline and re-run this "
                "after it.")
        if hc["undecided"] and hc["invited_total"] and hc["undecided"] / float(hc["invited_total"]) > 0.25:
            add("guests-pending-share", "guests", "medium",
                "A quarter of the list has not answered",
                "%d of %d invited people have not replied"
                % (hc["undecided"], hc["invited_total"]),
                "The caterer guarantees a count, so late replies move money between the food and "
                "the contingency.",
                "Chase the outstanding replies, and hold a second count in the budget until the "
                "RSVP deadline passes.")
        if hc["plus_ones"] and not any(g.plus_one and g.name for g in brief.guests):
            pass
        if hc["dietary"] and not catering.get("notes"):
            add("guests-dietary-not-passed", "guests", "medium",
                "Dietary needs are not recorded anywhere for the caterer",
                "%d dietary meals counted: %s"
                % (sum(hc["dietary"].values()),
                   ", ".join("%s x%d" % (k, v) for k, v in sorted(hc["dietary"].items()))),
                "Caterers need the dietary count in the final numbers, and an allergy that only "
                "lives in a note on a seating chart is an allergy that gets missed.",
                "Add the counts to the [Catering] notes so they travel with the final headcount.")
        if seat["unplaced_count"]:
            add("guests-unplaced", "guests", "high",
                "Guests with no seat",
                "%d guests could not be seated: %s"
                % (seat["unplaced_count"], ", ".join(seat["unplaced"][:8])),
                "Seating is the contract between the headcount and the table count. "
                "Unseated guests are usually unseated at the venue too.",
                "Add tables, drop the guests that did not reply, or split the group that does not "
                "fit on one table.")
        for conflict in seat["conflicts"]:
            if conflict["type"] == "keep_apart":
                add("seating-keep-apart", "guests", "critical",
                    "Two guests who must be apart are seated together",
                    conflict["detail"],
                    "A seating conflict is the one thing at a wedding that people notice and "
                    "photograph. This one will be seen.",
                    "Move one of them to another table and update the chart. The chart below "
                    "shows every table.")
                break
        for conflict in seat["conflicts"]:
            if conflict["type"] == "split_group":
                add("seating-split-group", "guests", "high",
                    "A group had to be split across tables",
                    conflict["detail"],
                    "A family that is split up spends the reception looking for each other, and "
                    "it is the single most common complaint about a seating chart.",
                    "Give the group a table of its own, reduce the table size, or split it "
                    "deliberately between two tables that are next to each other.")
                break
        for conflict in seat["conflicts"]:
            if conflict["type"] == "child_alone":
                add("seating-child-alone", "guests", "high",
                    "Children seated with no adult",
                    conflict["detail"],
                    "A table of children without an adult needs a second adult nearby, and it is "
                    "also where kids get in the way of speeches.",
                    "Move a parent or guardian onto that table, or put the table next to one "
                    "with adults on it.")
                break
        if any(c["type"] in ("unknown_must_sit", "unknown_keep_apart") for c in seat["conflicts"]):
            bad = [c for c in seat["conflicts"]
                   if c["type"] in ("unknown_must_sit", "unknown_keep_apart")]
            add("seating-unknown-name", "guests", "medium",
                "A seating rule points at somebody who is not on the list",
                bad[0]["detail"],
                "A rule that names a guest who is not there cannot be satisfied, so the chart is "
                "built on a rule that does not exist.",
                "Fix the spelling of the name, or add the guest to the list.")
        if seat["single_side_tables"] and seat["mixed_tables"] < seat["filled_tables"]:
            single = seat["single_side_tables"][0]
            add("seating-single-side", "guests", "low",
                "Some tables hold only one side of the family",
                "Table %d holds only %s guests: %s"
                % (single["table"], single["side"], ", ".join(single["members"][:6])),
                "A table of one side is sometimes right for elder relatives and sometimes reads "
                "like a camp. It is worth deciding on purpose.",
                "Check the table against the families involved and add one guest from the other "
                "side if it is a full table of one side.")
        if seat["waste_pct"] > 15 and seat["capacity"]:
            add("seating-waste", "guests", "low",
                "The table plan leaves a lot of empty seats",
                "%d empty seats out of %d (%.1f%%)"
                % (seat["waste_seats"], seat["capacity"], seat["waste_pct"]),
                "Empty seats mean you paid for a bigger room and a bigger table count than you "
                "needed.",
                "Reduce the number of tables or the table size to match the confirmed count.")
        if brief.event.get("target_guests") and hc["expected"]:
            target = brief.event["target_guests"]
            if abs(hc["expected"] - target) / float(target) > 0.2:
                add("guests-target-mismatch", "guests", "medium",
                    "The guest count does not match the target",
                    "Target %d guests, %d expected" % (target, hc["expected"]),
                    "The venue and the caterer were probably sized against the target, so the "
                    "difference lands on somebody.",
                    "Reconcile the list with the target before the venue contract is signed.")

    # ---------------- timeline ----------------
    if not tl["has_date"]:
        add("timeline-no-date", "timeline", "critical",
            "There is no wedding date",
            "The [Event] section has no Date line",
            "Every deadline in a wedding plan is counted backwards from the date. Without it "
            "there is no way to know what is late.",
            "Add the date on the Date line. Everything else on this page hangs off it.")
    else:
        if tl["days_to_wedding"] is not None and tl["days_to_wedding"] < 0:
            add("timeline-date-past", "timeline", "critical",
                "The wedding date is in the past",
                "Date %s is %d days ago"
                % (tl["wedding_date"], abs(tl["days_to_wedding"])),
                "Either the date is wrong or this brief is for a wedding that has already happened.",
                "Correct the date, or use this brief as a record of the wedding that was.")
        for missing in tl["missing_essential"]:
            label = {"venue": "venue", "catering": "caterer", "photo": "photographer"}[missing]
            severity = "critical" if (missing == "venue" and (tl["days_to_wedding"] or 999) < 400) else "high"
            add("timeline-missing-%s" % missing, "timeline", severity,
                "The %s is not booked" % label,
                "No booked %s in the vendor list" % label,
                "The venue and the caterer decide the date and the guest count; without them the "
                "plan cannot be priced or scheduled.",
                "Get quotes and book the %s before spending anything else." % label)
        if tl["overdue"]:
            add("timeline-overdue", "timeline", "high" if len(tl["overdue"]) < 6 else "critical",
                "%d planning deadlines have already passed" % len(tl["overdue"]),
                "Overdue: %s" % ", ".join(t["name"] for t in tl["overdue"][:6]),
                "Each of these is a decision that should already have been made, and several of "
                "them have a price that grows the longer they wait.",
                "Work through them in order. The cut plan below starts with the ones that cost "
                "money to be late.")
        if tl["due_now"]:
            add("timeline-due-now", "timeline", "medium",
                "%d deadlines land in the next 30 days" % len(tl["due_now"]),
                "Due soon: %s" % ", ".join(t["name"] for t in tl["due_now"][:6]),
                "This is the window where vendors want final numbers.",
                "Set the dates in your calendar now and treat them as fixed.")
        if tl["days_to_wedding"] is not None and 0 < tl["days_to_wedding"] < 56 and "stationery" not in tl["booked_categories"]:
            add("timeline-late-invitations", "timeline", "high",
                "Invitations have not gone out and there is little time left",
                "%d days to the wedding with no stationery booked" % tl["days_to_wedding"],
                "Invitations need eight weeks to reach people who then need time to travel and "
                "reply. Past that point the guest list is out of your hands.",
                "Send invitations today, or ask every guest you are unsure about by phone this "
                "week.")
        if tl["days_to_wedding"] is not None and 0 < tl["days_to_wedding"] < 90 and tl["missing_essential"]:
            add("timeline-short-fuse", "timeline", "critical",
                "The wedding is %d days away and core vendors are missing" % tl["days_to_wedding"],
                "Missing: %s" % ", ".join(tl["missing_essential"]),
                "Under ninety days, the good vendors are gone and you will be paying more for "
                "worse.",
                "Book the remaining essentials this week and expect to spend more to get a date "
                "you wanted.")
        for v in brief.vendors:
            if v.status == "booked" and v.deposit is not None and not v.deposit_paid:
                add("timeline-deposit-%s" % v.name.lower().replace(" ", "-"), "timeline", "medium",
                    "The %s deposit is not marked as paid" % v.name,
                    "%s: status %s, deposit %s, not marked paid"
                    % (v.name, v.status, _f(v.deposit or 0)),
                    "An unpaid deposit is the easiest way to lose a date: the vendor has no "
                    "obligation to hold it.",
                    "Pay the deposit and write the date down on the contract.")
                break

    # ---------------- vendors ----------------
    if not brief.vendors:
        add("vendors-none", "vendors", "high",
            "No vendor list",
            "The [Vendors] section is empty",
            "The vendor list is where deposits, balances and contracts are tracked.",
            "Add one row per vendor with the category, the status, the deposit and the balance "
            "due date.")
    else:
        if len(brief.vendors) < 5:
            add("vendors-few", "vendors", "medium",
                "Only %d vendors on the list" % len(brief.vendors),
                "Vendors: %s" % ", ".join(v.name for v in brief.vendors),
                "A wedding runs on more than a venue and a caterer: photos, music, flowers, "
                "rentals, a cake and a cake knife.",
                "Check what is still missing for the date and the guest count.")
        missing_cat = [v.name for v in brief.vendors if not v.category]
        if missing_cat:
            add("vendors-missing-category", "vendors", "medium",
                "Some vendors have no category",
                "No category for: %s" % ", ".join(missing_cat[:5]),
                "The category is how the contract checklist and the run of show know what each "
                "vendor is for.",
                "Give each one a category: venue, catering, photo, florals, music, cake, rentals, "
                "stationery or transportation.")
        by_cat = {}
        for v in brief.vendors:
            if v.category:
                by_cat.setdefault(v.category, []).append(v.name)
        for cat, names in sorted(by_cat.items()):
            if len(names) > 1:
                add("vendors-duplicate-%s" % cat, "vendors", "medium",
                    "Two vendors booked in the same category",
                    "%s: %s" % (cat, ", ".join(names)),
                    "Two of the same category usually means one of them is no longer booked.",
                "Confirm which one is live and mark the other as not booked.")
                break
        no_deposit = [v.name for v in brief.vendors if v.status == "booked" and v.deposit is None]
        if no_deposit:
            add("vendors-no-deposit", "vendors", "medium",
                "Some booked vendors have no deposit recorded",
                "No deposit amount for: %s" % ", ".join(no_deposit[:5]),
                "The deposit is the only thing that locks the date in writing.",
                "Find the deposit on each contract and put the amount on the row.")
        no_balance = [v.name for v in brief.vendors if v.status == "booked" and not v.balance_due]
        if no_balance:
            add("vendors-no-balance-date", "vendors", "low",
                "Some booked vendors have no balance due date",
                "No balance due date for: %s" % ", ".join(no_balance[:5]),
                "Balances come due in the week before the wedding, and that is the week you "
                "will not want to think about it.",
                "Put the balance due date on each vendor row and set a reminder.")
        inquiries = [v.name for v in brief.vendors if v.status == "inquiry"]
        if inquiries:
            add("vendors-inquiry", "vendors", "medium",
                "Some vendors are still only inquiries",
                "Still inquiring: %s" % ", ".join(inquiries[:5]),
                "An inquiry is not a booking, and the date is still free.",
                "Get quotes and turn them into bookings, or take them off the list so the plan "
                "is honest.")

    # ---------------- day of ----------------
    if not ros["ceremony"]:
        add("dayof-no-ceremony", "day_of", "high",
            "No ceremony time",
            "The [Event] section has no Ceremony Time line",
            "The ceremony time drives the whole day: vendor arrivals, the cocktail hour, when "
            "dinner is served and when it ends.",
            "Set the ceremony time, then build the run of show around it.")
    if not ros["reception"]:
        add("dayof-no-reception", "day_of", "high",
            "No reception start time",
            "The [Event] section has no Reception Start line",
            "Without it there is no way to check the gap between the ceremony and the food, which "
            "is where guests quietly leave.",
            "Set the reception start time and the end time.")
    if ros["gap_hours"] is not None:
        if ros["gap_hours"] > 2.5:
            add("dayof-big-gap", "day_of", "high",
                "A long gap between the ceremony and the reception",
                "%.1f hours between the end of the ceremony and the reception" % ros["gap_hours"],
                "Guests who are standing around with a drink for two and a half hours are the "
                "guests who leave before dinner and take their gifts with them.",
                "Move the reception start to within 90 minutes of the ceremony, or put something "
                "in the gap: a cocktail bar, a photo booth, a second location for the cocktail "
                "hour.")
        elif ros["gap_hours"] < 0.25:
            add("dayof-no-cocktail", "day_of", "medium",
                "No time between the ceremony and the reception",
                "%.2f hours between the ceremony and the reception" % ros["gap_hours"],
                "With no gap there is no cocktail hour, so guests walk straight from the "
                "ceremony to their seats and the room is dead when they arrive.",
                "Give the cocktail hour back, 45 to 60 minutes.")
    if ros["ceremony_after_sunset"]:
        add("dayof-after-sunset", "day_of", "high",
            "The ceremony starts after sunset",
            "Ceremony at %s, sunset at %s"
            % (ros["ceremony"], (ros.get("sun") or {}).get("sunset")),
            "Every ceremony photograph will be taken by the only light you have, and the room "
            "will be lit by whatever the venue turns on.",
            "Move the ceremony at least 90 minutes earlier so it ends near sunset, or accept "
            "the light and plan the pictures for the reception instead.")
    if ros["golden_hour_overlap"]:
        add("dayof-golden-hour", "day_of", "note",
            "Golden hour overlaps your ceremony or cocktail hour",
            "Sunset %s, golden hour from %s"
            % ((ros.get("sun") or {}).get("sunset"), (ros.get("sun") or {}).get("golden_hour_start")),
            "Warm low light is the best light you will get all day, and this is the window where "
            "you get it for free.",
            "Plan the couple portraits and the first look around this window.")
    for c in ros["contention"]:
        add("dayof-arrival-contention", "day_of", "medium",
            "Two vendors arrive in the same quarter hour",
            "%s and %s both at %s" % (c["a"], c["b"], c["time"]),
            "One loading door, one parking area, and two crews of six people arriving together "
            "is how the morning falls apart.",
            "Move one arrival window by half an hour and tell both vendors the new time.")
        break
    if ros.get("late_setup"):
        entry = ros["late_setup"][0]
        add("dayof-late-setup", "day_of", "medium",
            "A vendor arrives too close to the ceremony",
            "%s at %s, %d minutes before the ceremony"
            % (entry["label"], entry["time"], entry.get("minutes", 0)),
            "Setup crews need time to install. A florist who arrives the hour before the "
            "ceremony is still working when the guests walk in.",
            "Ask the vendor for their setup window and move it earlier on the run of show.")
    if ros["dinner_minutes"] > 100:
        add("dayof-long-dinner", "day_of", "medium",
            "Dinner service is planned for a long time",
            "%d minutes of dinner service" % ros["dinner_minutes"],
            "Plated dinners run long. If the service is 100 minutes and the speeches start after "
            "it, the dancing starts at midnight.",
            "Plan 90 minutes of service, or put the speeches during the main course.")
    if ros["reception_end"] and ros["reception_end"] < "22:00":
        add("dayof-early-end", "day_of", "low",
            "The reception ends early",
            "Reception ends at %s" % ros["reception_end"],
            "Most guests plan their evening around the expectation of a late finish.",
            "Check what the venue allows and set the end time to match the music.")

    out.sort(key=lambda f: (SEVERITY_ORDER.get(f["severity"], 9), f["axis"], f["id"]))
    return out
