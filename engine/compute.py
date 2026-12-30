"""Computations for the wedding planning workbench.

Everything here is pure standard library and fully deterministic: given the
same brief and the same "today", the numbers are always the same.
"""
from __future__ import annotations

import datetime
import math
from collections import defaultdict

# ---------------------------------------------------------------------------
# places (approximate lat / lon / utc offset) used for the sunset maths
# ---------------------------------------------------------------------------

PLACES = {
    "st louis": (38.6270, -90.1994, -6, 1), "st. louis": (38.6270, -90.1994, -6, 1),
    "chicago": (41.8781, -87.6298, -6, 1), "new york": (40.7128, -74.0060, -5, 1),
    "brooklyn": (40.6782, -73.9442, -5, 1), "los angeles": (34.0522, -118.2437, -8, 1),
    "san francisco": (37.7749, -122.4194, -8, 1), "seattle": (47.6062, -122.3321, -8, 1),
    "denver": (39.7392, -104.9903, -7, 1), "austin": (30.2672, -97.7431, -6, 1),
    "dallas": (32.7767, -96.7970, -6, 1), "houston": (29.7604, -95.3698, -6, 1),
    "philadelphia": (39.9526, -75.1652, -5, 1), "boston": (42.3601, -71.0589, -5, 1),
    "atlanta": (33.7490, -84.3880, -5, 1), "miami": (25.7617, -80.1918, -5, 1),
    "orlando": (28.5383, -81.3792, -5, 1), "washington": (38.9072, -77.0369, -5, 1),
    "nashville": (36.1627, -86.7816, -6, 1), "charlotte": (35.2271, -80.8431, -5, 1),
    "raleigh": (35.7796, -78.6382, -5, 1), "minneapolis": (44.9778, -93.2650, -6, 1),
    "detroit": (42.3314, -83.0458, -5, 1), "portland": (45.5152, -122.6784, -8, 1),
    "san diego": (32.7157, -117.1611, -8, 1), "phoenix": (33.4484, -112.0740, -7, 1),
    "las vegas": (36.1699, -115.1398, -8, 1), "salt lake city": (40.7608, -111.8910, -7, 1),
    "kansas city": (39.0997, -94.5786, -6, 1), "st paul": (44.9537, -93.0900, -6, 1),
    "pittsburgh": (40.4406, -79.9959, -5, 1), "cleveland": (41.4993, -81.6944, -5, 1),
    "columbus": (39.9612, -82.9988, -5, 1), "indianapolis": (39.7684, -86.1581, -5, 1),
    "milwaukee": (43.0389, -87.9065, -6, 1), "new orleans": (29.9511, -90.0715, -6, 1),
    "baltimore": (39.2904, -76.6122, -5, 1), "sacramento": (38.5816, -121.4944, -8, 1),
    "tampa": (27.9506, -82.4572, -5, 1), "jacksonville": (30.3322, -81.6557, -5, 1),
    "columbia": (34.0007, -81.0348, -5, 1), "charleston": (32.7765, -79.9311, -5, 1),
    "savannah": (32.0809, -81.0912, -5, 1), "asheville": (35.5951, -82.5515, -5, 1),
    "boise": (43.6150, -116.2023, -7, 1), "omaha": (41.2565, -95.9345, -6, 1),
    "des moines": (41.5868, -93.6250, -6, 1), "little rock": (34.7465, -92.2896, -6, 1),
    "birmingham": (33.5186, -86.8104, -6, 1), "memphis": (35.1495, -90.0490, -6, 1),
    "louisville": (38.2527, -85.7585, -5, 1), "oklahoma city": (35.4676, -97.5164, -6, 1),
    "tucson": (32.2226, -110.9747, -7, 1), "albuquerque": (35.0844, -106.6504, -7, 1),
    "buffalo": (42.8864, -78.8784, -5, 1), "albany": (42.6526, -73.7562, -5, 1),
    "hartford": (41.7658, -72.6734, -5, 1), "providence": (41.8240, -71.4128, -5, 1),
    "portland me": (43.6591, -70.2568, -5, 1), "anchorage": (61.2181, -149.9003, -9, 1),
    "honolulu": (21.3069, -157.8583, -10, 0), "london": (51.5074, -0.1278, 0, 0),
    "paris": (48.8566, 2.3522, 1, 0), "berlin": (52.5200, 13.4050, 1, 0),
    "rome": (41.9028, 12.4964, 1, 0), "madrid": (40.4168, -3.7038, 1, 0),
    "barcelona": (41.3874, 2.1686, 1, 0), "lisbon": (38.7223, -9.1393, 0, 0),
    "amsterdam": (52.3676, 4.9041, 1, 0), "dublin": (53.3498, -6.2603, 0, 0),
    "edinburgh": (55.9533, -3.1883, 0, 0), "zurich": (47.3769, 8.5417, 1, 0),
    "vienna": (48.2082, 16.3738, 1, 0), "prague": (50.0755, 14.4378, 1, 0),
    "copenhagen": (55.6761, 12.5683, 1, 0), "stockholm": (59.3293, 18.0686, 1, 0),
    "oslo": (59.9139, 10.7522, 1, 0), "helsinki": (60.1699, 24.9384, 2, 0),
    "tokyo": (35.6762, 139.6503, 9, 0), "kyoto": (35.0116, 135.7681, 9, 0),
    "osaka": (34.6937, 135.5023, 9, 0), "singapore": (1.3521, 103.8198, 8, 0),
    "hong kong": (22.3193, 114.1694, 8, 0), "sydney": (-33.8688, 151.2093, 10, 0),
    "melbourne": (-37.8136, 144.9631, 10, 0), "toronto": (43.6532, -79.3832, -5, 1),
    "vancouver": (49.2827, -123.1207, -8, 1), "montreal": (45.5017, -73.5673, -5, 1),
    "mexico city": (19.4326, -99.1332, -6, 0), "lisbon portugal": (38.7223, -9.1393, 0, 0),
}


