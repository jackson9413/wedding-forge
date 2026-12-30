/* wedding-forge front end: plain vanilla JS, no build step. */
(function () {
  "use strict";

  var state = { report: null, samples: [] };

  function $(id) { return document.getElementById(id); }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  function money(value) {
    if (value === null || value === undefined) { return "-"; }
    return "$" + Math.round(value).toLocaleString("en-US");
  }

  function pct(value) {
    if (value === null || value === undefined) { return "-"; }
    return (Math.round(value * 1000) / 10) + "%";
  }

  function scoreClass(value) {
    if (value >= 78) { return "good"; }
    if (value >= 50) { return "warn"; }
    return "bad";
  }

  function clear(node) {
    while (node.firstChild) { node.removeChild(node.firstChild); }
  }

  function kvLine(pairs) {
    var line = el("div", "kv");
    pairs.forEach(function (pair) {
      if (pair[1] === null || pair[1] === undefined || pair[1] === "") { return; }
      var span = el("span");
      span.appendChild(el("b", null, pair[0] + " "));
      span.appendChild(document.createTextNode(String(pair[1])));
      line.appendChild(span);
    });
    return line;
  }

  function table(headers, rows, rowClass) {
    var t = el("table");
    var thead = el("thead");
    var hrow = el("tr");
    headers.forEach(function (h) {
      var th = el("th", h.num ? "num" : null, h.label);
      hrow.appendChild(th);
    });
    thead.appendChild(hrow);
    t.appendChild(thead);
    var tbody = el("tbody");
    rows.forEach(function (row) {
      var tr = el("tr", rowClass ? rowClass(row) : null);
      row.cells.forEach(function (cell, index) {
        var td = el("td", headers[index] && headers[index].num ? "num" : null);
        if (cell && cell.nodeType) {
          td.appendChild(cell);
        } else {
          td.textContent = cell === null || cell === undefined ? "" : String(cell);
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    t.appendChild(tbody);
    return t;
  }

  function card(title) {
    var c = el("section", "card");
    if (title) { c.appendChild(el("h3", null, title)); }
    return c;
  }

  /* ---------- score card ---------- */
  function renderScore(rep) {
    var score = rep.score;
    var wrap = el("section", "card");
    var hero = el("div", "score-hero");
    var ring = el("div", "score-ring " + scoreClass(score.overall));
    ring.appendChild(el("div", "num", score.overall));
    ring.appendChild(el("div", "den", "out of 100"));
    hero.appendChild(ring);

    var meta = el("div", "score-meta");
    meta.appendChild(el("div", "verdict", score.verdict_label));
    meta.appendChild(el("div", "muted", "Profile: " + score.profile.replace(/_/g, " ")));
    meta.appendChild(kvLine([
      ["Date:", rep.timeline.wedding_date || "not set"],
      ["Days away:", rep.timeline.days_to_wedding],
      ["Venue:", rep.event.venue],
      ["Guests:", rep.headcount.expected]
    ]));
    meta.appendChild(el("p", "muted",
      "Findings: " + score.counts.critical + " critical, " + score.counts.high + " high, " +
      score.counts.medium + " medium, " + score.counts.low + " low, " + score.counts.note + " notes." +
      " Working the fix plan takes the plan to " + score.projected_after_fixes + "."));
    hero.appendChild(meta);
    wrap.appendChild(hero);

    var axesWrap = el("div");
    axesWrap.style.marginTop = "16px";
    Object.keys(score.axes).forEach(function (key) {
      var axis = score.axes[key];
      var box = el("div", "axis");
      var row = el("div", "axis-row");
      row.appendChild(el("span", null, axis.label));
      var right = el("span");
      right.appendChild(el("b", null, axis.score));
      right.appendChild(el("span", "w", "  " + axis.weight + "% weight"));
      row.appendChild(right);
      box.appendChild(row);
      var bar = el("div", "bar " + scoreClass(axis.score));
      var fill = el("span");
      fill.style.width = Math.max(0, Math.min(100, axis.score)) + "%";
      bar.appendChild(fill);
      box.appendChild(bar);
      axesWrap.appendChild(box);
    });
    wrap.appendChild(axesWrap);

    if (score.caps_applied && score.caps_applied.length) {
      var capBox = el("div", "caps");
      capBox.style.marginTop = "10px";
      capBox.appendChild(el("b", null, "Structural caps applied: "));
      score.caps_applied.forEach(function (cap) {
        capBox.appendChild(el("div", null,
          cap.reason + " - capped " + cap.axis + " at " + cap.to + " from " + cap.from));
      });
      wrap.appendChild(capBox);
    }
    return wrap;
  }

  /* ---------- headcount ---------- */
  function renderHeadcount(rep) {
    var hc = rep.headcount;
    var c = card("Guests and headcount");
    var rows = [
      ["Invited (named plus plus ones)", hc.invited_total],
      ["Confirmed", hc.confirmed],
      ["Undecided", hc.undecided],
      ["Declined", hc.declined],
      ["Expected to attend", hc.expected],
      ["Adults", hc.adults],
      ["Children", hc.children],
      ["Plus ones", hc.plus_ones],
      ["Tables needed", hc.tables_needed + " at " + hc.seats_per_table + " seats"],
      ["Venue capacity", hc.venue_capacity]
    ].map(function (r) {
      return { cells: [r[0], r[1] === null ? "-" : r[1]] };
    });
    c.appendChild(table(
      [{ label: "Measure" }, { label: "Value", num: true }],
      rows
    ));
    if (hc.venue_capacity && hc.over_capacity) {
      c.appendChild(el("p", "conflict", "Over the venue capacity by " + hc.over_capacity_by + " guests."));
    }
    var diet = Object.keys(hc.dietary || {});
    if (diet.length) {
      var list = el("p", "muted", "Dietary meals: ");
      diet.sort().forEach(function (meal, index) {
        if (index) { list.appendChild(document.createTextNode(", ")); }
        list.appendChild(el("span", "tagmeal", meal + " x" + hc.dietary[meal]));
      });
      c.appendChild(list);
    }
    return c;
  }

  /* ---------- budget ---------- */
  function renderBudget(rep) {
    var b = rep.budget;
    var c = card("Budget");
    if (!b.has_total) {
      c.appendChild(el("p", "conflict", "No total budget in the brief, so there is nothing to measure the plan against."));
    } else {
      var varianceText = "on budget";
      if (b.over_budget) {
        varianceText = "over by " + money(b.variance);
      } else if (b.variance < 0) {
        varianceText = "under by " + money(-b.variance);
      } else if (b.variance > 0) {
        varianceText = money(b.variance) + " spare";
      }
      c.appendChild(kvLine([
        ["Total budget:", money(b.total_budget)],
        ["Planned:", money(b.planned)],
        ["Variance:", varianceText],
        ["Per guest:", money(b.cost_per_guest)],
        ["Contingency:", money(b.contingency) + " (" + pct(b.contingency_share) + ")"]
      ]));
      var bench = {};
      (b.benchmarks || []).forEach(function (item) { bench[item.category] = item; });
      var rows = (b.lines || []).map(function (line) {
        var mark = bench[line.category];
        var share = mark ? pct(mark.share_pct) : "-";
        var usual = mark ? (Math.round(mark.low_pct) + "-" + Math.round(mark.high_pct) + "%") : "-";
        var over = mark && (mark.share_pct > mark.high_pct || mark.share_pct < mark.low_pct);
        return {
          cells: [line.label, money(line.amount), share, usual],
          cls: over ? "warnrow" : null
        };
      });
      c.appendChild(table(
        [{ label: "Category" }, { label: "Amount", num: true }, { label: "Share", num: true }, { label: "Usual", num: true }],
        rows,
        function (row) { return row.cls; }
      ));
    }
    if (b.catering_gap && b.catering_gap > 0) {
      c.appendChild(el("p", "conflict",
        "Catering alone is " + money(b.catering_gap) + " over the catering line in the budget."));
    }
    if ((b.cut_plan || []).length) {
      c.appendChild(el("h4", null, "Cut plan to close the gap"));
      var list = el("ul");
      b.cut_plan.forEach(function (cut) {
        var item = el("li");
        item.appendChild(el("b", null, cut.label + ": "));
        item.appendChild(document.createTextNode(money(cut.amount) + " - " + cut.reason));
        list.appendChild(item);
      });
      c.appendChild(list);
    }
    return c;
  }

  function renderCatering(rep) {
    var cat = rep.catering;
    if (!cat.priced) { return null; }
    var c = card("Catering maths");
    c.appendChild(kvLine([
      ["Per person:", money(cat.per_person)],
      ["Kid price:", cat.kid_price ? money(cat.kid_price) : "same as adult"],
      ["Service charge:", pct(cat.service_charge_rate)],
      ["Gratuity:", pct(cat.gratuity_rate)],
      ["Tax:", pct(cat.tax_rate)],
      ["Total:", money(cat.total)],
      ["Per guest:", money(cat.per_guest)]
    ]));
    if (cat.includes_service) {
      c.appendChild(el("p", "muted", "The caterer says service is already included in the price."));
    }
    return c;
  }

  /* ---------- timeline ---------- */
  function renderTimeline(rep) {
    var tl = rep.timeline;
    var c = card("Timeline");
    if (!tl.tasks.length) {
      c.appendChild(el("p", "muted", "No dated tasks in the brief."));
    } else {
      var rows = tl.tasks.map(function (task) {
        var status = task.status;
        if (status === "overdue" && task.days_until !== null && task.days_until !== undefined) {
          status = "overdue by " + Math.abs(task.days_until) + " days";
        }
        return {
          cells: [task.name, task.due || "-", status, task.why || ""],
          status: task.status
        };
      });
      c.appendChild(table(
        [{ label: "Task" }, { label: "Due" }, { label: "Status" }, { label: "Why it matters" }],
        rows,
        function (row) {
          if (row.status === "overdue") { return "overdue"; }
          if (row.status === "due_now" || row.status === "due_soon") { return "warnrow"; }
          return null;
        }
      ));
    }
    if ((tl.missing_essential || []).length) {
      c.appendChild(el("p", "conflict", "Still missing: " + tl.missing_essential.join(", ") + "."));
    }
    return c;
  }

  /* ---------- run of show ---------- */
  function renderRunOfShow(rep) {
    var ros = rep.run_of_show;
    var c = card("Run of show");
    if (!ros.has_times) {
      c.appendChild(el("p", "muted", "No ceremony or reception time in the brief, so the day cannot be timed yet."));
    } else {
      var rows = (ros.entries || []).map(function (entry) {
        return { cells: [entry.time, entry.label] };
      });
      c.appendChild(table([{ label: "Time" }, { label: "What happens" }], rows));
      c.appendChild(kvLine([
        ["Ceremony:", ros.ceremony],
        ["Reception:", ros.reception + (ros.reception_end ? " to " + ros.reception_end : "")],
        ["Cocktail hour:", ros.cocktail_minutes + " min"],
        ["Dinner:", ros.dinner_minutes + " min"],
        ["Gap ceremony to reception:", ros.gap_hours === null ? "-" : ros.gap_hours + " hours"]
      ]));
    }
    if (ros.sun) {
      c.appendChild(kvLine([
        ["Sunrise:", ros.sun.sunrise],
        ["Sunset:", ros.sun.sunset],
        ["Golden hour from:", ros.sun.golden_hour_start]
      ]));
      if (ros.ceremony_after_sunset) {
        c.appendChild(el("p", "conflict", "The ceremony starts after sunset. The light will be gone for the photos."));
      }
    }
    return c;
  }

  /* ---------- seating ---------- */
  function renderSeating(rep) {
    var seat = rep.seating;
    var c = card("Seating chart");
    c.appendChild(kvLine([
      ["Tables:", seat.table_count],
      ["Seats used:", seat.seats_used + " of " + seat.capacity],
      ["Empty seats:", seat.waste_seats + " (" + pct(seat.waste_pct) + ")"],
      ["Mixed tables:", seat.mixed_tables],
      ["Unplaced guests:", seat.unplaced_count]
    ]));
    if ((seat.conflicts || []).length) {
      var conflictBox = el("div");
      conflictBox.appendChild(el("h4", null, "Conflicts"));
      seat.conflicts.forEach(function (conflict) {
        conflictBox.appendChild(el("p", "conflict", conflict.detail));
      });
      c.appendChild(conflictBox);
    }
    var grid = el("div", "tables-grid");
    (seat.tables || []).forEach(function (t) {
      var box = el("div", "table-card");
      var head = el("div", "t-head");
      head.appendChild(el("b", null, "Table " + t.id));
      head.appendChild(el("span", null, t.seats_used + " of " + t.capacity));
      box.appendChild(head);
      var ul = el("ul");
      (t.members || []).forEach(function (member) {
        var item = el("li");
        item.appendChild(document.createTextNode(member.name));
        if (member.plus_one) { item.appendChild(el("span", "tagmeal", " +1")); }
        if (member.kind === "child") { item.appendChild(el("span", "tagmeal", " child")); }
        if (member.meal) { item.appendChild(el("span", "tagmeal", " " + member.meal)); }
        if ((member.needs || []).length) {
          item.appendChild(el("span", "tagneed", " " + member.needs.join(", ")));
        }
        ul.appendChild(item);
      });
      if (!(t.members || []).length) {
        ul.appendChild(el("li", "muted", "empty table"));
      }
      box.appendChild(ul);
      grid.appendChild(box);
    });
    c.appendChild(grid);
    return c;
  }

  /* ---------- findings ---------- */
  function renderFindings(rep) {
    var c = card("Findings (" + rep.findings.length + ")");
    if (!rep.findings.length) {
      c.appendChild(el("p", "muted", "Nothing flagged. That is unusual, so check the brief has the details in it."));
      return c;
    }
    var order = ["critical", "high", "medium", "low", "note"];
    order.forEach(function (severity) {
      var group = rep.findings.filter(function (f) { return f.severity === severity; });
      if (!group.length) { return; }
      c.appendChild(el("h4", null, severity + " (" + group.length + ")"));
      group.forEach(function (f) {
        var box = el("div", "finding " + severity);
        var meta = el("div", "meta");
        meta.appendChild(el("span", "badge " + severity, severity));
        meta.appendChild(document.createTextNode("  " + f.axis_label));
        box.appendChild(meta);
        box.appendChild(el("div", "title", f.title));
        var ev = el("div", "row");
        ev.appendChild(el("b", null, "Evidence"));
        ev.appendChild(document.createTextNode(f.evidence));
        box.appendChild(ev);
        var why = el("div", "row");
        why.appendChild(el("b", null, "Why it matters"));
        why.appendChild(document.createTextNode(f.why));
        box.appendChild(why);
        var fix = el("div", "row");
        fix.appendChild(el("b", null, "Fix"));
        fix.appendChild(document.createTextNode(f.fix));
        box.appendChild(fix);
        c.appendChild(box);
      });
    });
    return c;
  }

  /* ---------- fix plan ---------- */
  function renderFixPlan(rep) {
    var score = rep.score;
    var c = card("Fix plan");
    c.appendChild(el("p", "muted",
      "Each step says the points it buys back. Working the plan in order takes the score to " +
      score.projected_after_fixes + "."));
    var rows = (score.fix_plan || []).map(function (step, index) {
      return {
        cells: [
          String(index + 1),
          step.title + (step.blocked_by ? " (blocked)" : ""),
          step.axis_label,
          step.severity,
          String(step.gain),
          String(step.projected),
          step.fix
        ],
        blocked: step.blocked_by
      };
    });
    c.appendChild(table(
      [{ label: "#" }, { label: "Step" }, { label: "Axis" }, { label: "Severity" },
       { label: "Gain", num: true }, { label: "Projected", num: true }, { label: "Fix" }],
      rows,
      function (row) { return row.blocked ? "warnrow" : null; }
    ));
    return c;
  }

  function renderWarnings(rep) {
    if (!(rep.warnings || []).length) { return null; }
    var c = card("Parser warnings");
    var ul = el("ul");
    rep.warnings.forEach(function (warning) {
      ul.appendChild(el("li", "muted", warning));
    });
    c.appendChild(ul);
    return c;
  }

  function renderReport(rep) {
    state.report = rep;
    var host = $("report");
    clear(host);
    host.appendChild(renderScore(rep));
    var grid = el("div", "grid-2");
    grid.appendChild(renderHeadcount(rep));
    grid.appendChild(renderBudget(rep));
    host.appendChild(grid);
    var cat = renderCatering(rep);
    if (cat) { host.appendChild(cat); }
    var grid2 = el("div", "grid-2");
    grid2.appendChild(renderTimeline(rep));
    grid2.appendChild(renderRunOfShow(rep));
    host.appendChild(grid2);
    host.appendChild(renderSeating(rep));
    host.appendChild(renderFindings(rep));
    host.appendChild(renderFixPlan(rep));
    var warn = renderWarnings(rep);
    if (warn) { host.appendChild(warn); }
    $("export-row").hidden = false;
  }

  /* ---------- actions ---------- */
  function review() {
    var brief = $("brief").value;
    if (!brief.trim()) {
      $("report").innerHTML = '<div class="empty">Paste a brief or load a sample first.</div>';
      return;
    }
    $("review-btn").disabled = true;
    fetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ brief: brief, profile: $("profile").value })
    }).then(function (res) {
      return res.json().then(function (data) {
        if (data.error) { throw new Error(data.error); }
        return data;
      });
    }).then(function (data) {
      renderReport(data);
    }).catch(function (err) {
      $("report").innerHTML = "";
      var box = document.createElement("div");
      box.className = "empty";
      box.textContent = "Could not review the brief: " + err.message;
      $("report").appendChild(box);
    }).then(function () {
      $("review-btn").disabled = false;
    });
  }

  function loadSamples() {
    return fetch("/api/samples").then(function (res) { return res.json(); }).then(function (data) {
      var select = $("sample-select");
      clear(select);
      data.samples.forEach(function (sample) {
        var option = el("option", null, sample.title);
        option.value = sample.name;
        select.appendChild(option);
      });
      state.samples = data.samples;
    });
  }

  function loadSample() {
    var name = $("sample-select").value;
    if (!name) { return; }
    fetch("/api/samples/" + encodeURIComponent(name)).then(function (res) {
      return res.json();
    }).then(function (data) {
      $("brief").value = data.brief;
      review();
    });
  }

  function exportReport(fmt) {
    if (!state.report) { return; }
    fetch("/api/export/" + fmt, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ report: state.report })
    }).then(function (res) {
      return res.blob().then(function (blob) {
        var disposition = res.headers.get("Content-Disposition") || "";
        var match = disposition.match(/filename="?([^";]+)"?/);
        var name = match ? match[1] : ("wedding-forge." + fmt);
        var url = URL.createObjectURL(blob);
        var link = document.createElement("a");
        link.href = url;
        link.download = name;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
      });
    });
  }

  function saveRun() {
    if (!state.report) { return; }
    var rating = $("rating").value;
    fetch("/api/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        brief: $("brief").value,
        report: state.report,
        rating: rating ? parseInt(rating, 10) : null,
        notes: $("save-notes").value
      })
    }).then(function (res) { return res.json(); }).then(function (data) {
      $("save-status").textContent = data.error ? data.error : ("Saved as run " + data.id);
      if (!data.error) { loadRuns(); }
    });
  }

  function loadRuns() {
    fetch("/api/runs").then(function (res) { return res.json(); }).then(function (data) {
      var host = $("runs");
      clear(host);
      if (!data.runs || !data.runs.length) { return; }
      host.appendChild(el("div", "muted", "Saved reviews"));
      data.runs.forEach(function (run) {
        var row = el("div", "run-row");
        row.appendChild(el("span", "score", run.score));
        row.appendChild(el("span", null, run.verdict || ""));
        row.appendChild(el("span", null, run.created_at || ""));
        if (run.rating) { row.appendChild(el("span", null, "rated " + run.rating)); }
        if (run.notes) { row.appendChild(el("span", null, run.notes)); }
        host.appendChild(row);
      });
    });
  }

  function init() {
    $("review-btn").addEventListener("click", review);
    $("load-sample").addEventListener("click", loadSample);
    $("clear-btn").addEventListener("click", function () {
      $("brief").value = "";
      $("report").innerHTML = '<div class="empty">Paste a brief or load a sample first.</div>';
      $("export-row").hidden = true;
    });
    $("save-btn").addEventListener("click", saveRun);
    Array.prototype.forEach.call(document.querySelectorAll("[data-export]"), function (button) {
      button.addEventListener("click", function () { exportReport(button.getAttribute("data-export")); });
    });
    $("report").innerHTML = '<div class="empty">Paste a brief or load a sample first.</div>';
    var params = new URLSearchParams(window.location.search);
    var wanted = params.get("sample");
    loadSamples().then(function () {
      if (!wanted) { return; }
      var select = $("sample-select");
      select.value = wanted;
      if (select.value === wanted) { loadSample(); }
    });
    loadRuns();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
