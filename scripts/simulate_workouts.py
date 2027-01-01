"""Closed-loop simulation through the real app: Today page -> workout -> /log -> next day.

src/training/simulate.py stops at a list of picks. This goes one step further
and writes an actual workout from them, then logs it through the web app's own
form, so the next day's recommendation reacts to a log the app itself wrote.

compose() is a stand-in for the HUMAN, not a proposed feature: docs/GUIDE.md
leaves session design to the person on purpose. Its doses, formats and time
estimates are made up to be plausible. The scorer reads none of them (only date,
style, exercise), so they cannot change what is recommended.

    python scripts/simulate_workouts.py [--weeks 4] [--policy practical|strict]
"""
from __future__ import annotations

import argparse, datetime as dt, html, json, math, os, re, tempfile
from pathlib import Path

from training import advisor, db

# exercise -> style -> (amount per round, unit, seconds per unit of work)
# Unilateral amounts are per side, and seconds cover both sides.
DOSE = {
    "push_up": {"light": (15, "reps", 2)}, "air_squat": {"light": (20, "reps", 1.7)},
    "toes_to_bar": {"light": (10, "reps", 2.5)}, "ring_row": {"light": (12, "reps", 2.5)},
    "kipping_pull_up": {"light": (10, "reps", 2)}, "burpee": {"light": (10, "reps", 4)},
    "double_unders": {"light": (40, "reps", .7)}, "running": {"light": (400, "m", .3)},
    "rowing_erg": {"light": (500, "m", .24)}, "biking": {"light": (1000, "m", .12)},
    "burpee_box_jump_over": {"light": (8, "reps", 5.5)}, "box_jump_over": {"light": (12, "reps", 3)},
    "kb_swing": {"light": (15, "reps", 2.2), "hhr": (12, "reps", 2.4)},
    "devils_press": {"light": (6, "reps", 6), "hhr": (6, "reps", 7)},
    "man_maker": {"hhr": (4, "reps", 13)}, "back_squat": {"hhr": (8, "reps", 3.5)},
    "front_squat": {"hhr": (8, "reps", 3.5)}, "deadlift": {"hhr": (8, "reps", 3)},
    "power_clean": {"hhr": (6, "reps", 3.5)}, "power_snatch": {"hhr": (6, "reps", 3.5)},
    "strict_press": {"hhr": (8, "reps", 3)}, "bench_press": {"hhr": (10, "reps", 3)},
    "bent_over_row": {"hhr": (10, "reps", 3)}, "thruster": {"hhr": (9, "reps", 3)},
    "db_thruster": {"hhr": (10, "reps", 3)}, "strict_pull_up": {"hhr": (6, "reps", 4)},
    "hspu": {"hhr": (8, "reps", 3)}, "db_lunge": {"hhr": (8, "reps", 5)},
    "db_snatch": {"light": (8, "reps", 5), "hhr": (6, "reps", 6)}, "kb_snatch": {"light": (8, "reps", 4.5), "hhr": (7, "reps", 5)},
    "db_box_step_over": {"hhr": (6, "reps", 7)}, "farmers_carry": {"light": (40, "m", .9), "hhr": (40, "m", .9)},
    "suitcase_carry": {"light": (20, "m", 1.8), "hhr": (20, "m", 1.8)},
}
HEAVY = [[5] * 5, [3] * 5, [5, 4, 3, 2, 1]]
FORMATS = ["rounds", "amrap", "emom", "ladder"]
DOMAINS = {"short": 9, "medium": 14, "long": 22}  # target minutes
WORKOUT_SIZE = 4


def fits(dic, workout, cand):
    """The practical trainee's two vetoes: one barbell, two loaded movements."""
    ex = [dic.exercises[c["id"]] for c in workout] + [dic.exercises[cand["id"]]]
    return (sum(e.implement == "barbell" for e in ex) <= 1
            and sum(c["style"] == "hhr" for c in workout + [cand]) <= 2)


def stalest(options, last):
    return min(options, key=lambda o: (last.get(o, -1), options.index(o)))