def _us_dst_active(day: datetime.date) -> bool:
    """US daylight saving: second Sunday in March to first Sunday in November."""
    year = day.year
    march = datetime.date(year, 3, 1)
    sunday_march = march + datetime.timedelta(days=(6 - march.weekday()) % 7)
    first_sunday = datetime.date(year, 11, 1)
    first_sunday += datetime.timedelta(days=(6 - first_sunday.weekday()) % 7)
    start = sunday_march + datetime.timedelta(days=7)
    return start <= day < first_sunday


def _place_entry(place: str):
    text = (place or "").strip().lower()
    if text in PLACES:
        return PLACES[text]
    if "," in text:
        head = text.split(",")[0].strip()
        tail = text.split(",")[1].strip()
        if head in PLACES:
            return PLACES[head]
        if tail in PLACES:
            return PLACES[tail]
    return None


def _offset_for(place: str, day: datetime.date) -> float:
    entry = _place_entry(place)
    if not entry:
        return 0.0
    lat, lon, offset, is_us = entry
    if is_us and _us_dst_active(day):
        offset += 1
    return float(offset)


def sun_times(day: datetime.date, lat: float, lon: float, utc_offset: float):
    """NOAA solar position maths: sunrise and sunset as local HH:MM strings."""
    n = day.timetuple().tm_yday
    gamma = 2.0 * math.pi / 365.0 * (n - 1 + 0.5)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                       - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.001480 * math.sin(3 * gamma))
    latr = math.radians(lat)
    zenith = math.radians(90.833)
    cos_ha = (math.cos(zenith) / (math.cos(latr) * math.cos(decl))
              - math.tan(latr) * math.tan(decl))
    if cos_ha > 1 or cos_ha < -1:
        return {"sunrise": None, "sunset": None, "polar": True}
    ha = math.degrees(math.acos(cos_ha))
    west_lon = -lon
    sunset_utc_min = 720 + 4 * (west_lon + ha) - eqtime
    sunrise_utc_min = 720 + 4 * (west_lon - ha) - eqtime
    return {
        "sunrise": _minutes_to_hhmm(sunrise_utc_min + utc_offset * 60),
        "sunset": _minutes_to_hhmm(sunset_utc_min + utc_offset * 60),
        "golden_hour_start": _minutes_to_hhmm(sunset_utc_min + utc_offset * 60 - 60),
        "polar": False,
    }


def _minutes_to_hhmm(minutes):
    minutes = int(round(minutes)) % (24 * 60)
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def _hhmm_to_minutes(text):
    if not text or ":" not in str(text):
        return None
    try:
        hour, minute = str(text).split(":")[:2]
        return int(hour) * 60 + int(minute)
    except (ValueError, TypeError):
        return None


def _add_minutes(hhmm, delta):
    base = _hhmm_to_minutes(hhmm)
    if base is None:
        return None
    return _minutes_to_hhmm(base + delta)


# ---------------------------------------------------------------------------
# headcount
# ---------------------------------------------------------------------------

