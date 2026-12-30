"""Six built-in sample briefs, generated relative to today so they never go stale."""
from __future__ import annotations

import datetime


def _d(offset):
    return (datetime.date.today() + datetime.timedelta(days=offset)).isoformat()


def _rows(guests, header=None):
    out = []
    if header:
        out.append(header)
    for row in guests:
        out.append(" | ".join(str(c) if c is not None else "" for c in row))
    return out


GUEST_HEADER = "Name | Side | Group | Type | RSVP | Meal | Notes"
VENDOR_HEADER = "Name | Category | Status | Deposit | Notes"


def _garden_wedding():
    guests = [
        ("Rosa Alvarez", "groom", "Alvarez", "adult", "attending", "", ""),
        ("Miguel Alvarez", "groom", "Alvarez", "adult", "attending", "", ""),
        ("Carmen Alvarez", "groom", "Alvarez", "adult", "attending", "", "wheelchair"),
        ("Diego Alvarez", "bride", "Alvarez", "adult", "attending", "", ""),
        ("Sofia Alvarez", "both", "Alvarez", "child", "attending", "", ""),
        ("Mateo Alvarez", "groom", "Alvarez", "child", "attending", "", ""),
        ("Ana Alvarez", "both", "Alvarez", "adult", "attending", "vegetarian", ""),
        ("Luis Alvarez", "groom", "Alvarez", "adult", "attending", "", ""),
        ("Elena Alvarez", "both", "Alvarez", "adult", "attending", "", "plus one"),
        ("Linh Nguyen", "bride", "Nguyen", "adult", "attending", "", ""),
        ("Bao Nguyen", "groom", "Nguyen", "adult", "attending", "", ""),
        ("Mai Nguyen", "both", "Nguyen", "adult", "attending", "", "plus one"),
        ("Huy Nguyen", "bride", "Nguyen", "adult", "attending", "", ""),
        ("Trang Nguyen", "bride", "Nguyen", "adult", "attending", "", ""),
        ("Duc Nguyen", "groom", "Nguyen", "adult", "attending", "", ""),
        ("Lan Nguyen", "bride", "Nguyen", "adult", "attending", "gluten free", ""),
        ("Phi Nguyen", "both", "Nguyen", "child", "attending", "", ""),
        ("Anh Nguyen", "bride", "Nguyen", "child", "attending", "", ""),
        ("Wei Chen", "both", "Chen", "adult", "attending", "", ""),
        ("Jing Chen", "both", "Chen", "adult", "attending", "", ""),
        ("Mei Chen", "both", "Chen", "child", "attending", "", ""),
        ("Sam Chen", "both", "Chen", "adult", "attending", "", ""),
        ("Priya Raman", "bride", "college", "adult", "attending", "", ""),
        ("Omar Haddad", "groom", "college", "adult", "attending", "", ""),
        ("Tessa Wright", "groom", "college", "adult", "attending", "", ""),
        ("Jonas Meyer", "both", "college", "adult", "attending", "", ""),
        ("Ana Ruiz", "bride", "college", "adult", "attending", "", ""),
        ("Ben Cole", "groom", "college", "adult", "attending", "", ""),
        ("Hannah Vogel", "both", "", "adult", "declined", "", ""),
        ("Peter Vogel", "both", "", "adult", "declined", "", ""),
    ]
    vendors = [
        ("The Willow Barn", "venue", "booked", "2000 paid", "Balance due %s" % _d(295)),
        ("Fork and Hearth Catering", "catering", "booked", "1500 paid", "Balance due %s" % _d(325)),
        ("Lumen Photo", "photo", "booked", "800 paid", "Balance due %s" % _d(325)),
        ("Wildbloom Florals", "florals", "booked", "400 paid", "Balance due %s" % _d(325)),
        ("Nightjar DJ", "music", "booked", "300 paid", "Balance due %s" % _d(325)),
        ("Sugarhaus Bakery", "cake", "booked", "200 paid", "Balance due %s" % _d(325)),
        ("Table Co Rentals", "rentals", "booked", "300 paid", "Balance due %s" % _d(329)),
        ("Paper Gecko Studio", "stationery", "booked", "150 paid", "Balance due %s" % _d(325)),
    ]
    lines = [
        "[Event]",
        "Date: %s" % _d(330),
        "Venue: The Willow Barn",
        "City: St. Louis, MO",
        "Capacity: 140",
        "Ceremony Time: 4:30 pm",
        "Reception Start: 6:00 pm",
        "Reception End: 11:00 pm",
        "Seats Per Table: 10",
        "Style: Garden party in the barn and the orchard",
        "",
        "[Guests]",
    ] + _rows(guests, GUEST_HEADER) + [
        "",
        "[Vendors]",
    ] + _rows(vendors, VENDOR_HEADER) + [
        "",
        "[Catering]",
        "Per Person: 165",
        "Kid Per Person: 65",
        "Service Charge: 20%",
        "Gratuity: 18%",
        "Tax: 8%",
        "Notes: 1 vegetarian, 1 gluten free, 5 kid meals",
        "",
        "[Budget]",
        "Total: 21000",
        "venue: 4900",
        "catering: 6800",
        "attire: 1500",
        "photo: 1800",
        "florals: 700",
        "music: 1100",
        "stationery: 300",
        "cake: 450",
        "rentals: 600",
        "decor: 800",
        "transportation: 300",
        "favors: 250",
        "contingency: 1200",
        "",
        "[Seating]",
        "Table Size: 10",
    ]
    return "\n".join(lines)


