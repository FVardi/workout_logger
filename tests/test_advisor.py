import math
from dataclasses import fields
from datetime import date, timedelta

import pytest

from training import advisor, db


@pytest.fixture
def dictionary():
    return advisor.load_dictionary()


@pytest.fixture
def conn():
    return db.connect()


@pytest.fixture
def user_id(conn):
    """A synthetic test user - schema.sql now requires every session to
    belong to one (see docs/STATUS.md's webapp section), so every
    test that logs sets needs a real user_id to attach them to, not just a
    connection.
    """
    return db.create_user(conn, "test@example.com", "not-a-real-hash")


def log_heavy_set(conn, user_id, day, exercise_id, dict_version, scheme="5x5", reps=5):
    session_id = db.log_session(conn, user_id, day.isoformat())
    block_id = db.log_block(conn, session_id, "heavy")
    db.log_set(conn, block_id, exercise_id, dict_version, reps=reps, scheme=scheme)


def log_hhr_set(conn, user_id, day, exercise_id, dict_version, reps=10):
    session_id = db.log_session(conn, user_id, day.isoformat())
    block_id = db.log_block(conn, session_id, "hhr")
    db.log_set(conn, block_id, exercise_id, dict_version, reps=reps)


def log_light_set(conn, user_id, day, exercise_id, dict_version, reps=10):
    session_id = db.log_session(conn, user_id, day.isoformat())
    block_id = db.log_block(conn, session_id, "light")
    db.log_set(conn, block_id, exercise_id, dict_version, reps=reps)


# --- The EWMA score itself: the math the whole reversal rests on -------------

def test_ewma_score_matches_its_own_derivation():
    """On-target (ewma == MEMORY_K) scores exactly 0; chronic half-rate
    training settles at exactly log(2); never-trained scores +inf, not a
    large finite number - there's no reason "unquantified" should rank
    below "quantified and very bad."
    """
    assert advisor.ewma_score(advisor.MEMORY_K) == pytest.approx(0.0)
    assert advisor.ewma_score(advisor.MEMORY_K / 2) == pytest.approx(math.log(2))
    assert advisor.ewma_score(0.0) == math.inf


def test_periodic_steady_state_is_not_exactly_memory_k():
    """Known, documented gap (see AUDIT.md): ewma_score() derives score==0
    at target from the *continuous*-time steady state (ewma -> rho*tau ==
    MEMORY_K). Real exposures are discrete events. For a perfectly periodic
    log at exactly the target rate, the true discrete steady state is
    1/(1 - exp(-1/MEMORY_K)), which only approaches MEMORY_K as MEMORY_K
    grows - at MEMORY_K=2 it's about 27% above MEMORY_K. That is the value
    just *after* an exposure, so the score reads ahead (< 0) right after a
    session; it then rises to +0.26 before the next is due and averages
    +0.01 (docs/math.tex, "Training exactly on target", pinned in
    test_math_worked_example.py). This test pins the post-exposure value
    so it can't silently drift; it is not evidence of a bug.
    """
    k = advisor.MEMORY_K
    discrete_steady_state = 1.0 / (1.0 - math.exp(-1.0 / k))
    assert discrete_steady_state == pytest.approx(1.27 * k, rel=0.02)
    assert advisor.ewma_score(discrete_steady_state) < 0  # reads as "ahead" at exact on-target cadence


def test_tau_scales_inversely_with_pattern_weight(monkeypatch):
    """tau_cell divides by PATTERN_WEIGHT, so halving a pattern's weight must
    double its memory, since rare cells must forget slowly to reach the same
    steady-state ewma as frequent ones. This is the mechanism that makes
    MEMORY_K a single shared constant instead of a per-cell tuned window.

    Pinned via monkeypatch rather than against a real pattern's weight,
    because every pattern in the current dictionary is weighted 1.0 - brace's
    old 0.25 discount was dropped (see docs/AUDIT.md: it was
    reverse-engineered to fit a capacity budget, not derived from anything
    principled about brace itself). This test pins the mechanism, not a
    specific weight choice.
    """
    # tau_cell reads config.pattern_weight (DEFAULT_CONFIG.pattern_weight when
    # no config is passed), which is its own dict built from PATTERN_WEIGHT at
    # import time - not the same object, so it's what needs patching here.
    monkeypatch.setitem(advisor.DEFAULT_CONFIG.pattern_weight, "squat", 0.25)
    tau_quarter_weight = advisor.tau_cell("squat", "heavy")
    monkeypatch.setitem(advisor.DEFAULT_CONFIG.pattern_weight, "squat", 1.0)
    tau_full_weight = advisor.tau_cell("squat", "heavy")
    assert tau_quarter_weight == pytest.approx(4 * tau_full_weight)
    # Also true across styles: light's target is smaller than heavy's, so its
    # memory is proportionally longer.
    assert advisor.tau_cell("squat", "light") > advisor.tau_cell("squat", "heavy")