def headcount(brief):
    party = [g for g in brief.guests if g.kind in ("adult", "child")]
    crew = [g for g in brief.guests if g.kind == "vendor"]
    attending = [g for g in party if g.status == "attending"]
    pending = [g for g in party if g.status == "pending"]
    declined = [g for g in party if g.status == "declined"]
    no_reply = [g for g in party
                if g.status not in ("attending", "declined", "pending")]

    def plus_ones(group):
        return sum(1 for g in group if g.plus_one)

    confirmed = len(attending) + plus_ones(attending)
    undecided = len(pending) + len(no_reply) + plus_ones(pending) + plus_ones(no_reply)
    expected = confirmed + undecided
    declined_count = len(declined) + plus_ones(declined)

    seats_per_table = brief.event.get("seats_per_table") or brief.seating.get("table_size") or 10
    tables_needed = int(math.ceil(expected / float(seats_per_table))) if expected else 0

    children = [g for g in attending + pending if g.kind == "child"]
    adults = [g for g in attending + pending if g.kind == "adult"]
    adult_meals = len(adults) + sum(1 for g in adults if g.plus_one)
    child_meals = len(children) + sum(1 for g in children if g.plus_one)

    dietary = defaultdict(int)
    for g in attending + pending:
        if g.meal:
            dietary[g.meal] += 1
        elif g.kind == "child":
            dietary["kid meal"] += 1

    capacity = brief.event.get("capacity") or 0
    over_capacity = bool(capacity and expected > capacity)

    return {
        "invited_named": len(party),
        "invited_total": len(party) + plus_ones(party),
        "confirmed": confirmed,
        "undecided": undecided,
        "expected": expected,
        "declined": declined_count,
        "adults": len(adults),
        "children": len(children),
        "adult_meals": adult_meals,
        "child_meals": child_meals,
        "meals": adult_meals + child_meals,
        "crew": len(crew),
        "plus_ones": plus_ones(party),
        "seats_per_table": seats_per_table,
        "tables_needed": tables_needed,
        "seats_needed": expected,
        "venue_capacity": capacity,
        "over_capacity": over_capacity,
        "over_capacity_by": max(0, expected - capacity) if capacity else 0,
        "dietary": dict(dietary),
        "attending_names": [g.name for g in attending],
        "pending_names": [g.name for g in pending],
    }


def catering_costs(brief, hc):
    cat = brief.catering or {}
    per_person = cat.get("per_person") or 0.0
    kid_price = cat.get("kid_per_person")
    if kid_price is None:
        kid_price = per_person
    service = cat.get("service_charge") or 0.0
    gratuity = cat.get("gratuity") or 0.0
    tax = cat.get("tax") or 0.0
    includes_service = bool(cat.get("includes_service"))

    adults = hc.get("adult_meals", hc["adults"])
    children = hc.get("child_meals", hc["children"])
    base = adults * per_person + children * kid_price
    service_amount = 0.0 if includes_service else base * service
    gratuity_amount = 0.0 if includes_service else base * gratuity
    taxable = base + service_amount + gratuity_amount
    tax_amount = taxable * tax
    total = base + service_amount + gratuity_amount + tax_amount
    per_guest = (total / float(hc["expected"])) if hc["expected"] else 0.0
    return {
        "per_person": per_person,
        "kid_price": kid_price,
        "service_charge_rate": service,
        "gratuity_rate": gratuity,
        "tax_rate": tax,
        "includes_service": includes_service,
        "food": round(base, 2),
        "service_charge": round(service_amount, 2),
        "gratuity": round(gratuity_amount, 2),
        "tax": round(tax_amount, 2),
        "total": round(total, 2),
        "per_guest": round(per_guest, 2),
        "priced": bool(per_person),
        "notes": (cat.get("notes") or "").strip(),
    }


# ---------------------------------------------------------------------------
# budget
# ---------------------------------------------------------------------------

BENCHMARKS = {
    "venue": (0.26, 0.40),
    "catering": (0.28, 0.42),
    "attire": (0.05, 0.12),
    "florals": (0.02, 0.06),
    "photo": (0.08, 0.15),
    "music": (0.05, 0.10),
    "stationery": (0.01, 0.04),
    "cake": (0.02, 0.05),
    "rentals": (0.02, 0.06),
    "decor": (0.03, 0.10),
    "transportation": (0.01, 0.04),
    "favors": (0.005, 0.02),
    "contingency": (0.05, 0.10),
    "honeymoon": (0.05, 0.15),
    "misc": (0.0, 0.05),
}

CATEGORY_LABELS = {
    "venue": "Venue", "catering": "Catering", "attire": "Attire",
    "florals": "Florals", "photo": "Photo and video", "music": "Music or DJ",
    "stationery": "Stationery", "cake": "Cake", "rentals": "Rentals",
    "decor": "Decor", "transportation": "Transportation", "favors": "Favors",
    "contingency": "Contingency", "honeymoon": "Honeymoon", "misc": "Everything else",
}