def _over_budget_catering():
    guests = []
    index = 0
    for group, count, side in (("Rivera", 9, "groom"), ("patio", 10, "both"),
                               ("work", 9, "bride")):
        for _ in range(count):
            index += 1
            guests.append(("Guest %02d" % index, side, group, "adult", "attending", "", ""))
    for _ in range(10):
        index += 1
        guests.append(("Guest %02d" % index, "both", "", "adult", "attending", "", ""))
    guests[3] = ("Guest 04", "groom", "Rivera", "adult", "attending", "vegetarian", "")
    guests[8] = ("Guest 09", "groom", "Rivera", "adult", "attending", "", "plus one")
    guests[26] = ("Guest 27", "bride", "work", "adult", "attending", "", "plus one")
    vendors = [
        ("Harbor House", "venue", "booked", "3000 paid", "Balance due %s" % _d(185)),
        ("Salt and Smoke Catering", "catering", "booked", "1000 paid", "Balance due %s" % _d(190)),
        ("Frame Nine Photo", "photo", "booked", "900 paid", "Balance due %s" % _d(190)),
        ("Petals and Pine", "florals", "booked", "500 paid", "Balance due %s" % _d(190)),
        ("Two Tone DJ", "music", "booked", "300 paid", "Balance due %s" % _d(190)),
    ]
    lines = [
        "[Event]",
        "Date: %s" % _d(200),
        "Venue: Harbor House",
        "City: Charleston, SC",
        "Capacity: 90",
        "Ceremony Time: 5:00 pm",
        "Reception Start: 6:30 pm",
        "Reception End: 11:00 pm",
        "Seats Per Table: 10",
        "",
        "[Guests]",
    ] + _rows(guests, GUEST_HEADER) + [
        "",
        "[Vendors]",
    ] + _rows(vendors, VENDOR_HEADER) + [
        "",
        "[Catering]",
        "Per Person: 85",
        "Service Charge: 20%",
        "Gratuity: 18%",
        "Notes: 1 vegetarian",
        "",
        "[Budget]",
        "Total: 30000",
        "venue: 11000",
        "catering: 4200",
        "photo: 4500",
        "florals: 2000",
        "music: 2500",
        "attire: 3500",
        "rentals: 1500",
        "stationery: 600",
        "cake: 900",
        "decor: 1200",
        "favors: 400",
        "transportation: 400",
        "",
        "[Seating]",
        "Table Size: 10",
    ]
    return "\n".join(lines)


def _tight_timeline():
    guests = []
    index = 0
    for group, count, side in (("Kowalski", 8, "bride"), ("neighbours", 8, "both"),
                               ("book club", 8, "groom")):
        for _ in range(count):
            index += 1
            guests.append(("Guest %02d" % index, side, group, "adult", "invited", "", ""))
    for _ in range(16):
        index += 1
        guests.append(("Guest %02d" % index, "both", "", "adult", "invited", "", ""))
    lines = [
        "[Event]",
        "Date: %s" % _d(35),
        "Venue: not booked yet",
        "City: Columbus, OH",
        "Ceremony Time: 4:00 pm",
        "Reception Start: 5:30 pm",
        "Reception End: 11:00 pm",
        "Seats Per Table: 8",
        "",
        "[Guests]",
    ] + _rows(guests, GUEST_HEADER) + [
        "",
        "[Vendors]",
        "Name | Category | Status | Deposit | Notes",
        "Lakeside Hall | venue | inquiry | | Quotes requested",
        "Marigold Kitchen | catering | inquiry | | Quote requested",
        "",
        "[Catering]",
        "Per Person: 70",
        "",
        "[Budget]",
        "Total: 25000",
        "venue: 8000",
        "catering: 8500",
        "photo: 4000",
        "florals: 1500",
        "music: 2000",
        "attire: 2000",
        "contingency: 2500",
        "",
        "[Seating]",
        "Table Size: 8",
    ]
    return "\n".join(lines)