def compose(dic, picks, last, n):
    """Picks -> (form data for POST /log, format, estimated minutes)."""
    picks = sorted(picks, key=lambda c: (c["pattern"] != "engine", c["style"] == "light"))
    dose = [DOSE[c["id"]][c["style"]] for c in picks]
    work = [a * s for a, _, s in dose]
    reps_only = all(u == "reps" for _, u, _ in dose)
    allowed = ["rounds", "amrap"]
    if max(work) <= 45:
        allowed.append("emom")
    if reps_only and max(s for *_, s in dose) <= 6:
        allowed.append("ladder")
    fmt = stalest([f for f in FORMATS if f in allowed], last["fmt"])
    dom = stalest([d for d in DOMAINS if not (fmt == "ladder" and d == "long")], last["dom"])
    target = DOMAINS[dom]
    per_round = (sum(work) * 1.2 + 8 * len(picks)) / 60  # 20% fatigue, 8 s transitions
    form = {"template": fmt}
    for i, (c, (a, u, _)) in enumerate(zip(picks, dose)):
        form |= {f"m{i}_exercise_id": c["id"], f"m{i}_style": c["style"], f"m{i}_unit": u, f"m{i}_amount": str(a)}
    if fmt == "rounds":
        r = max(2, round(target / per_round)); form["rounds"] = str(r); mins = r * per_round
    elif fmt == "amrap":
        form |= {"time_cap_minutes": str(target), "rounds_completed": str(max(1, int(target / per_round)))}; mins = target
    elif fmt == "emom":
        k = len(picks); mins = max(2, round(target / k)) * k; form["total_minutes"] = str(mins)
    else:
        scheme = [15, 12, 9] if dom == "medium" else [12, 9, 6]
        form["rep_scheme"] = "-".join(map(str, scheme))
        mins = sum(scheme) * sum(s for *_, s in dose) * 1.2 / 60 + 3 * 8 * len(picks) / 60
    last["fmt"][fmt] = last["dom"][dom] = n
    return form, fmt, dom, round(mins)


def heavy_form(dic, c, times):
    ex = dic.exercises[c["id"]]
    scheme = HEAVY[times % 3]
    return {"template": "strength", "exercise_id": ex.id, "style": "heavy", **{f"s{i}_reps": str(r) for i, r in enumerate(scheme)}}


def describe(dic, form):
    """The piece as you'd write it on a whiteboard."""
    if form["template"] == "strength":
        reps = [form[f"s{i}_reps"] for i in range(5)]
        side = "/side" if dic.exercises[form["exercise_id"]].laterality == "unilateral" else ""
        return ("5x" + reps[0] if len(set(reps)) == 1 else "-".join(reps)) + f"{side} {dic.exercises[form['exercise_id']].name}", []
    head = {"rounds": lambda: f"{form['rounds']} rounds for time", "amrap": lambda: f"AMRAP {form['time_cap_minutes']} min",
            "emom": lambda: f"EMOM {form['total_minutes']} min, alternating", "ladder": lambda: f"{form['rep_scheme']} for time"}[form["template"]]()
    lines = []
    for i in range(20):
        if f"m{i}_exercise_id" not in form: break
        ex = dic.exercises[form[f"m{i}_exercise_id"]]
        amount = form[f"m{i}_amount"] + (" m" if form[f"m{i}_unit"] == "m" else "")
        side = "/side" if ex.laterality == "unilateral" else ""
        lines.append(f"{ex.name}{' (per side)' if side else ''}" if form["template"] == "ladder" else f"{amount}{side} {ex.name}")
    return head, lines


def page_columns(text):
    """[(name, score text)] per column, read off the rendered Today page."""
    cols = {}
    for card in re.split(r'<div class="card h-100">', text)[1:]:
        key = re.search(r"<strong>(\w+)</strong>", card)[1]
        names = [html.unescape(x.strip()) for x in re.findall(r"<span>\s*(.*?)\s*<small", card, re.S)]
        cols[key] = list(zip(names, [s.strip() for s in re.findall(r'align-self-center">\s*(.*?)\s*</span>', card, re.S)]))
    return cols