def budget_analysis(brief, hc, catering):
    raw = brief.budget or {}
    total_budget = raw.get("total")
    lines = []
    planned = 0.0
    for cat, amount in raw.items():
        if cat.startswith("_") or cat == "total":
            continue
        if isinstance(amount, dict):
            for sub, sub_amount in amount.items():
                lines.append({"category": sub, "label": sub.title(), "amount": float(sub_amount or 0)})
                planned += float(sub_amount or 0)
            continue
        lines.append({"category": cat, "label": CATEGORY_LABELS.get(cat, cat.title()),
                      "amount": float(amount or 0)})
        planned += float(amount or 0)

    order = raw.get("_order") or []
    if order:
        rank = {c: i for i, c in enumerate(order)}
        lines.sort(key=lambda l: rank.get(l["category"], 999))

    variance = None
    if total_budget:
        variance = planned - float(total_budget)

    bench = []
    if total_budget:
        for line in lines:
            low, high = BENCHMARKS.get(line["category"], (0.0, 0.10))
            share = line["amount"] / float(total_budget)
            bench.append({
                "category": line["category"],
                "label": line["label"],
                "amount": line["amount"],
                "share": round(share, 4),
                "share_pct": round(share * 100, 1),
                "low_pct": round(low * 100, 1),
                "high_pct": round(high * 100, 1),
                "over": share > high + 1e-9,
                "under": share < low - 1e-9,
            })

    contingency = None
    for line in lines:
        if line["category"] == "contingency":
            contingency = line["amount"]
    contingency_share = (contingency / float(total_budget)) if (contingency and total_budget) else 0.0

    catering_budget = None
    for line in lines:
        if line["category"] == "catering":
            catering_budget = line["amount"]
    catering_gap = None
    if catering_budget is not None and catering["priced"]:
        catering_gap = catering["total"] - catering_budget

    cost_per_guest = (planned / float(hc["expected"])) if (planned and hc["expected"]) else 0.0

    cut_plan = []
    if total_budget and variance and variance > 0:
        over = variance
        ranked = sorted([b for b in bench if b["over"] and b["category"] != "contingency"],
                        key=lambda b: (b["share"] - b["high_pct"] / 100.0), reverse=True)
        for b in ranked:
            excess = b["amount"] - (b["high_pct"] / 100.0) * float(total_budget)
            if excess <= 0:
                continue
            take = min(excess, over)
            cut_plan.append({
                "category": b["category"],
                "label": b["label"],
                "amount": round(take, 2),
                "reason": "%s is %.1f%% of the budget, above the %.0f-%.0f%% range for this line"
                          % (b["label"], b["share_pct"], b["low_pct"], b["high_pct"]),
            })
            over -= take
            if over <= 1:
                break
        if over > 1:
            cut_plan.append({
                "category": "misc",
                "label": "Trim across the board",
                "amount": round(over, 2),
                "reason": "No single line is over its benchmark; cut %.1f%% across the discretionary lines"
                          % (over / float(total_budget) * 100),
            })

    return {
        "total_budget": total_budget,
        "planned": round(planned, 2),
        "variance": round(variance, 2) if variance is not None else None,
        "over_budget": bool(variance is not None and variance > 0),
        "over_by_pct": round(variance / float(total_budget) * 100, 1) if (variance and total_budget and variance > 0) else 0.0,
        "lines": lines,
        "benchmarks": bench,
        "contingency": contingency,
        "contingency_share": round(contingency_share, 4),
        "catering_budget": catering_budget,
        "catering_gap": round(catering_gap, 2) if catering_gap is not None else None,
        "cost_per_guest": round(cost_per_guest, 2),
        "cut_plan": cut_plan,
        "has_total": bool(total_budget),
        "categories_count": len(lines),
    }


# ---------------------------------------------------------------------------
# timeline
# ---------------------------------------------------------------------------

TIMELINE_TASKS = [
    ("Book the venue", 270, "venue", "Prime Saturdays sell out nine to twelve months out."),
    ("Book the caterer", 240, "catering", "Caterers hold the best dates early and quote per guest."),
    ("Order the dress", 180, "attire", "Bridal gowns run four to nine months out in sizing."),
    ("Book the photographer", 180, "photo", "The strongest shooters book twelve months ahead."),
    ("Book the florist", 120, "florals", "Florists take seasonal work six months ahead."),
    ("Mail the save the dates", 120, "stationery", "Save the dates go out six to eight months ahead."),
    ("Book the band or DJ", 90, "music", "Bands book out the year; DJs are more flexible."),
    ("Order the cake", 60, "cake", "Bakers take orders two to three months ahead."),
    ("Mail the invitations", 56, "stationery", "Eight weeks is the standard; ten weeks for a destination."),
    ("Final fitting", 30, "attire", "Leave six to eight weeks for alterations and a second fitting."),
    ("Order the rentals", 30, "rentals", "Rental inventory is committed about a month out."),
    ("RSVP deadline", 21, None, "Two to three weeks before the wedding is the norm."),
    ("Final headcount to the caterer", 10, "catering", "Caterers need the guaranteed count ten days out."),
    ("Final numbers to the florist", 14, "florals", "Florists need final counts two weeks out."),
    ("Final numbers to the bakery", 14, "cake", "Bakeries need serving counts two weeks out."),
    ("Pay the remaining vendor balances", 7, None, "Balances are normally due in the week before."),
    ("Send the seating chart to the venue", 5, None, "The venue wants the final chart in the last week."),
]