def _seating_conflict():
    guests = []
    for i in range(1, 13):
        guests.append(("Whitfield %02d" % i, "groom", "Whitfield", "adult", "attending", "", ""))
    guests[0] = ("Marcus Whitfield", "groom", "Whitfield", "adult", "attending", "", "")
    guests[1] = ("Deb Whitfield", "groom", "Whitfield", "adult", "attending", "", "")
    guests.append(("Kai Stone", "both", "Stone", "child", "attending", "", ""))
    guests.append(("Nia Stone", "both", "Stone", "child", "attending", "", ""))
    for i in range(1, 13):
        group = "Okafor" if i <= 8 else ("school" if i <= 14 else "neighbours")
        side = "bride" if group == "Okafor" else "both"
        guests.append(("Guest %02d" % i, side, group, "adult", "attending", "", ""))
    guests.append(("Robin Vasquez", "bride", "Okafor", "adult", "attending", "", "plus one"))
    vendors = [
        ("The Old Mill", "venue", "booked", "1500 paid", "Balance due %s" % _d(145)),
        ("Copper Pot Catering", "catering", "booked", "900 paid", "Balance due %s" % _d(148)),
        ("Bright Frame Photo", "photo", "booked", "600 paid", "Balance due %s" % _d(148)),
        ("Fern and Fable", "florals", "booked", "350 paid", "Balance due %s" % _d(148)),
    ]
    lines = [
        "[Event]",
        "Date: %s" % _d(150),
        "Venue: The Old Mill",
        "City: Asheville, NC",
        "Capacity: 60",
        "Ceremony Time: 3:30 pm",
        "Reception Start: 5:00 pm",
        "Reception End: 10:30 pm",
        "Seats Per Table: 10",
        "",
        "[Guests]",
    ] + _rows(guests, GUEST_HEADER) + [
        "",
        "[Vendors]",
    ] + _rows(vendors, VENDOR_HEADER) + [
        "",
        "[Catering]",
        "Per Person: 110",
        "Service Charge: 20%",
        "Gratuity: 18%",
        "Tax: 7%",
        "",
        "[Budget]",
        "Total: 24000",
        "venue: 8000",
        "catering: 7000",
        "photo: 3500",
        "florals: 1500",
        "music: 1800",
        "attire: 1200",
        "contingency: 1000",
        "",
        "[Seating]",
        "Table Size: 10",
        "Keep Apart: Marcus Whitfield, Deb Whitfield",
    ]
    return "\n".join(lines)


def _winter_indoor():
    guests = []
    index = 0
    for group, count, side in (("Lindqvist", 9, "bride"), ("school", 9, "groom"),
                               ("neighbours", 9, "both")):
        for _ in range(count):
            index += 1
            kind = "child" if index in (5, 6, 17) else "adult"
            guests.append(("Guest %02d" % index, side, group, kind, "attending", "", ""))
    guests[8] = ("Guest 09", "bride", "Lindqvist", "adult", "attending", "", "plus one")
    guests[26] = ("Guest 27", "both", "neighbours", "adult", "attending", "", "plus one")
    vendors = [
        ("Grand Hall at the Tremont", "venue", "booked", "2500 paid", "Balance due %s" % _d(18)),
        ("Nordic Table Catering", "catering", "booked", "1200 paid", "Balance due %s" % _d(19)),
        ("Blue Hour Photo", "photo", "booked", "700 paid", "Balance due %s" % _d(19)),
        ("Evergreen Studio", "florals", "booked", "400 paid", "Balance due %s" % _d(19)),
        ("Brass and Strings", "music", "booked", "500 paid", "Balance due %s" % _d(19)),
        ("Snowline Bakery", "cake", "booked", "250 paid", "Balance due %s" % _d(19)),
    ]
    lines = [
        "[Event]",
        "Date: %s" % _d(20),
        "Venue: Grand Hall at the Tremont",
        "City: Chicago, IL",
        "Capacity: 80",
        "Ceremony Time: 5:00 pm",
        "Reception Start: 9:00 pm",
        "Reception End: 11:00 pm",
        "Seats Per Table: 10",
        "Style: Winter evening, indoors",
        "",
        "[Guests]",
    ] + _rows(guests, GUEST_HEADER) + [
        "",
        "[Vendors]",
    ] + _rows(vendors, VENDOR_HEADER) + [
        "",
        "[Catering]",
        "Per Person: 135",
        "Kid Per Person: 55",
        "Service Charge: 22%",
        "Gratuity: 20%",
        "Tax: 11%",
        "",
        "[Budget]",
        "Total: 32000",
        "venue: 11000",
        "catering: 9000",
        "photo: 4000",
        "florals: 1800",
        "music: 2800",
        "attire: 1800",
        "rentals: 900",
        "contingency: 900",
        "",
        "[Seating]",
        "Table Size: 10",
    ]
    return "\n".join(lines)


