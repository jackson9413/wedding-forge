# wedding-forge

A local-first **wedding planning workbench**. Paste the plan you already have - guest list,
budget lines, vendor bookings, ceremony and reception times - and get the numbers nobody
tells you about: what the catering line really costs once service charge, gratuity and tax
are added, whether the guest list fits the venue, which tables the kids end up on, which
tasks are already overdue, and what to fix first.

No API keys. No network calls. No LLM. Everything runs on your machine.

![wedding-forge screenshot](docs/screenshot.png)

## Why it matters

A wedding plan is a spreadsheet with a deadline and about a hundred ways to be quietly wrong.
The guest list says 80 people, the venue seats 75, the caterer quote is per adult but a third
of the list are children, the ceremony starts at 4pm in February, and the photographer was
never booked. Each of those is one line in a spreadsheet and none of them announce themselves.

wedding-forge turns the plan into a **0-100 readiness score with named structural caps**, so a
plan cannot score well by skipping the hard parts. Every finding carries the evidence that
triggered it, why it matters, and a concrete fix. The fix plan tells you what each step buys
back, in points, in order.

## What it computes

**Budget**
- Every budget line priced, with the usual share of a wedding budget (venue, catering, attire,
  florals, photo, music, stationery, cake, rentals, decor, transportation, favours,
  contingency, honeymoon) so a category that is double the norm is visible.
- Catering maths done properly: per-person price x the meals you will actually serve, plus
  service charge, plus gratuity, plus tax. A caterer quote of 85 a head is not 85 a head.
- Cost per guest, contingency share, and the variance against your stated total.
- A cut plan that names where the money comes from if you are over.

**Guests and seating**
- Headcount that understands named guests, plus ones, children, RSVPs and dietary needs.
- A real seating pass: families kept together, people who must sit together, people who must
  be kept apart. The engine tries to move people to satisfy the rules and reports what it
  could not fix, including children seated with no adult at the table.
- Venue capacity checked against the expected headcount, tables needed at your table size,
  empty seats, and mixed tables.

**Timeline**
- Dated tasks read against today, so overdue work is actually marked overdue.
- Vendor bookings read for who is still only an inquiry.
- Missing essentials for the date you have.

**The day of**
- A run of show built from your ceremony and reception times: arrivals, portraits, ceremony,
  cocktail hour, dinner, dancing, and the gap between the ceremony and the reception.
- Sunrise and sunset for your date and coordinates, computed locally with NOAA solar position
  maths, so a 4pm ceremony in June is flagged as starting after the light is gone and the
  golden hour is checked against the portrait window.

**The scorecard**
Five axes - budget integrity, guests and seating, timeline readiness, vendor readiness and
day of logistics - scored out of 100, plus named structural caps. A plan with no budget cannot
score well on budget. A plan with no date cannot score well on the timeline. One critical
finding caps the whole review.

Six review profiles re-weight the axes: general, budget audit, guest focused, timeline sprint,
vendor review and day of ops.

## Quick start

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python3 app.py

Then open <http://127.0.0.1:5055>.

The UI has six built-in samples, including a clean garden wedding (the control case that
scores 100), a spreadsheet with no headings, a plan that is over budget on catering, a seating
chart with conflicts, a plan with no time left, and a winter indoor wedding. You can also
deep link a sample with /?sample=messy_export.

## The brief

Nothing is required. Lines are key: value pairs, tables are pipe separated, and square
brackets start a section.

    [Event]
    date: 2027-05-14
    venue: Riverside Barn
    city: St Louis
    capacity: 120
    ceremony time: 4:00 PM
    reception start: 6:00 PM
    reception end: 11:00 PM
    seats per table: 10
    budget total: 28000
    lat: 38.62
    lon: -90.20

    [Budget]
    venue: 9000
    catering: 7200
    florals: 1800
    contingency: 2000

    [Catering]
    per_person: 85
    service_charge: 0.20
    gratuity: 0.18
    tax: 0.0875

    [Guests]
    Name | Side | Group | Type | RSVP | Meal | Notes
    Rosa Alvarez | groom | Alvarez | adult | attending |  | wheelchair
    Sofia Alvarez | both | Alvarez | child | attending |  | 
    Omar Haddad | groom | college | adult | undecided |  | plus one

    [Vendors]
    Name | Category | Status | Deposit | Notes
    Riverside Barn | venue | contracted | 4500 | balance due 2027-03-01

    [Seating]
    table_size: 10
    must_sit: Rosa Alvarez, Carmen Alvarez
    keep_apart: Hannah Vogel, Peter Vogel

The parser is forgiving on purpose. Guest columns accept aliases (side or party, group or
family, type or kind, rsvp or status, meal or diet, notes), rows can be pipe, comma or tab
separated, and percentages can be written 0.20 or 20%. A note containing "plus one" adds a
seat. Wheelchair, accessible, near restroom, quiet, no stairs, early exit and elderly are
recognised as seating needs.

## Exports

Markdown report, JSON bundle, findings CSV, budget CSV, timeline CSV, seating CSV, fix plan
CSV, and an iCalendar of every dated task with a week of lead time on each one.

## Command line

    python3 cli.py --sample garden_wedding --format md
    python3 cli.py --brief plan.txt --format json
    python3 cli.py --stdin --format csv
    python3 cli.py --list-samples
    python3 cli.py --serve

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/health | liveness |
| GET | /api/samples | list built-in samples |
| GET | /api/samples/&lt;name&gt; | one sample brief |
| POST | /api/review | review a brief, returns the full report |
| POST | /api/save | store a review with a rating |
| GET | /api/runs | list stored reviews |
| GET | /api/runs/&lt;id&gt; | one stored review |
| POST | /api/runs/&lt;id&gt;/rating | rate a stored review 1-5 |
| POST | /api/export/&lt;fmt&gt; | export the report you just reviewed |
| GET | /api/runs/&lt;id&gt;/export/&lt;fmt&gt; | export a stored review |

## Tests

    python3 -m unittest discover -s tests -v

38 tests cover the parser, the headcount and catering arithmetic, the budget, the timeline,
the seating pass and its conflicts, the rules, the scorecard caps and profiles, every export
format, the REST API, and a contract check that every element the front end looks up exists
in the template and every URL the front end calls exists in the API.

## Tech stack

Flask, SQLite (for the saved review log), vanilla JavaScript, no build step, no dependencies
beyond Flask itself. The engine is standard library only: its own brief parser, its own NOAA
solar position maths, its own seating solver.

## Layout

    app.py            Flask API and the single page UI
    cli.py            command line interface
    engine/
      brief.py        forgiving brief parser
      compute.py      headcount, catering, budget, timeline, run of show, seating
      rules.py        the findings
      score.py        axes, structural caps, profiles, fix plan
      exports.py      markdown, JSON, CSV and iCalendar
      db.py           SQLite run log
      samples.py      six built-in sample briefs
    static/           app.js, styles.css
    templates/        index.html
    tests/            the test suite

## Honest limits

- The budget benchmarks are typical US mid-market planning norms, not a quote from a venue.
  They are there to make an outlier visible, not to replace three real quotes.
- There is no vendor directory, no contract review and no availability checking. Vendor rows
  are read for status and deposits only.
- Seating is a deterministic pass, not an optimiser. It resolves families, must-sit and
  keep-apart rules in a fixed order and reports what it could not satisfy.
- Sunrise and sunset need a latitude and longitude in the brief. Without them the light
  checks are skipped rather than guessed.