VENDOR_CATEGORY_ALIASES = {
    "venue": "venue", "reception venue": "venue",
    "catering": "catering", "caterer": "catering", "food": "catering", "bar": "catering",
    "photo": "photo", "photography": "photo", "photographer": "photo", "video": "photo",
    "florist": "florals", "florals": "florals", "flowers": "florals",
    "music": "music", "dj": "music", "band": "music", "dj and band": "music",
    "cake": "cake", "bakery": "cake", "dessert": "cake",
    "rentals": "rentals", "rental": "rentals", "tables and chairs": "rentals",
    "stationery": "stationery", "invitations": "stationery", "invites": "stationery",
    "transportation": "transportation", "transport": "transportation", "shuttle": "transportation",
    "planner": "planner", "coordinator": "planner",
    "attire": "attire", "dress": "attire",
}


def vendor_category(vendor):
    return VENDOR_CATEGORY_ALIASES.get(vendor.category, vendor.category)


def timeline(brief, today=None):
    today = today or datetime.date.today()
    date_text = brief.event.get("date")
    wedding_date = None
    if date_text:
        try:
            wedding_date = datetime.date.fromisoformat(str(date_text)[:10])
        except ValueError:
            wedding_date = None

    booked = {}
    for v in brief.vendors:
        cat = vendor_category(v)
        if not cat:
            continue
        if v.status == "booked" or v.deposit_paid:
            booked.setdefault(cat, []).append(v)

    tasks = []
    for name, offset, cat, why in TIMELINE_TASKS:
        due = wedding_date - datetime.timedelta(days=offset) if wedding_date else None
        days_until = (due - today).days if due else None
        done = bool(cat and cat in booked)
        if done:
            status = "done"
        elif days_until is None:
            status = "unknown"
        elif days_until < 0:
            status = "overdue"
        elif days_until <= 30:
            status = "due_now"
        else:
            status = "upcoming"
        tasks.append({
            "name": name,
            "offset_days": offset,
            "due": due.isoformat() if due else None,
            "days_until": days_until,
            "status": status,
            "why": why,
            "vendor": booked[cat][0].name if cat and cat in booked else None,
        })

    days_to_wedding = (wedding_date - today).days if wedding_date else None
    overdue = [t for t in tasks if t["status"] == "overdue"]
    due_now = [t for t in tasks if t["status"] == "due_now"]

    essential = ["venue", "catering", "photo"]
    missing_essential = [c for c in essential if c not in booked]

    return {
        "wedding_date": wedding_date.isoformat() if wedding_date else None,
        "today": today.isoformat(),
        "days_to_wedding": days_to_wedding,
        "tasks": tasks,
        "overdue": overdue,
        "due_now": due_now,
        "missing_essential": missing_essential,
        "booked_categories": sorted(booked.keys()),
        "has_date": bool(wedding_date),
    }


# ---------------------------------------------------------------------------
# day of run of show
# ---------------------------------------------------------------------------

VENDOR_ARRIVAL = {
    "catering": ("Catering and bar team arrive", 180),
    "florals": ("Floral installation", 150),
    "photo": ("Photographer arrives", 120),
    "rentals": ("Rental delivery and setup", 105),
    "cake": ("Cake delivery and setup", 90),
    "music": ("DJ or band load in", 75),
    "stationery": ("Welcome sign and seating cards", 60),
    "transportation": ("Shuttle or transport runs start", 30),
}

SETUP_CATEGORIES = ("florals", "photo", "rentals", "cake", "music", "stationery")