def _messy_export():
    guests = [
        ("Attendee Name", "Affiliation", "Party", "Type", "RSVP", "Meal", "Comments"),
        ("Tara Whitlock", "groom", "Whitlock", "adult", "yes", "", ""),
        ("Ben Whitlock", "groom", "Whitlock", "adult", "yes", "", ""),
        ("Iris Whitlock", "both", "Whitlock", "child", "yes", "", ""),
        ("Tara Whitlock", "groom", "Whitlock", "adult", "yes", "", "duplicate row from the sheet"),
        ("Omar Dabbagh", "bride", "Dabbagh", "adult", "yes", "halal", ""),
        ("Yara Dabbagh", "both", "Dabbagh", "adult", "maybe", "", "plus one"),
        ("Colm Sweeney", "groom", "sweeney", "adult", "yes", "", ""),
        ("Ruth Sweeney", "groom", "sweeney", "adult", "no", "", ""),
        ("Sasha Rey", "both", "", "adult", "yes", "", "must sit with: Ben"),
        ("Marcus Rey", "both", "", "adult", "yes", "", "keep with: Colm"),
        ("Nina Palau", "bride", "", "adult", "yes", "vegetarian", ""),
        ("Otto Palau", "groom", "", "adult", "yes", "", ""),
        ("Pia Palau", "both", "", "child", "yes", "", ""),
    ]
    vendors = [
        ("Vendor Name", "Category", "Contracted", "Deposit", "Notes"),
        ("Riverside Barn", "venue", "yes", "1200 paid", "balance due in march"),
        ("Spoon and Ladle", "catering", "yes", "800 paid", "balance due in march"),
        ("Marlow Studio", "photo", "inquiry", "", ""),
    ]
    lines = [
        "Date: %s" % _d(120),
        "Venue: Riverside Barn",
        "City: Portland, OR",
        "Ceremony Time: 4:00 pm",
        "Reception Start: 6:00 pm",
        "Table Size: 8",
        "",
    ] + _rows(guests) + [
        "",
    ] + _rows(vendors) + [
        "",
        "Budget Total: 18000",
        "venue: 6000",
        "catering: 5500",
        "photo: 2500",
        "florals: 1200",
        "music: 1500",
        "attire: 1300",
    ]
    return "\n".join(lines)


SAMPLES = {
    "garden_wedding": {
        "title": "Garden wedding in the barn",
        "summary": "Thirty guests, everything booked, a budget with a contingency and a "
                   "ceremony that lands in the golden hour. The control case.",
        "build": _garden_wedding,
    },
    "over_budget_catering": {
        "title": "Over budget with a thin catering line",
        "summary": "The plan is a quarter over the budget, there is no contingency and the "
                   "catering line forgets service charge, gratuity and tax.",
        "build": _over_budget_catering,
    },
    "tight_timeline": {
        "title": "Thirty five days out and nothing booked",
        "summary": "The wedding is in five weeks, the venue and caterer are still inquiries and "
                   "no guest has replied.",
        "build": _tight_timeline,
    },
    "seating_conflict": {
        "title": "A family that will not fit and will not be apart",
        "summary": "Twelve Whitfields for a ten seat table, two of them who must never share a "
                   "table, and two children with no adult at their table.",
        "build": _seating_conflict,
    },
    "winter_indoor": {
        "title": "A winter ceremony after dark",
        "summary": "A five o'clock ceremony in Chicago in the dark, with a three and a half "
                   "hour wait before the reception.",
        "build": _winter_indoor,
    },
    "messy_export": {
        "title": "A spreadsheet export with no headings",
        "summary": "A guest list exported from a spreadsheet with different column names, a "
                   "duplicate row and a seating rule that points at nobody.",
        "build": _messy_export,
    },
}


def sample_names():
    return sorted(SAMPLES.keys())


def get_sample(name):
    if name not in SAMPLES:
        raise KeyError(name)
    return SAMPLES[name]["build"]()