def simulate(start, weeks, policy="practical", weekdays=(0, 2, 4)):
    from fastapi.testclient import TestClient
    from training.webapp import app as webapp

    path = os.path.join(tempfile.mkdtemp(), "sim.db")
    os.environ["TRAINING_DB_PATH"] = path

    class Clock(dt.date):
        now = start
        @classmethod
        def today(cls): return cls.now

    real, webapp.date = webapp.date, Clock
    dic = advisor.load_dictionary()
    names = {e.id: e.name for e in dic.exercises.values()}
    client = TestClient(webapp.app)
    assert client.post("/signup", data={"email": "sim@example.com", "password": "simulated-user"}, follow_redirects=False).status_code == 303
    conn = db.connect(path)
    uid = db.get_user_by_email(conn, "sim@example.com")["id"]
    last, times, out = {"fmt": {}, "dom": {}}, {}, []

    def suggestions(picked):
        """Ask the app; check the page agrees with the scorer, which has unrounded scores."""
        page = page_columns(client.get("/", params={"picked": picked}).text)
        sets = db.fetch_sets(conn, uid)
        # Same order the page uses: already logged today, then picked.
        got = []
        for mode in ("heavy", "workout"):
            got += advisor.advise(dic, sets, Clock.now, mode, chosen=picked)
        got = [dict(id=c.exercise.id, name=c.exercise.name, pattern=c.pattern, style=c.style, score=c.score) for c in got]
        for st in dic.styles:
            mine = [(c["name"], "new" if math.isinf(c["score"]) else f"{c['score']:+.2f}") for c in got if c["style"] == st][:5]
            assert page[st] == mine, (Clock.now, st, page[st], mine)
        return got

    def scores():
        s = advisor.build_log_stats(dic, db.fetch_sets(conn, uid), Clock.now)
        return {f"{p}/{st}": (None if e <= 0 else round(advisor.ewma_score(e), 3)) for (p, st), e in s.cell_ewma.items()}

    def log(form):
        r = client.post("/log", data=form | {"date": Clock.now.isoformat()}, follow_redirects=False)
        assert r.status_code == 303, r.text[:2000]

    for i in range(weeks * 7):
        Clock.now = start + dt.timedelta(days=i)
        if Clock.now.weekday() not in weekdays:
            continue
        before, first = scores(), suggestions([])
        picked, skipped, heavy = [], [], None
        hv = [c for c in first if c["style"] == "heavy"]
        if hv:
            heavy = hv[0]; picked.append(heavy["id"])
        workout = []
        while len(workout) < WORKOUT_SIZE:
            opts = sorted((c for c in suggestions(picked) if c["style"] != "heavy"), key=lambda c: -c["score"])
            take = None
            for c in opts:
                if policy == "strict" or fits(dic, workout, c):
                    take = c; break
                if c["name"] not in skipped: skipped.append(c["name"])
            if take is None: break
            workout.append(take); picked.append(take["id"])
        hform = heavy_form(dic, heavy, times.get(heavy["id"], 0)) if heavy else None
        if heavy:
            log(hform); times[heavy["id"]] = times.get(heavy["id"], 0) + 1
        form, fmt, dom, mins = compose(dic, workout, last, len(out))
        log(form)
        pieces = db.fetch_pieces(conn, uid, date=Clock.now.isoformat())
        heavy_text = describe(dic, hform)[0] if heavy else None
        out.append(dict(heavy_text=heavy_text, workout_text=describe(dic, form), date=Clock.now.isoformat(), top={s: [c["name"] for c in first if c["style"] == s][:3] for s in dic.styles},
                        heavy=heavy, workout=workout, skipped=skipped, fmt=fmt, domain=dom, minutes=mins,
                        logged=[p["summary"] for p in pieces], before=before, after=scores()))
    webapp.date = real
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--weeks", type=int, default=4); a.add_argument("--policy", default="practical", choices=["practical", "strict"])
    a.add_argument("--start", default="2026-12-28"); a.add_argument("--json")
    a = a.parse_args()
    res = simulate(dt.date.fromisoformat(a.start), a.weeks, a.policy)
    for s in res:
        head, lines = s["workout_text"]
        print(f"\n{dt.date.fromisoformat(s['date']):%a %d %b}\n   Heavy: {s['heavy_text']}\n   {head} (~{s['minutes']} min): {', '.join(lines)}"
              + (f"\n   passed over: {', '.join(s['skipped'])}" if s["skipped"] else ""))
    if a.json: Path(a.json).write_text(json.dumps(res).replace("Infinity", "null"))