def run_of_show(brief, today=None):
    today = today or datetime.date.today()
    event = brief.event
    ceremony = event.get("ceremony_time")
    reception = event.get("reception_start")
    reception_end = event.get("reception_end")
    cocktail_minutes = event.get("cocktail_hours") or 60
    dinner_minutes = event.get("dinner_minutes") or 90
    ceremony_minutes = 30

    entries = []
    for v in brief.vendors:
        cat = vendor_category(v)
        if cat in VENDOR_ARRIVAL:
            label, offset = VENDOR_ARRIVAL[cat]
            if ceremony:
                start = _add_minutes(ceremony, -offset)
                entries.append({"time": start, "label": label, "kind": "vendor", "vendor": v.name,
                                "category": cat, "minutes": offset})

    if ceremony:
        entries.append({"time": _add_minutes(ceremony, -180), "label": "Getting ready begins", "kind": "prep"})
        if event.get("first_look"):
            entries.append({"time": _add_minutes(ceremony, -45), "label": "First look", "kind": "prep"})
        entries.append({"time": ceremony, "label": "Ceremony", "kind": "ceremony", "minutes": ceremony_minutes})
        ceremony_end = _add_minutes(ceremony, ceremony_minutes)
        cocktail_end = _add_minutes(ceremony_end, cocktail_minutes)
        if reception:
            entries.append({"time": cocktail_end, "label": "Cocktail hour ends, guests seated", "kind": "service"})
        else:
            entries.append({"time": cocktail_end, "label": "Cocktail hour ends (no reception time set)", "kind": "service"})
        if reception:
            entries.append({"time": reception, "label": "Dinner service", "kind": "service", "minutes": dinner_minutes})
            dance = _add_minutes(reception, dinner_minutes)
            entries.append({"time": dance, "label": "Dancing and open floor", "kind": "dance"})
        if reception_end:
            entries.append({"time": reception_end, "label": "Last dance and send-off", "kind": "end"})
    entries.sort(key=lambda e: (e["time"] or "99:99"))

    # vendor arrival contention: two vendors in the same 15 minute slot
    contention = []
    vendor_entries = sorted([e for e in entries if e["kind"] == "vendor"], key=lambda e: e["time"] or "")
    for i in range(len(vendor_entries) - 1):
        a, b = vendor_entries[i], vendor_entries[i + 1]
        ta = _hhmm_to_minutes(a["time"])
        tb = _hhmm_to_minutes(b["time"])
        if ta is None or tb is None:
            continue
        if abs(tb - ta) <= 10:
            contention.append({"a": a["label"], "b": b["label"], "time": a["time"]})

    gap = None
    if ceremony and reception:
        gap = (_hhmm_to_minutes(reception) - (_hhmm_to_minutes(ceremony) + ceremony_minutes)) / 60.0

    sun = None
    date_text = event.get("date")
    if date_text:
        try:
            day = datetime.date.fromisoformat(str(date_text)[:10])
        except ValueError:
            day = None
        if day:
            lat = event.get("lat")
            lon = event.get("lon")
            place = (event.get("city") or "").strip()
            if lat is None or lon is None:
                entry = _place_entry(place)
                if entry:
                    lat, lon = entry[0], entry[1]
            offset = event.get("tz_offset")
            if offset is None:
                offset = _offset_for(place, day)
            if lat is not None and lon is not None:
                sun = sun_times(day, float(lat), float(lon), float(offset))
                sun["place"] = event.get("city") or ("%.3f, %.3f" % (lat, lon))

    ceremony_after_sunset = False
    golden_hour_overlap = None
    if sun and sun.get("sunset") and ceremony:
        if _hhmm_to_minutes(ceremony) > _hhmm_to_minutes(sun["sunset"]):
            ceremony_after_sunset = True
        if sun.get("golden_hour_start") and reception:
            gs = _hhmm_to_minutes(sun["golden_hour_start"])
            rs = _hhmm_to_minutes(reception)
            re_ = _hhmm_to_minutes(reception_end) if reception_end else rs + 120
            if gs <= rs <= re_ or gs <= (_hhmm_to_minutes(ceremony) + ceremony_minutes) <= re_:
                golden_hour_overlap = True

    late_setup = []
    for entry in entries:
        if entry.get("kind") == "vendor" and entry.get("category") in SETUP_CATEGORIES \
                and entry.get("minutes", 0) < 60:
            late_setup.append(entry)

    return {
        "entries": entries,
        "late_setup": late_setup,
        "ceremony": ceremony,
        "reception": reception,
        "reception_end": reception_end,
        "ceremony_minutes": ceremony_minutes,
        "cocktail_minutes": cocktail_minutes,
        "dinner_minutes": dinner_minutes,
        "gap_hours": round(gap, 2) if gap is not None else None,
        "contention": contention,
        "sun": sun,
        "ceremony_after_sunset": ceremony_after_sunset,
        "golden_hour_overlap": golden_hour_overlap,
        "has_times": bool(ceremony and reception),
    }


# ---------------------------------------------------------------------------
# seating
# ---------------------------------------------------------------------------

class _Union:
    def __init__(self):
        self.parent = {}

    def add(self, item):
        if item not in self.parent:
            self.parent[item] = item

    def find(self, item):
        self.add(item)
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _index_guests(guests):
    index = {}
    for g in guests:
        key = g.name.strip().lower()
        index.setdefault(key, g)
        first = key.split()[0] if key.split() else key
        index.setdefault(first, g)
    return index