def test_ewma_decays_by_the_exact_exponential_factor(dictionary, conn, user_id):
    log_heavy_set(conn, user_id, date(2026, 1, 1), "back_squat", dictionary.version)
    tau = advisor.tau_cell("squat", "heavy")

    as_of = date(2026, 1, 1) + timedelta(days=10)
    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), as_of)
    expected = 1.0 * math.exp(-10 / tau)
    assert stats.cell_ewma["squat", "heavy"] == pytest.approx(expected)


def test_ewma_accumulates_same_day_events_without_decay(dictionary, conn, user_id):
    """A 5x5 is one training day, not five - multiple sets logged the same
    day must collapse to a single exposure event before the recursion runs,
    same invariant the old windowed-count model enforced.
    """
    today = date(2026, 1, 15)
    session_id = db.log_session(conn, user_id, today.isoformat())
    block_id = db.log_block(conn, session_id, "heavy")
    for _ in range(5):
        db.log_set(conn, block_id, "back_squat", dictionary.version, reps=5, scheme="5x5")

    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    assert stats.cell_ewma["squat", "heavy"] == pytest.approx(1.0)


def test_unilateral_sides_same_day_still_count_as_one_exposure(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    session_id = db.log_session(conn, user_id, today.isoformat())
    block_id = db.log_block(conn, session_id, "light")
    db.log_set(conn, block_id, "db_lunge", dictionary.version, reps=8, side="L")
    db.log_set(conn, block_id, "db_lunge", dictionary.version, reps=8, side="R")

    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    assert stats.cell_ewma["squat", "light"] == pytest.approx(1.0)


def test_hhr_credits_heavy_ewma_without_touching_heavy_last_seen(dictionary, conn, user_id):
    """hhr work partially satisfies the heavy cell's own EWMA (at
    HHR_CREDIT, decayed on heavy's own tau) but must NOT count as "you did
    this heavy today" for staleness-reporting purposes - those are
    different questions (has the target been serviced vs. when did you
    last do the classic lift).
    """
    today = date(2026, 1, 15)
    log_hhr_set(conn, user_id, today, "back_squat", dictionary.version)

    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    assert stats.cell_ewma["squat", "heavy"] == pytest.approx(advisor.HHR_CREDIT)
    assert stats.cell_ewma["squat", "hhr"] == pytest.approx(1.0)
    assert stats.cell_last_seen.get(("squat", "heavy")) is None
    assert stats.cell_last_seen.get(("squat", "hhr")) == today


def test_logging_improves_that_cells_score(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    before = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    score_before = advisor.ewma_score(before.cell_ewma["squat", "heavy"])

    log_heavy_set(conn, user_id, today, "back_squat", dictionary.version)

    after = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    score_after = advisor.ewma_score(after.cell_ewma["squat", "heavy"])

    assert score_after < score_before


# --- Structural invariants, unaffected by the reversal ------------------------

def test_admissible_cells_order_is_deterministic(dictionary):
    """Iteration order here becomes tie-break order in advise()'s stable
    sort, so it must not depend on Python's per-process hash randomization.
    """
    cells = advisor.admissible_cells(dictionary)
    assert cells == sorted(cells)
    assert advisor.admissible_cells(dictionary) == cells


def test_every_admissible_cell_has_an_eligible_exercise(dictionary):
    empty = [
        (p, s) for (p, s) in advisor.admissible_cells(dictionary)
        if not advisor.eligible_exercises(dictionary, p, s)
    ]
    assert empty == []


def test_carries_are_for_workouts_only(dictionary):
    """No heavy carries, and so no carry/heavy cell at all. A movement with a
    small carry share and heavy admissible would bring the cell back as its
    only server and then be suggested most sessions - db_box_step_over did
    exactly that at 0.2, when this pattern was called brace.
    """
    for exercise_id in ("farmers_carry", "suitcase_carry"):
        assert dictionary.exercises[exercise_id].admissible_styles == ("light", "hhr")
    assert ("carry", "light") in advisor.admissible_cells(dictionary)
    assert ("carry", "heavy") not in advisor.admissible_cells(dictionary)


def test_pull_light_is_served_by_the_light_pulls_only(dictionary):
    """pull/light exists on purpose, via ring rows and kipping pull-ups -
    not as a side effect of a long E row (which is why man_maker is
    hhr-only). If another exercise starts serving it, that should be a
    deliberate change to this test too."""
    assert ("pull", "light") in advisor.admissible_cells(dictionary)
    served_by = {e.id for e in advisor.eligible_exercises(dictionary, "pull", "light")}
    assert served_by == {"ring_row", "kipping_pull_up"}
    assert len(advisor.admissible_cells(dictionary)) == 16


def test_every_pattern_and_style_appears_in_some_admissible_cell(dictionary):
    cells = advisor.admissible_cells(dictionary)
    assert {p for p, _s in cells} == set(dictionary.patterns)
    assert {s for _p, s in cells} == set(dictionary.styles)


def test_hard_rule_blocks_hhr_for_pattern_loaded_today(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    candidates = advisor.advise(
        dictionary, db.fetch_sets(conn, user_id), today, "workout", chosen=["back_squat"]
    )
    hhr_patterns = {c.pattern for c in candidates if c.style == "hhr"}
    assert "squat" not in hhr_patterns


def test_empty_log_still_ranks_everything_via_inf_score(dictionary, conn, user_id):
    """No hard overdue clock exists any more (removed entirely, not just
    collapsed to one). A log with zero history still produces a full,
    sensibly-ranked candidate list on day one, because ewma_score(0) is
    already +inf for every untouched cell - the clock used to guarantee
    the same outcome by a fixed date, but was always redundant with this
    for the cold-start case specifically.
    """
    today = date(2026, 1, 15)
    candidates = advisor.advise(dictionary, db.fetch_sets(conn, user_id), today, "heavy")
    assert candidates, "expected a candidate for every admissible heavy pattern"
    assert all(c.score == math.inf for c in candidates), \
        "a log with zero history should score every untouched cell at +inf without any clock"


def test_a_stale_but_once_touched_cell_is_not_forced_above_a_fresh_one(dictionary, conn, user_id):
    """The behavior change the clock removal actually costs: previously a
    cell past 7 days untouched got a fixed, enormous bonus regardless of
    how the EWMA read it. Now two cells are ranked purely by relative
    score - a moderately-stale cell with real training history can score
    *better* than a cell that was touched more recently but is behind a
    much higher target, and nothing forces the stale one to the front on
    a calendar guarantee. This test exists to make that trade-off visible
    rather than implicit: it does not assert a "should win" outcome,
    only that no artificial floor is being applied anywhere in the score.
    """
    today = date(2026, 1, 15)
    log_heavy_set(conn, user_id, today - timedelta(days=10), "back_squat", dictionary.version)
    log_light_set(conn, user_id, today - timedelta(days=1), "push_up", dictionary.version)

    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    squat_score = advisor.ewma_score(stats.cell_ewma["squat", "heavy"])
    push_score = advisor.ewma_score(stats.cell_ewma["push", "light"])

    assert math.isfinite(squat_score)
    assert math.isfinite(push_score)  # neither cell gets an unbounded clock bonus anywhere


# --- Confirming what's actually gone -------------------------------------------

def test_resource_matrix_and_interference_are_gone(dictionary):
    field_names = {f.name for f in fields(advisor.Exercise)}
    assert "R" not in field_names
    dict_field_names = {f.name for f in fields(advisor.Dictionary)}
    assert "resources" not in dict_field_names
    assert "resource_interaction" not in dict_field_names
    assert not hasattr(advisor, "resource_interference")
    assert not hasattr(advisor, "RESOURCE_OVERLAP_COEF")


def test_window_deficit_gamma_and_overdue_machinery_are_gone():
    retired = [
        "WINDOW_DAYS", "deficits", "normalized_deficit", "cell_target",
        "marginal_deficit_by_pattern", "GAMMA_BEHIND", "GAMMA_OVER",
        "LAMBDA_CELL", "LAMBDA_UNI", "CELL_STALENESS_CAP",
        "UNILATERAL_TARGET", "UNILATERAL_SHORTFALL_CAP",
        "CLOCK_EXEMPT_PATTERNS", "LAMBDA_MOVE", "MOVEMENT_STALENESS_CAP",
        "overdue_bonus", "OVERDUE_DAYS", "OVERDUE_BONUS",
    ]
    for name in retired:
        assert not hasattr(advisor, name), name


def test_no_hard_override_survives_anywhere_in_score_cell(dictionary, conn):
    """The overdue clock is gone entirely, not collapsed further - there is
    no hard guarantee mechanism left in the model at all. Confirms
    LogStats itself no longer carries the pattern-level "last touched at
    any style" field the clock depended on, since nothing else needs it.
    """
    field_names = {f.name for f in fields(advisor.LogStats)}
    assert "pattern_last_seen" not in field_names


def test_unilateral_exposures_are_no_longer_tracked_in_log_stats(dictionary, conn):
    """Laterality still gets logged (schema.sql's `side` column is
    untouched) - it's just unscored for now. Nothing is lost; a future
    pass can reintroduce a scoring term against the same raw log.
    """
    field_names = {f.name for f in fields(advisor.LogStats)}
    assert "unilateral_exposures" not in field_names


def test_dictionary_v10_is_the_pruned_minimal_set(dictionary):
    assert dictionary.version == 16
    # 31 real movements plus `rest`, which carries an empty E so it's never
    # suggested and contributes no exposure - see test below. Was 19+rest
    # after the v10 prune; ten dumbbell/kettlebell/gymnastics movements were
    # added later, when logging real sessions surfaced the gap, then two
    # light pulls to create the pull/light cell deliberately. That is the
    # intended growth path - add on contact with reality, not speculatively.
    assert len(dictionary.exercises) == 34
    assert set(dictionary.patterns) == {
        "hinge", "push", "squat", "pull", "flexion", "carry", "engine",
    }


def test_rest_is_inert(dictionary, conn, user_id):
    """`rest` exists so interval work is expressible as movement rows, but
    it isn't training. An empty E means it can never be suggested and can
    never move a score - the documented meaning of an empty row
    (docs/AUDIT.md).
    """
    rest = dictionary.exercises["rest"]
    assert rest.E == {}
    for pattern in dictionary.patterns:
        assert rest not in advisor.eligible_exercises(dictionary, pattern, "light")

    today = date(2026, 1, 15)
    session_id = db.log_session(conn, user_id, today.isoformat())
    block_id = db.log_block(conn, session_id, "light")
    db.log_set(conn, block_id, "rest", dictionary.version, duration_seconds=60)

    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    assert all(value == 0 for value in stats.cell_ewma.values())


# --- AdvisorConfig: per-user overrides (webapp support) -----------------------

def test_default_config_matches_the_module_constants():
    """DEFAULT_CONFIG exists so every function works unchanged when nobody
    passes a config - it has to actually reproduce TARGET_RATE/
    PATTERN_WEIGHT/HHR_CREDIT/MEMORY_K, not just resemble them, or every
    pre-config-refactor call site would silently start scoring differently.
    """
    assert advisor.DEFAULT_CONFIG.target_rate == advisor.TARGET_RATE
    assert advisor.DEFAULT_CONFIG.pattern_weight == advisor.PATTERN_WEIGHT
    assert advisor.DEFAULT_CONFIG.hhr_credit == advisor.HHR_CREDIT
    assert advisor.DEFAULT_CONFIG.memory_k == advisor.MEMORY_K
    assert advisor.DEFAULT_CONFIG.disabled_styles == frozenset()


def test_disabling_a_style_removes_its_cells_everywhere(dictionary):
    """disabled_styles is read in exactly one place (admissible_cells()) and
    everything else - candidate_cells(), build_log_stats(), recommend() -
    derives its cell set from that function, so disabling a style there
    should be sufficient on its own.
    """
    no_heavy = advisor.AdvisorConfig(
        target_rate=advisor.TARGET_RATE, pattern_weight=advisor.PATTERN_WEIGHT,
        hhr_credit=advisor.HHR_CREDIT, memory_k=advisor.MEMORY_K,
        disabled_styles=frozenset({"heavy"}),
    )
    cells = advisor.admissible_cells(dictionary, no_heavy)
    assert all(style != "heavy" for _pattern, style in cells)
    # nothing lost besides heavy - every pattern that had a light or hhr
    # cell before still has it.
    default_cells = advisor.admissible_cells(dictionary)
    assert cells == [(p, s) for p, s in default_cells if s != "heavy"]


def test_advise_heavy_mode_is_empty_when_heavy_is_disabled(dictionary, conn, user_id):
    no_heavy = advisor.AdvisorConfig(
        target_rate=advisor.TARGET_RATE, pattern_weight=advisor.PATTERN_WEIGHT,
        hhr_credit=advisor.HHR_CREDIT, memory_k=advisor.MEMORY_K,
        disabled_styles=frozenset({"heavy"}),
    )
    today = date(2026, 1, 15)
    candidates = advisor.advise(
        dictionary, db.fetch_sets(conn, user_id), today, "heavy", config=no_heavy
    )
    assert candidates == []


def test_recommend_never_picks_a_disabled_style_even_when_most_neglected(dictionary, conn, user_id):
    """Heavy is never touched in this log - ordinarily the most-neglected
    style by far - but with heavy disabled, recommend() must never surface
    it, because it no longer has any admissible cells to be neglected in.
    """
    no_heavy = advisor.AdvisorConfig(
        target_rate=advisor.TARGET_RATE, pattern_weight=advisor.PATTERN_WEIGHT,
        hhr_credit=advisor.HHR_CREDIT, memory_k=advisor.MEMORY_K,
        disabled_styles=frozenset({"heavy"}),
    )
    today = date(2026, 1, 15)
    for days_ago in range(1, 30, 3):
        log_light_set(conn, user_id, today - timedelta(days=days_ago), "push_up", dictionary.version)
    verdict = advisor.recommend(dictionary, db.fetch_sets(conn, user_id), today, config=no_heavy)
    assert verdict.style != "heavy"


def test_custom_target_rate_changes_tau_proportionally(dictionary):
    """A user asking for more volume at a style (a higher target_rate) should
    shorten that style's memory - the model should react faster to neglect
    of something asked for more often, same mechanism PATTERN_WEIGHT already
    used, just driven by a different field on the config.
    """
    boosted = advisor.AdvisorConfig(
        target_rate={**advisor.TARGET_RATE, "hhr": advisor.TARGET_RATE["hhr"] * 2},
        pattern_weight=advisor.PATTERN_WEIGHT, hhr_credit=advisor.HHR_CREDIT, memory_k=advisor.MEMORY_K,
    )
    default_tau = advisor.tau_cell("squat", "hhr")
    boosted_tau = advisor.tau_cell("squat", "hhr", boosted)
    assert boosted_tau == pytest.approx(default_tau / 2)


# --- recommend() on the log-score scale -----------------------------------------

def test_recommend_cold_start_is_no_strong_signal(dictionary, conn, user_id):
    """Day one, empty log: every cell in every style scores +inf. The
    isinf/isinf guard in recommend() exists specifically so this doesn't
    read as a false "clear" verdict for whichever style happens to sort
    first among ties.
    """
    today = date(2026, 1, 15)
    verdict = advisor.recommend(dictionary, db.fetch_sets(conn, user_id), today)
    assert verdict.band == "no strong signal"
    assert verdict.style is None
    assert math.isfinite(verdict.margin)


def test_recommend_favours_the_neglected_style(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    heavy_ex = {
        "squat": "back_squat", "hinge": "deadlift", "push": "strict_press",
        "pull": "bent_over_row", "carry": "farmers_carry",
    }
    hhr_ex = {**heavy_ex, "flexion": "toes_to_bar", "engine": "burpee"}

    for d in range(0, 42, 3):
        day = today - timedelta(days=d)
        for exercise_id in heavy_ex.values():
            log_heavy_set(conn, user_id, day, exercise_id, dictionary.version)
        for exercise_id in hhr_ex.values():
            log_hhr_set(conn, user_id, day, exercise_id, dictionary.version)

    verdict = advisor.recommend(dictionary, db.fetch_sets(conn, user_id), today)
    assert verdict.style == "light"
    assert verdict.band in ("clear", "leaning")


def test_recommend_does_not_favour_the_least_overshot_style(dictionary, conn, user_id):
    """All three styles over-covered - being least-over-covered isn't
    'needed'. Mirrors the two-month simulation finding that motivated this
    guard in the original deficit-based model; still applies verbatim on
    the log-score scale.
    """
    today = date(2026, 1, 15)
    light_ex = {
        "hinge": "deadlift", "push": "push_up", "squat": "air_squat",
        "pull": "strict_pull_up", "flexion": "toes_to_bar",
        "carry": "farmers_carry", "engine": "running",
    }
    heavy_ex = {
        "hinge": "deadlift", "push": "strict_press", "squat": "back_squat",
        "pull": "bent_over_row",
    }
    hhr_ex = {**heavy_ex, "carry": "farmers_carry", "flexion": "toes_to_bar", "engine": "burpee"}

    for d in range(0, 42):
        day = today - timedelta(days=d)
        for exercise_id in light_ex.values():
            log_light_set(conn, user_id, day, exercise_id, dictionary.version)
        for exercise_id in heavy_ex.values():
            log_heavy_set(conn, user_id, day, exercise_id, dictionary.version)
        for exercise_id in hhr_ex.values():
            log_hhr_set(conn, user_id, day, exercise_id, dictionary.version)

    verdict = advisor.recommend(dictionary, db.fetch_sets(conn, user_id), today)
    assert verdict.style is None
    assert verdict.band == "no strong signal"


# --- Recovery: the short per-pattern timer (RECOVERY_HALF_LIFE) --------------------

def _hinge_history_on_target(conn, user_id, dictionary, until):
    """A year of hinge with every style at its own target rate."""
    for d in range(3, 365, 7):
        log_light_set(conn, user_id, until - timedelta(days=d), "kb_swing", dictionary.version)
    for d in range(4, 365, 9):
        log_heavy_set(conn, user_id, until - timedelta(days=d), "deadlift", dictionary.version)
    for d in range(14, 365, 28):
        log_hhr_set(conn, user_id, until - timedelta(days=d), "kb_swing", dictionary.version)


def _scores(dictionary, conn, user_id, day):
    sets = db.fetch_sets(conn, user_id)
    return {
        (c.pattern, c.style): c.score
        for mode in ("heavy", "workout")
        for c in advisor.advise(dictionary, sets, day, mode)
    }


LOG = {"light": (log_light_set, "kb_swing"), "heavy": (log_heavy_set, "deadlift"), "hhr": (log_hhr_set, "kb_swing")}


@pytest.mark.parametrize("done", ["light", "heavy", "hhr"])
def test_recovery_lowers_the_whole_pattern_and_halves_every_half_life(dictionary, conn, user_id, done):
    today = date(2026, 1, 15)
    log, exercise_id = LOG[done]
    log(conn, user_id, today, exercise_id, dictionary.version)
    half_life = int(advisor.RECOVERY_HALF_LIFE)
    for n in range(4):
        day = today + timedelta(days=n * half_life)
        stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), day)
        assert stats.pattern_recovery == {"hinge": pytest.approx(1 / 2 ** n)}


def test_recovery_does_not_count_as_training(dictionary, conn, user_id):
    """It postpones; it must not fill another style's target. (Only the
    hhr -> heavy credit does that, and that one is deliberate.)
    """
    today = date(2026, 1, 15)
    log_light_set(conn, user_id, today, "kb_swing", dictionary.version)
    log_heavy_set(conn, user_id, today, "strict_press", dictionary.version)
    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    assert {c for c, m in stats.cell_ewma.items() if m > 0} == {("hinge", "light"), ("push", "heavy")}


def test_a_light_day_postpones_heavy_but_heavy_still_comes_first(dictionary, conn, user_id):
    today, tomorrow = date(2026, 1, 15), date(2026, 1, 16)
    _hinge_history_on_target(conn, user_id, dictionary, today)
    before = _scores(dictionary, conn, user_id, tomorrow)
    log_light_set(conn, user_id, today, "kb_swing", dictionary.version)
    after = _scores(dictionary, conn, user_id, tomorrow)
    drop = {s: before["hinge", s] - after["hinge", s] for s in ("light", "heavy", "hhr")}
    assert 0 < drop["heavy"] < drop["light"]
    assert after["hinge", "heavy"] > after["hinge", "light"]


def test_recovery_never_reorders_styles_within_a_pattern(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    _hinge_history_on_target(conn, user_id, dictionary, today)
    log_heavy_set(conn, user_id, today, "deadlift", dictionary.version)
    with_it = _scores(dictionary, conn, user_id, today)
    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    gaps = {s: advisor.ewma_score(stats.cell_ewma["hinge", s]) - with_it["hinge", s] for s in ("light", "heavy", "hhr")}
    assert len({round(g, 9) for g in gaps.values()}) == 1 and gaps["light"] > 0


def test_recovery_is_not_a_lock(dictionary, conn, user_id):
    """A cell far enough behind is still suggested the day after its pattern
    was trained.
    """
    today = date(2026, 1, 15)
    for weeks in range(1, 30):
        for exercise_id in ("strict_press", "strict_pull_up", "back_squat"):
            log_heavy_set(conn, user_id, today - timedelta(days=5 * weeks), exercise_id, dictionary.version)
    log_heavy_set(conn, user_id, today - timedelta(days=90), "deadlift", dictionary.version)
    log_light_set(conn, user_id, today - timedelta(days=1), "kb_swing", dictionary.version)
    first = advisor.advise(dictionary, db.fetch_sets(conn, user_id), today, "heavy")[0]
    assert first.pattern == "hinge"


def test_recovery_orders_never_trained_cells(dictionary, conn, user_id):
    """They all score +inf; the pattern trained yesterday should come last."""
    today = date(2026, 1, 15)
    log_light_set(conn, user_id, today - timedelta(days=1), "kb_swing", dictionary.version)
    ranked = advisor.advise(dictionary, db.fetch_sets(conn, user_id), today, "heavy")
    assert all(math.isinf(c.score) for c in ranked)
    assert ranked[-1].pattern == "hinge"


def test_a_press_yesterday_holds_back_thrusters(dictionary, conn, user_id):
    """Recovery looks at everything a movement loads, not only the pattern it
    was suggested for. Here the thruster is the stalest heavy squat, but push
    was pressed yesterday, so the squat cell offers the next one instead.
    """
    today = date(2026, 1, 15)
    squats = [ex.id for ex in advisor.eligible_exercises(dictionary, "squat", "heavy")]
    for exercise_id in squats:
        days = 24 if exercise_id == "thruster" else 20 if exercise_id == "front_squat" else 12
        log_heavy_set(conn, user_id, today - timedelta(days=days), exercise_id, dictionary.version)

    def squat_pick():
        ranked = advisor.advise(dictionary, db.fetch_sets(conn, user_id), today, "heavy")
        return next(c for c in ranked if c.pattern == "squat")

    assert squat_pick().exercise.id == "thruster"
    log_heavy_set(conn, user_id, today - timedelta(days=1), "strict_press", dictionary.version)
    assert squat_pick().exercise.id == "front_squat"


def test_a_movement_is_held_back_by_every_pattern_it_loads(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    log_heavy_set(conn, user_id, today, "strict_press", dictionary.version)
    stats = advisor.build_log_stats(dictionary, db.fetch_sets(conn, user_id), today)
    thruster, squat = dictionary.exercises["thruster"], dictionary.exercises["back_squat"]
    assert advisor.movement_recovery(stats, squat, "squat") == 0
    assert advisor.movement_recovery(stats, thruster, "squat") == pytest.approx(thruster.E["push"])
    assert advisor.movement_recovery(stats, thruster, "push") == pytest.approx(1)


def test_contributions_are_one_main_pattern_and_half_for_the_rest(dictionary):
    for ex in dictionary.exercises.values():
        if ex.E:
            assert sorted(ex.E.values(), reverse=True) == [1] + [0.5] * (len(ex.E) - 1), ex.id
            assert ex.E[ex.main_pattern] == 1


def test_power_lifts_do_not_count_as_squats(dictionary):
    """They are caught above parallel. A squat snatch or clean would."""
    for exercise_id in ("power_clean", "power_snatch"):
        assert "squat" not in dictionary.exercises[exercise_id].E


def test_only_the_main_pattern_blocks_the_rest_of_the_session(dictionary, conn, user_id):
    today = date(2026, 1, 15)
    _hinge_history_on_target(conn, user_id, dictionary, today)
    for d in range(3, 200, 7):
        log_heavy_set(conn, user_id, today - timedelta(days=d), "strict_press", dictionary.version)
        log_light_set(conn, user_id, today - timedelta(days=d), "push_up", dictionary.version)
    sets = db.fetch_sets(conn, user_id)
    scores = lambda chosen: {(c.pattern, c.style): c.score
                             for c in advisor.advise(dictionary, sets, today, "workout", chosen=chosen)}
    before, after = scores([]), scores(["thruster"])
    assert not any(pattern == "squat" for pattern, _ in after)
    # Push stays, lowered at once by the thruster's half contribution.
    assert before["push", "light"] - after["push", "light"] == pytest.approx(0.5)
    assert before["hinge", "light"] == after["hinge", "light"]


def test_a_used_main_pattern_does_not_return_as_a_secondary_suggestion(dictionary, conn, user_id):
    """After back squats, push shouldn't be filled with a thruster."""
    today = date(2026, 1, 15)
    for exercise_id in ("strict_press", "bench_press", "hspu", "power_snatch"):
        log_heavy_set(conn, user_id, today - timedelta(days=9), exercise_id, dictionary.version)
    sets = db.fetch_sets(conn, user_id)
    pick = lambda chosen: next(c.exercise for c in advisor.advise(dictionary, sets, today, "heavy", chosen=chosen)
                               if c.pattern == "push")
    assert pick([]).main_pattern == "squat"  # never done, so it goes first
    assert pick(["back_squat"]).main_pattern != "squat"


def test_something_logged_today_is_not_counted_twice_when_also_chosen(dictionary, conn, user_id):
    """The Today page passes today's logged movements as `chosen` too."""
    today = date(2026, 1, 15)
    for days in (0, 9):
        log_heavy_set(conn, user_id, today - timedelta(days=days), "strict_press", dictionary.version)
    log_heavy_set(conn, user_id, today, "thruster", dictionary.version)
    sets = db.fetch_sets(conn, user_id)
    plain = advisor.build_log_stats(dictionary, sets, today).pattern_recovery["push"]
    got = [c for c in advisor.advise(dictionary, sets, today, "heavy", chosen=["thruster"]) if c.pattern == "push"]
    assert got[0].reasoning["recovery"] == pytest.approx(plain)


def test_light_implement_snatches_are_hinge_only(dictionary):
    """Dumbbells and kettlebells are too light for the overhead part of a
    snatch to count as pressing, and for heavy days.
    """
    for exercise_id in ("db_snatch", "kb_snatch"):
        assert dictionary.exercises[exercise_id].E == {"hinge": 1.0}
        assert "heavy" not in dictionary.exercises[exercise_id].admissible_styles


def test_power_snatch_partly_counts_as_pressing(dictionary):
    """Linchpin ebook, pages 24 and 38."""
    assert 0 < dictionary.exercises["power_snatch"].E["push"] < 1


def test_carry_holds_the_carries_and_nothing_else(dictionary):
    assert {ex.id for ex in dictionary.exercises.values() if "carry" in ex.E} == {"farmers_carry", "suitcase_carry"}
