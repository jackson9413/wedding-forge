"""Flask app: the REST API and the single page UI for wedding-forge."""
from __future__ import annotations

import datetime
import os
import sys

from flask import Flask, jsonify, render_template, request, send_file

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import db, exports, samples  # noqa: E402
from engine.review import review_brief  # noqa: E402
from engine.score import PROFILES  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"),
            template_folder=os.path.join(BASE_DIR, "templates"))


@app.route("/")
def index():
    return render_template("index.html", profiles=sorted(PROFILES.keys()))


@app.route("/api/health")
def health():
    return jsonify({"ok": True, "service": "wedding-forge",
                    "version": "1.0.0", "date": datetime.date.today().isoformat()})


@app.route("/api/samples")
def list_samples():
    out = []
    for name in samples.sample_names():
        meta = samples.SAMPLES[name]
        out.append({"name": name, "title": meta["title"], "summary": meta["summary"]})
    return jsonify({"samples": out})


@app.route("/api/samples/<name>")
def get_sample(name):
    try:
        text = samples.get_sample(name)
    except KeyError:
        return jsonify({"error": "unknown sample"}), 404
    return jsonify({"name": name, "brief": text})


@app.route("/api/review", methods=["POST"])
def review():
    payload = request.get_json(silent=True) or {}
    brief = payload.get("brief") or ""
    profile = payload.get("profile") or "general"
    if profile not in PROFILES:
        profile = "general"
    if not brief.strip():
        return jsonify({"error": "the brief is empty"}), 400
    report = review_brief(brief, profile=profile)
    return jsonify(report)


@app.route("/api/save", methods=["POST"])
def save():
    payload = request.get_json(silent=True) or {}
    brief = payload.get("brief") or ""
    report = payload.get("report") or {}
    if not brief.strip() or not report:
        return jsonify({"error": "nothing to save"}), 400
    rating = payload.get("rating")
    run_id = db.save_run(brief, report, rating, payload.get("notes") or "")
    return jsonify({"id": run_id, "saved": True})


@app.route("/api/runs")
def runs():
    return jsonify({"runs": db.list_runs()})


@app.route("/api/runs/<int:run_id>")
def run_detail(run_id):
    record = db.get_run(run_id)
    if record is None:
        return jsonify({"error": "run not found"}), 404
    return jsonify(record)


@app.route("/api/runs/<int:run_id>/rating", methods=["POST"])
def rate(run_id):
    payload = request.get_json(silent=True) or {}
    rating = payload.get("rating")
    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return jsonify({"error": "rating must be a number"}), 400
    if rating < 1 or rating > 5:
        return jsonify({"error": "rating must be between 1 and 5"}), 400
    if db.get_run(run_id) is None:
        return jsonify({"error": "run not found"}), 404
    updated = db.set_rating(run_id, rating, payload.get("notes"))
    return jsonify(updated)


@app.route("/api/runs/<int:run_id>/export/<fmt>")
def export_run(run_id, fmt):
    record = db.get_run(run_id)
    if record is None:
        return jsonify({"error": "run not found"}), 404
    try:
        filename, mimetype, body = exports.export(record["report"], fmt)
    except KeyError:
        return jsonify({"error": "unknown export format"}), 404
    return send_file(_as_stream(body), mimetype=mimetype, as_attachment=True,
                     download_name=filename)


@app.route("/api/export/<fmt>", methods=["POST"])
def export_now(fmt):
    payload = request.get_json(silent=True) or {}
    report = payload.get("report") or {}
    if not report:
        return jsonify({"error": "nothing to export"}), 400
    try:
        filename, mimetype, body = exports.export(report, fmt)
    except KeyError:
        return jsonify({"error": "unknown export format"}), 404
    return send_file(_as_stream(body), mimetype=mimetype, as_attachment=True,
                     download_name=filename)


def _as_stream(body):
    import io
    stream = io.BytesIO(body.encode("utf-8"))
    stream.seek(0)
    return stream


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5055"))
    app.run(host="127.0.0.1", port=port, debug=False)
