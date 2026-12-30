"""Forgiving brief parser for the wedding planning workbench.

The brief is a plain text file with optional [Section] headers.  Inside a
section, lines are either "key: value" pairs or pipe / comma separated rows.
Nothing is required: a brief with no headers at all still parses.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

SECTION_RE = re.compile(r"^\s*\[\s*([^\]]+?)\s*\]\s*$")

GUTTER_ALIASES = {
    "name": "name", "guest": "name", "guest name": "name", "attendee": "name",
    "side": "side", "party": "side", "bride groom": "side", "affiliation": "side",
    "group": "group", "family": "group", "family group": "group", "party group": "group",
    "type": "kind", "kind": "kind", "guest type": "kind", "category": "kind",
    "status": "status", "rsvp": "status", "attending": "status", "response": "status",
    "meal": "meal", "diet": "meal", "dietary": "meal", "food": "meal", "entree": "meal",
    "notes": "notes", "note": "notes", "comments": "notes", "comment": "notes",
    "plus one": "plus_one", "plusone": "plus_one", "plus one guest": "plus_one",
}

VENDOR_ALIASES = {
    "name": "name", "vendor": "name", "vendor name": "name", "company": "name",
    "category": "category", "type": "category", "service": "category", "kind": "category",
    "status": "status", "contracted": "status", "stage": "status", "state": "status",
    "deposit": "deposit", "deposit paid": "deposit_paid", "paid": "deposit_paid",
    "balance": "balance", "balance due": "balance", "due": "balance", "balance_due": "balance",
    "notes": "notes", "note": "notes", "contact": "notes",
}

BUDGET_CATEGORIES = [
    "venue", "catering", "attire", "florals", "photo", "music", "stationery",
    "cake", "rentals", "decor", "transportation", "favors", "contingency",
    "honeymoon", "misc",
]

EVENT_KEYS = {
    "date": "date", "wedding date": "date", "day": "date", "when": "date",
    "venue": "venue", "location": "venue", "place": "venue",
    "city": "city", "where": "city",
    "capacity": "capacity", "venue capacity": "capacity", "seats": "capacity",
    "ceremony time": "ceremony_time", "ceremony": "ceremony_time", "ceremony_start": "ceremony_time",
    "reception start": "reception_start", "reception": "reception_start", "reception_start": "reception_start",
    "reception end": "reception_end", "reception_end": "reception_end", "end": "reception_end",
    "seats per table": "seats_per_table", "table size": "seats_per_table",
    "seats_per_table": "seats_per_table", "table_size": "seats_per_table",
    "target guests": "target_guests", "guest target": "target_guests", "guests": "target_guests",
    "style": "style", "theme": "style",
    "first look": "first_look", "first_look": "first_look",
    "cocktail hours": "cocktail_hours", "cocktail": "cocktail_hours",
    "dinner minutes": "dinner_minutes", "dinner_minutes": "dinner_minutes",
    "budget": "budget_total", "total budget": "budget_total", "budget total": "budget_total",
    "budget_total": "budget_total", "total": "budget_total",
    "lat": "lat", "latitude": "lat",
    "lon": "lon", "long": "lon", "longitude": "lon",
}

NEEDS_TOKENS = {
    "wheelchair": "wheelchair",
    "accessible": "accessible",
    "accessible table": "accessible",
    "near restroom": "near_restroom",
    "near restroom": "near_restroom",
    "close to restroom": "near_restroom",
    "near bathroom": "near_restroom",
    "quiet": "quiet",
    "no stairs": "no_stairs",
    "early exit": "early_exit",
    "keep close": "close_to_family",
    "elderly": "mobility",
    "mobility": "mobility",
}

DIET_TOKENS = ["vegetarian", "vegan", "gluten free", "gluten-free", "kosher", "halal",
               "nut allergy", "nut-free", "dairy free", "dairy-free", "pescatarian",
               "shellfish", "diabetic", "low sodium", "low-sodium"]

SIDE_ALIASES = {
    "bride": "bride", "groom": "groom", "both": "both", "shared": "both",
    "couple": "both", "other": "both", "neutral": "both",
}


def norm_key(k: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(k).strip().lower()).strip("_")


def norm_header(k: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", str(k).strip().lower()).strip()


def split_row(line: str):
    if "|" in line:
        return [c.strip() for c in line.split("|")]
    if "," in line and line.count(",") >= 2:
        parts = [c.strip() for c in line.split(",")]
        return parts
    if "\t" in line:
        return [c.strip() for c in line.split("\t")]
    return [line.strip()]


def _num(value):
    if value is None:
        return None
    text = str(value).strip().lower().replace(",", "").replace("$", "")
    if not text:
        return None
    if text.endswith("%"):
        try:
            return float(text[:-1]) / 100.0
        except ValueError:
            return None
    try:
        return float(text)
    except ValueError:
        return None


def _first_number(value):
    if value is None:
        return None
    text = str(value).replace(",", "").replace("$", "")
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def _date(value):
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%b %d, %Y",
                "%d %B %Y", "%d %b %Y", "%Y/%m/%d"):
        try:
            import datetime
            return datetime.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


@dataclass
class Guest:
    name: str
    side: str = "both"
    group: str = ""
    kind: str = "adult"
    status: str = "invited"
    meal: str = ""
    notes: str = ""
    plus_one: bool = False
    needs: list = field(default_factory=list)
    must_sit_with: list = field(default_factory=list)
    keep_apart: list = field(default_factory=list)


@dataclass
class Vendor:
    name: str
    category: str = ""
    status: str = "unknown"
    deposit: float = None
    deposit_paid: bool = False
    balance: float = None
    balance_due: str = ""
    notes: str = ""


@dataclass
class Brief:
    event: dict = field(default_factory=dict)
    guests: list = field(default_factory=list)
    vendors: list = field(default_factory=list)
    budget: dict = field(default_factory=dict)
    catering: dict = field(default_factory=dict)
    seating: dict = field(default_factory=dict)
    notes: str = ""
    raw: str = ""
    warnings: list = field(default_factory=list)

    def to_dict(self):
        return {
            "event": dict(self.event),
            "guests": [asdict(g) for g in self.guests],
            "vendors": [asdict(v) for v in self.vendors],
            "budget": dict(self.budget),
            "catering": dict(self.catering),
            "seating": dict(self.seating),
            "notes": self.notes,
            "warnings": list(self.warnings),
        }


def _apply_event(brief, key, value):
    cat = norm_key(key)
    if cat in BUDGET_CATEGORIES and _num(value) is not None:
        _apply_budget_line(brief, key, value)
        return
    canon = EVENT_KEYS.get(str(key).strip().lower())
    if canon == "budget_total":
        brief.budget["total"] = _num(value)
        return
    if canon == "date":
        parsed = _date(value)
        brief.event["date"] = parsed.isoformat() if parsed else str(value)
        if parsed is None:
            brief.warnings.append("Could not read the wedding date: " + str(value))
        return
    if canon in ("budget_total",):
        brief.budget["total"] = _num(value)
        return
    if canon in ("ceremony_time", "reception_start", "reception_end"):
        brief.event[canon] = _parse_time(value)
        return
    if canon in ("capacity", "target_guests"):
        brief.event[canon] = int(_num(value) or 0)
        return
    if canon in ("seats_per_table", "cocktail_hours", "dinner_minutes"):
        brief.event[canon] = int(_num(value) or 0)
        return
    if canon in ("lat", "lon"):
        brief.event[canon] = _num(value)
        return
    if canon == "first_look":
        low = str(value).strip().lower()
        brief.event["first_look"] = low in ("yes", "y", "true", "1", "x")
        return
    if canon is None:
        brief.event.setdefault("misc", {})[norm_key(key)] = str(value).strip()
        return
    brief.event[canon] = str(value).strip()


def _parse_time(value):
    text = str(value).strip().lower()
    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", text)
    if not m:
        return text or None
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    mer = m.group(3)
    if mer == "pm" and hour < 12:
        hour += 12
    if mer == "am" and hour == 12:
        hour = 0
    if not mer and hour <= 7:
        hour += 12
    return "%02d:%02d" % (hour % 24, minute % 60)


def _apply_budget_line(brief, key, value):
    cat = norm_key(key)
    num = _num(value)
    if cat in ("total", "budget", "budget_total", "total_budget"):
        brief.budget["total"] = num
        return
    if cat in ("notes", "note"):
        return
    if num is None:
        brief.warnings.append("Could not read the budget line " + str(key) + ": " + str(value))
        return
    if cat in BUDGET_CATEGORIES:
        brief.budget[cat] = num
        brief.budget.setdefault("_order", []).append(cat)
    else:
        brief.budget.setdefault("other", {})[cat] = num
        brief.warnings.append("Unrecognised budget category kept as other: " + cat)


def _apply_catering_line(brief, key, value):
    cat = norm_key(key)
    if cat in ("per_person", "per person", "pp", "price"):
        brief.catering["per_person"] = _num(value)
    elif cat in ("kid_per_person", "kid price", "child price"):
        brief.catering["kid_per_person"] = _num(value)
    elif cat in ("service_charge", "service charge"):
        brief.catering["service_charge"] = _num(value)
    elif cat in ("gratuity", "gratuity_percent", "tip"):
        brief.catering["gratuity"] = _num(value)
    elif cat in ("tax", "sales_tax", "tax_rate"):
        brief.catering["tax"] = _num(value)
    elif cat in ("includes_service", "includes service charge", "includes_tip"):
        brief.catering["includes_service"] = str(value).strip().lower() in ("yes", "y", "true", "1")
    elif cat in ("notes", "note"):
        brief.catering["notes"] = str(value).strip()
    else:
        brief.catering.setdefault("other", {})[cat] = _num(value)


def _apply_seating_line(brief, key, value):
    cat = norm_key(key)
    if cat in ("table_size", "seats_per_table", "table size"):
        brief.seating["table_size"] = int(_num(value) or 0)
    elif cat in ("keep_families_together", "families together"):
        brief.seating["keep_families_together"] = str(value).strip().lower() in ("yes", "y", "true", "1")
    elif cat in ("must_sit", "mustsit", "must_sit_with", "must sit together"):
        brief.seating.setdefault("must_sit", []).append(
            [p.strip() for p in str(value).split(",") if p.strip()])
    elif cat in ("keep_apart", "keepapart", "apart"):
        brief.seating.setdefault("keep_apart", []).append(
            [p.strip() for p in str(value).split(",") if p.strip()])
    elif cat in ("notes", "note"):
        brief.seating["notes"] = str(value).strip()
    else:
        brief.warnings.append("Unrecognised seating key: " + str(key))


def _parse_guest_notes(guest):
    raw = (guest.notes or "").lower()
    for token, need in NEEDS_TOKENS.items():
        if token in raw and need not in guest.needs:
            guest.needs.append(need)
    if "plus one" in raw or "plus-one" in raw or "+1" in raw:
        guest.plus_one = True
    for token in DIET_TOKENS:
        if token in raw and not guest.meal:
            guest.meal = token.replace("-", " ")
    m = re.search(r"must\s*sit(?:\s*with)?[:\s]+([a-z0-9 .'\-]+)", raw)
    if m:
        for part in re.split(r"[,;]| and ", m.group(1)):
            part = part.strip()
            if part:
                guest.must_sit_with.append(part)
    m = re.search(r"(?:keep|not)\s*with[:\s]+([a-z0-9 .'\-]+)", raw)
    if m:
        for part in re.split(r"[,;]| and ", m.group(1)):
            part = part.strip()
            if part:
                guest.keep_apart.append(part)


def _detect_mapping(rows, aliases):
    for line in rows:
        cells = split_row(line)
        header = [norm_header(c) for c in cells]
        if "name" in header and any(h in aliases for h in header if h != "name"):
            mapping = {}
            for idx, cell in enumerate(cells):
                h = norm_header(cell)
                if h in aliases:
                    mapping[aliases[h]] = idx
            return mapping
    return None


GUTTER_DEFAULT = {"name": 0, "side": 1, "group": 2, "kind": 3, "status": 4, "meal": 5, "notes": 6}
VENDOR_DEFAULT = {"name": 0, "category": 1, "status": 2, "deposit": 3, "balance": 4, "notes": 5}

GUEST_HEADER_NAMES = ("name", "guest name", "attendee name", "attendee", "guest")
VENDOR_HEADER_NAMES = ("vendor name", "vendor", "supplier name", "company", "business")


def _row_kind(cells):
    """Is this row a header row, and if so for which table?"""
    if not cells:
        return None
    first = norm_header(cells[0])
    if first in VENDOR_HEADER_NAMES:
        return "vendor"
    if first in GUEST_HEADER_NAMES:
        return "guest"
    return None


def _mapping_from_header(cells, aliases):
    mapping = {}
    for idx, cell in enumerate(cells):
        head = norm_header(cell)
        if head in aliases:
            mapping[aliases[head]] = idx
    return mapping


def _guest_row(brief, cells, mapping):
    header = [norm_header(c) for c in cells]
    if "name" in header and any(h in GUTTER_ALIASES for h in header if h != "name"):
        return None
    mapping = dict(mapping or GUTTER_DEFAULT)
    if "name" not in mapping:
        mapping["name"] = 0

    def val(key):
        idx = mapping.get(key)
        if idx is None or idx >= len(cells):
            return ""
        return cells[idx].strip()

    name = val("name")
    if not name:
        return None
    guest = Guest(name=name)
    side = val("side").lower()
    if side in SIDE_ALIASES:
        guest.side = SIDE_ALIASES[side]
    elif "bride" in side:
        guest.side = "bride"
    elif "groom" in side:
        guest.side = "groom"
    guest.group = val("group")
    kind = val("kind").lower()
    if kind in ("child", "kid", "toddler", "infant", "baby"):
        guest.kind = "child"
    elif kind in ("vendor", "planner", "staff", "crew"):
        guest.kind = "vendor"
    status = val("status").lower()
    if status.startswith("att") or status == "yes" or status == "y":
        guest.status = "attending"
    elif status.startswith("declin") or status == "no" or status == "n":
        guest.status = "declined"
    elif status.startswith("pend") or status.startswith("maybe"):
        guest.status = "pending"
    elif status:
        guest.status = status
    guest.meal = val("meal")
    guest.notes = val("notes")
    _parse_guest_notes(guest)
    brief.guests.append(guest)
    return guest


def _vendor_row(brief, cells, mapping):
    header = [norm_header(c) for c in cells]
    if "name" in header and any(h in VENDOR_ALIASES for h in header if h != "name"):
        return None
    mapping = dict(mapping or VENDOR_DEFAULT)
    if "name" not in mapping:
        mapping["name"] = 0

    def val(key):
        idx = mapping.get(key)
        if idx is None or idx >= len(cells):
            return ""
        return cells[idx].strip()

    name = val("name")
    if not name:
        return None
    vendor = Vendor(name=name)
    vendor.category = norm_key(val("category")) or norm_key(val("type"))
    status = val("status").lower()
    if status:
        if status.startswith("book") or status in ("yes", "y", "signed", "contracted"):
            vendor.status = "booked"
        elif status.startswith("quote") or status.startswith("prop"):
            vendor.status = "quoted"
        elif status.startswith("inquir") or status.startswith("shop") or status.startswith("contact"):
            vendor.status = "inquiry"
        elif status.startswith("paid") or status.startswith("complete"):
            vendor.status = "booked"
        else:
            vendor.status = status
    deposit_text = val("deposit")
    if deposit_text:
        low = deposit_text.lower()
        if "paid" in low or low in ("yes", "y", "true", "1"):
            vendor.deposit_paid = True
        amount = _first_number(deposit_text)
        if amount is not None:
            vendor.deposit = amount
        elif low in ("yes", "y", "true", "1"):
            vendor.deposit = 0.0
    if val("deposit_paid"):
        low = val("deposit_paid").lower()
        vendor.deposit_paid = low in ("yes", "y", "true", "paid", "1")
        if vendor.deposit is None:
            vendor.deposit = 0.0
    balance_text = val("balance")
    if balance_text:
        num = _num(balance_text)
        if num is not None:
            vendor.balance = num
        else:
            vendor.balance_due = balance_text
    notes = val("notes")
    vendor.notes = notes
    if "balance due" in notes.lower() or "due " in notes.lower():
        vendor.balance_due = notes
    brief.vendors.append(vendor)
    return vendor


def parse_brief(text: str) -> Brief:
    raw = text or ""
    brief = Brief(raw=raw)
    section = None
    rows = []
    for raw_line in raw.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("//"):
            continue
        m = SECTION_RE.match(stripped)
        if m:
            section = norm_key(m.group(1))
            continue
        rows.append((section, stripped))

    guest_rows = []
    vendor_rows = []
    guest_map = None
    vendor_map = None
    current_kind = None
    for sec, line in rows:
        low = sec or ""
        kind = None
        if "guest" in low or "attend" in low:
            kind = "guest"
        elif "vendor" in low or "supplier" in low or "contractor" in low:
            kind = "vendor"
        if kind is None:
            looks_like_row = ("|" in line and line.count("|") >= 1) or \
                             ("," in line and line.count(",") >= 2)
            if looks_like_row and sec not in ("budget", "catering", "notes", "seating"):
                cells = split_row(line)
                header_kind = _row_kind(cells)
                if header_kind:
                    current_kind = header_kind
                    if header_kind == "guest":
                        guest_map = _mapping_from_header(cells, GUTTER_ALIASES)
                    else:
                        vendor_map = _mapping_from_header(cells, VENDOR_ALIASES)
                    continue
                if current_kind:
                    kind = current_kind
                elif len(cells) >= 3 and not re.match(r"^\s*[a-z ]+\s*[:=]", line):
                    kind = "guest"
        if kind == "guest":
            guest_rows.append(line)
            continue
        if kind == "vendor":
            vendor_rows.append(line)
            continue
        if True:
            if ":" in line or "=" in line:
                if ":" in line:
                    key, value = line.split(":", 1)
                else:
                    key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                target = sec or "event"
                if target == "budget":
                    _apply_budget_line(brief, key, value)
                elif target in ("catering", "food", "bar"):
                    _apply_catering_line(brief, key, value)
                elif target in ("seating", "tables", "layout"):
                    _apply_seating_line(brief, key, value)
                elif target in ("notes", "note"):
                    brief.notes += (key + ": " + value + "\n")
                else:
                    _apply_event(brief, key, value)
            else:
                brief.notes += line + "\n"

    if guest_map is None:
        guest_map = _detect_mapping(guest_rows, GUTTER_ALIASES)
    if vendor_map is None:
        vendor_map = _detect_mapping(vendor_rows, VENDOR_ALIASES)
    for line in guest_rows:
        _guest_row(brief, split_row(line), guest_map)
    for line in vendor_rows:
        _vendor_row(brief, split_row(line), vendor_map)

    brief.seating.setdefault("keep_families_together", True)
    brief.event.setdefault("seats_per_table", brief.seating.get("table_size") or 10)
    brief.seating.setdefault("table_size", brief.event.get("seats_per_table") or 10)

    for group in brief.seating.get("must_sit", []):
        for guest in brief.guests:
            if guest.name.lower() in [g.lower() for g in group]:
                for other in group:
                    if other.lower() != guest.name.lower():
                        guest.must_sit_with.append(other)
    for group in brief.seating.get("keep_apart", []):
        for guest in brief.guests:
            if guest.name.lower() in [g.lower() for g in group]:
                for other in group:
                    if other.lower() != guest.name.lower():
                        guest.keep_apart.append(other)

    if brief.budget.get("total") is None and brief.event.get("budget_total"):
        brief.budget["total"] = brief.event["budget_total"]
    return brief
