"""Command line interface for wedding-forge.

    python3 cli.py --brief plan.txt --format md
    python3 cli.py --sample garden_wedding --format json
    python3 cli.py --stdin --format csv
    python3 cli.py --serve
    python3 cli.py --list-samples
"""
from __future__ import annotations

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import exports, samples  # noqa: E402
from engine.review import review_brief  # noqa: E402
from engine.score import PROFILES  # noqa: E402


def _summary(report):
    score = report["score"]
    hc = report["headcount"]
    lines = []
    lines.append("wedding-forge review")
    lines.append("score %s/100 (%s)" % (score["overall"], score["verdict_label"]))
    for axis, data in score["axes"].items():
        lines.append("  %-22s %s" % (data["label"], data["score"]))
    lines.append("expected guests %d, tables %d" % (hc["expected"], hc["tables_needed"]))
    if report["budget"]["total_budget"]:
        budget = report["budget"]
        variance = budget["variance"] or 0
        if variance > 0:
            gap = "over by " + exports._money(variance)
        elif variance < 0:
            gap = "under by " + exports._money(-variance)
        else:
            gap = "exactly on budget"
        lines.append("budget %s total, %s planned, %s" % (
            exports._money(budget["total_budget"]),
            exports._money(budget["planned"]),
            gap))
    counts = score["counts"]
    lines.append("findings: %d critical, %d high, %d medium, %d low, %d notes" % (
        counts["critical"], counts["high"], counts["medium"], counts["low"], counts["note"]))
    for finding in report["findings"][:8]:
        lines.append("  [%-8s] %s" % (finding["severity"], finding["title"]))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="wedding-forge",
        description="Review a wedding plan: budget, guests, seating, timeline and the day of.")
    parser.add_argument("--brief", help="path to a brief file")
    parser.add_argument("--sample", help="use a built-in sample brief")
    parser.add_argument("--stdin", action="store_true", help="read the brief from standard input")
    parser.add_argument("--format", default="md",
                        help="md, json, csv, budget-csv, timeline-csv, seating-csv, plan-csv, ics")
    parser.add_argument("--profile", default="general",
                        help="scoring profile: " + ", ".join(sorted(PROFILES.keys())))
    parser.add_argument("--today", help="treat this YYYY-MM-DD as today")
    parser.add_argument("--out", help="write the output to this file instead of stdout")
    parser.add_argument("--list-samples", action="store_true", help="list the built-in samples")
    parser.add_argument("--serve", action="store_true", help="run the web app")
    parser.add_argument("--port", default="5055", help="port for --serve")
    args = parser.parse_args(argv)

    if args.list_samples:
        for name in samples.sample_names():
            meta = samples.SAMPLES[name]
            print("%-22s %s" % (name, meta["title"]))
            print("%-22s %s" % ("", meta["summary"]))
        return 0

    if args.serve:
        from app import app
        app.run(host="127.0.0.1", port=int(args.port), debug=False)
        return 0

    if args.sample:
        try:
            text = samples.get_sample(args.sample)
        except KeyError:
            print("unknown sample: %s" % args.sample, file=sys.stderr)
            return 2
    elif args.stdin:
        text = sys.stdin.read()
    elif args.brief:
        with open(args.brief, "r", encoding="utf-8") as handle:
            text = handle.read()
    else:
        text = samples.get_sample("garden_wedding")

    today = None
    if args.today:
        try:
            today = datetime.date.fromisoformat(args.today)
        except ValueError:
            print("--today must be YYYY-MM-DD", file=sys.stderr)
            return 2

    report = review_brief(text, today=today, profile=args.profile)

    if args.format == "summary":
        body = _summary(report)
    else:
        try:
            _filename, _mimetype, body = exports.export(report, args.format)
        except KeyError:
            print("unknown format: %s" % args.format, file=sys.stderr)
            return 2

    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(body)
        print("wrote %s" % args.out)
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