def seating_plan(brief, hc):
    seats_per_table = brief.seats_per_table if hasattr(brief, "seats_per_table") else         (brief.event.get("seats_per_table") or brief.seating.get("table_size") or 10)
    guests = [g for g in brief.guests if g.kind in ("adult", "child")
              and g.status != "declined"]
    index = _index_guests(guests)
    union = _Union()
    for g in guests:
        union.add(g.name)

    def resolve(name):
        key = str(name).strip().lower()
        return index.get(key)

    conflicts = []
    keep_apart_pairs = set()

    for g in guests:
        for other in g.must_sit_with:
            target = resolve(other)
            if target is None:
                conflicts.append({"type": "unknown_must_sit", "guest": g.name, "other": other,
                                  "detail": "%s must sit with %s, who is not on the guest list" % (g.name, other)})
                continue
            union.union(g.name, target.name)
        for other in g.keep_apart:
            target = resolve(other)
            if target is None:
                conflicts.append({"type": "unknown_keep_apart", "guest": g.name, "other": other,
                                  "detail": "%s must be kept apart from %s, who is not on the guest list" % (g.name, other)})
                continue
            keep_apart_pairs.add(frozenset((g.name, target.name)))

    if brief.seating.get("keep_families_together", True):
        groups = defaultdict(list)
        for g in guests:
            if g.group:
                groups[g.group.lower()].append(g.name)
        for group, members in groups.items():
            for other in members[1:]:
                union.union(members[0], other)

    blocks = defaultdict(list)
    for g in guests:
        blocks[union.find(g.name)].append(g)

    block_info = {}
    for root, members in blocks.items():
        plus_ones = sum(1 for m in members if m.plus_one)
        sides = defaultdict(int)
        for m in members:
            sides[m.side] += 1
        block_info[root] = {
            "members": sorted(members, key=lambda m: m.name),
            "seats": len(members) + plus_ones,
            "named": len(members),
            "plus_ones": plus_ones,
            "children": sum(1 for m in members if m.kind == "child"),
            "sides": dict(sides),
            "side": ("bride" if sides.get("bride", 0) > sides.get("groom", 0)
                     else "groom" if sides.get("groom", 0) > sides.get("bride", 0) else "both"),
        }

    ordered = sorted(block_info.values(),
                     key=lambda b: (-b["seats"], -b["children"], b["members"][0].name.lower()))

    total_seats = sum(b["seats"] for b in ordered)
    table_count = int(math.ceil(total_seats / float(seats_per_table))) if total_seats else 0
    tables = [{"id": i + 1, "capacity": seats_per_table, "members": [], "seats_used": 0}
              for i in range(table_count)]

    def table_side_counts(table):
        counts = defaultdict(int)
        for m in table["members"]:
            counts[m.side] += 1
        return counts

    def violations_for(table, members):
        names = set(m.name for m in table["members"]) | set(m.name for m in members)
        count = 0
        for pair in keep_apart_pairs:
            a, b = tuple(pair)
            if a in names and b in names:
                count += 1
        return count

    unplaced = []
    split_blocks = []

    for block in ordered:
        members = block["members"]
        need = block["seats"]
        candidates = [t for t in tables if t["capacity"] - t["seats_used"] >= need]
        best = None
        best_score = None
        for t in candidates:
            counts = table_side_counts(t)
            add = defaultdict(int)
            for m in members:
                add[m.side] += 1
            new_bride = counts.get("bride", 0) + add.get("bride", 0)
            new_groom = counts.get("groom", 0) + add.get("groom", 0)
            imbalance = abs(new_bride - new_groom)
            waste = t["capacity"] - t["seats_used"] - need
            score = violations_for(t, members) * 1000 + waste * 10 + imbalance * 5 + t["id"]
            if best_score is None or score < best_score:
                best, best_score = t, score
        if best is None:
            roomy = sorted(tables, key=lambda t: (-(t["capacity"] - t["seats_used"]), t["id"]))
            if roomy and (roomy[0]["capacity"] - roomy[0]["seats_used"]) > 0:
                target = roomy[0]
                fitted = []
                for m in members:
                    if target["capacity"] - target["seats_used"] >= (1 + (1 if m.plus_one else 0)):
                        target["members"].append(m)
                        target["seats_used"] += 1 + (1 if m.plus_one else 0)
                        fitted.append(m.name)
                    else:
                        unplaced.append(m)
                split_blocks.append({
                    "members": [m.name for m in members],
                    "seated": fitted,
                    "unseated": [m.name for m in members if m.name not in fitted],
                    "reason": "The group needs %d seats but a table holds %d"
                              % (block["seats"], seats_per_table),
                })
            else:
                unplaced.extend(members)
            continue
        for m in members:
            best["members"].append(m)
            best["seats_used"] += 1 + (1 if m.plus_one else 0)

    # repair pass for keep-apart violations
    def current_violations():
        out = []
        for t in tables:
            names = [m.name for m in t["members"]]
            for pair in keep_apart_pairs:
                a, b = tuple(pair)
                if a in names and b in names:
                    out.append((a, b, t))
        return out

    for _ in range(60):
        viol = current_violations()
        if not viol:
            break
        a, b, table = viol[0]
        moved = False
        for name in (a, b):
            guest = index.get(name.lower())
            if guest is None:
                continue
            root = union.find(guest.name)
            block_members = [m for m in guests if union.find(m.name) == root]
            need = sum(1 + (1 if m.plus_one else 0) for m in block_members)
            for t in tables:
                if t is table:
                    continue
                if t["capacity"] - t["seats_used"] < need:
                    continue
                trial = list(t["members"]) + block_members
                trial_names = set(m.name for m in trial)
                bad = 0
                for pair in keep_apart_pairs:
                    x, y = tuple(pair)
                    if x in trial_names and y in trial_names:
                        bad += 1
                if bad:
                    continue
                table["members"] = [m for m in table["members"] if m not in block_members]
                table["seats_used"] -= need
                t["members"] = trial
                t["seats_used"] += need
                moved = True
                break
            if moved:
                break
        if not moved:
            break

    final_violations = current_violations()
    for a, b, table in final_violations:
        conflicts.append({
            "type": "keep_apart",
            "guest": a, "other": b,
            "detail": "%s and %s are still seated together at table %d"
                      % (a, b, table["id"]),
        })

    for block in split_blocks:
        conflicts.append({
            "type": "split_group",
            "guest": ", ".join(block["unseated"]),
            "other": "",
            "detail": "%s could not be seated together: %s"
                      % (", ".join(block["members"]), block["reason"]),
        })

    child_alone = []
    single_side = []
    for t in tables:
        adults = [m for m in t["members"] if m.kind == "adult"]
        kids = [m for m in t["members"] if m.kind == "child"]
        if kids and not adults:
            child_alone.append({"table": t["id"], "children": [m.name for m in kids]})
        counts = table_side_counts(t)
        if t["members"] and counts.get("bride", 0) == 0 and counts.get("groom", 0) > 0:
            single_side.append({"table": t["id"], "side": "groom",
                                "members": [m.name for m in t["members"]]})
        elif t["members"] and counts.get("groom", 0) == 0 and counts.get("bride", 0) > 0:
            single_side.append({"table": t["id"], "side": "bride",
                                "members": [m.name for m in t["members"]]})
        elif t["members"] and counts.get("both", 0) == len(t["members"]):
            single_side.append({"table": t["id"], "side": "both",
                                "members": [m.name for m in t["members"]]})

    for entry in child_alone:
        conflicts.append({
            "type": "child_alone",
            "guest": ", ".join(entry["children"]),
            "other": "",
            "detail": "Table %d has children with no adult on the table" % entry["table"],
        })

    seats_used = sum(t["seats_used"] for t in tables)
    capacity_total = sum(t["capacity"] for t in tables)
    mixed_tables = 0
    for t in tables:
        counts = table_side_counts(t)
        if counts.get("bride", 0) and counts.get("groom", 0):
            mixed_tables += 1
    filled = len([t for t in tables if t["members"]])

    table_out = []
    for t in tables:
        meals = defaultdict(int)
        for m in t["members"]:
            if m.meal:
                meals[m.meal] += 1
            elif m.kind == "child":
                meals["kid meal"] += 1
        table_out.append({
            "id": t["id"],
            "capacity": t["capacity"],
            "seats_used": t["seats_used"],
            "seats_free": t["capacity"] - t["seats_used"],
            "members": [{
                "name": m.name, "side": m.side, "group": m.group, "kind": m.kind,
                "meal": m.meal, "plus_one": m.plus_one, "needs": m.needs,
                "status": m.status,
            } for m in sorted(t["members"], key=lambda m: m.name.lower())],
            "meals": dict(meals),
        })

    pending_seated = [m.name for t in tables for m in t["members"] if m.status == "pending"]

    return {
        "tables": table_out,
        "table_count": len(tables),
        "seats_per_table": seats_per_table,
        "seats_used": seats_used,
        "capacity": capacity_total,
        "waste_seats": capacity_total - seats_used,
        "waste_pct": round((capacity_total - seats_used) / float(capacity_total) * 100, 1) if capacity_total else 0.0,
        "mixed_tables": mixed_tables,
        "filled_tables": filled,
        "conflicts": conflicts,
        "unplaced": [m.name for m in unplaced],
        "unplaced_count": len(unplaced),
        "pending_seated": pending_seated,
        "child_alone": child_alone,
        "single_side_tables": single_side,
        "keep_apart_pairs": len(keep_apart_pairs),
        "seated_count": seats_used,
    }
