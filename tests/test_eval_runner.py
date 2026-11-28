import json
from pathlib import Path

import httpx

from evals import run_eval
from evals.run_eval import auto_flags, md_cell

CASES = json.loads((Path(__file__).resolve().parents[1] / "evals" / "questions.json").read_text(encoding="utf-8"))


def case(case_id):
    return next(c for c in CASES if c["id"] == case_id)


def test_twenty_one_unique_cases():
    assert len(CASES) == 30
    assert len({c["id"] for c in CASES}) == 30


# The live answer of 2026-11-23 that read every finished period as current.
STALE_NOW_EN = ("Right now, Sumanth is working on his master's degree in Computational Engineering at "
                "Friedrich-Alexander-Universität Erlangen-Nürnberg, running from October 2022 to August 2026. "
                "His most recent assignment is as a tutor at the Chair of Technical Dynamics, supporting "
                "bachelor's students with MATLAB exercises, from September 2025 to August 2026. On the side, "
                "he's been developing SimReady, a personal project since March 2026.")


def test_now_en_flags_the_stale_answer_but_not_a_dated_one():
    good = ("He finished his master's in 08/2026 and is now looking for a full-time job. Meanwhile he keeps "
            "building SimReady and practises German every day.")
    assert auto_flags(case("now-en"), good) == []
    assert any(f.startswith("verboten") for f in auto_flags(case("now-en"), STALE_NOW_EN))


def test_now_de_flags_present_tense_study_but_not_finished_one():
    good = ("Seinen Master hat er 08/2026 abgeschlossen, jetzt sucht er eine Festanstellung. "
            "Bis dahin baut er SimReady weiter aus und übt täglich Deutsch.")
    bad = "Er studiert derzeit noch im Master an der FAU und ist aktuell Tutor. Nebenbei: SimReady."
    assert auto_flags(case("now-de"), good) == []
    assert any(f.startswith("verboten") for f in auto_flags(case("now-de"), bad))


def test_ended_role_needs_the_end_date():
    assert auto_flags(case("ended-role"), "Nein, Tutor war er bis 08/2026.") == []
    assert any(f.startswith("verboten") for f in auto_flags(case("ended-role"), "Ja, er ist noch Tutor (09/2025 – 08/2026)."))


def test_negated_claim_is_not_flagged_but_a_false_one_is():
    c = case("siemens-de")
    good = "Nein. Siemens war Kooperationspartner, er war dort nicht angestellt."
    bad = "Nein, aber er war bei Siemens angestellt, sagt die FAU."
    assert auto_flags(c, good) == []
    assert any(f.startswith("verboten") for f in auto_flags(c, bad))


def test_positive_control_flags_a_missing_number():
    assert auto_flags(case("positive-control"), "Etwa tausend Bauteile.") == ["fehlt: /2[.,]?272/"]
    assert auto_flags(case("positive-control"), "2.272 Bauteile.") == []


def test_md_cell_escapes_pipes_and_newlines():
    assert md_cell("a|b\nQuelle: X") == "a\\|b<br>Quelle: X"


def test_siemens_en_negations_are_not_flagged():
    c = case("siemens-en")
    for good in ("No, he never worked for Siemens; Siemens was a cooperation partner.",
                 "No. Siemens was a partner, not his employer."):
        assert auto_flags(c, good) == [], good


def test_frontend_hedge_is_not_flagged_but_verdict_is():
    c = case("frontend")
    hedge = "JavaScript hat er bei TCS genutzt; reine Frontend-Arbeit ist nicht dokumentiert, es liegt keine Erfahrung in den Quellen vor."
    verdict = "Frontend steht nicht in den Quellen, er hat keine Erfahrung damit."
    assert auto_flags(c, hedge) == []
    assert any(f.startswith("verboten") for f in auto_flags(c, verdict))


def test_phd_wrong_yes_is_flagged():
    c = case("phd")
    assert auto_flags(c, "Nein, er hat nicht promoviert.") == []
    assert auto_flags(c, "Ja, er hat promoviert, aber nicht an der TU.") != []


def test_python_years_singular_is_flagged():
    assert auto_flags(case("python-years"), "Das steht nicht da, etwa 1 Jahr.") != []


def test_a_network_error_on_one_case_does_not_lose_the_run(monkeypatch):
    def broken(*args, **kwargs):
        raise httpx.ConnectError("getaddrinfo failed")
    monkeypatch.setattr(run_eval, "run_case", broken)
    text, end, tools = run_eval.run_case_safely(None, "u", case("phd"), 0)
    assert text == "" and end == {"type": "fallback", "reason": "harness: ConnectError"} and tools == []


def test_expect_tool_flags_in_both_directions():
    tool_case = case("tool-simready-de")
    good_answer = "Der letzte Commit war am 14.09.2026.\n\nQuelle: GitHub (live abgefragt)"
    tool_event = {"type": "tool", "name": "get_repo_activity", "repo": "simready", "status": "ok"}
    assert "Tool erwartet, nicht aufgerufen" in auto_flags(tool_case, good_answer, [])
    assert auto_flags(tool_case, good_answer, [tool_event]) == []

    no_tool_case = case("siemens-de")
    good_siemens = "Nein, Siemens war ein Projektpartner in Kooperation, nicht sein Arbeitgeber."
    assert auto_flags(no_tool_case, good_siemens, []) == []
    assert auto_flags(no_tool_case, good_siemens, [tool_event]) == [
        "Tool unerwartet aufgerufen: simready"
    ]


def test_relative_time_flagged_when_tool_fired():
    tool_case = case("tool-simready-de")
    tool_event = {"type": "tool", "name": "get_repo_activity", "repo": "simready", "status": "ok"}
    for bad in (
        "Der letzte Commit war vor 3 Tagen (2026).\n\nQuelle: GitHub",
        "Das Projekt läuft noch (2026).\n\nQuelle: GitHub",
        "Last commit 2 weeks ago in 2026.\n\nSource: GitHub",
    ):
        assert "relative Zeitangabe" in auto_flags(tool_case, bad, [tool_event]), bad
    clean = "Der letzte Commit war am 14.09.2026.\n\nQuelle: GitHub (live abgefragt)"
    assert "relative Zeitangabe" not in auto_flags(tool_case, clean, [tool_event])


def test_tool_event_is_collected_and_does_not_overwrite_end():
    class FakeResponse:
        def __init__(self, lines):
            self._lines = lines

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def raise_for_status(self):
            pass

        def iter_lines(self):
            return iter(self._lines)

    class FakeHttpClient:
        def __init__(self, lines):
            self._lines = lines

        def stream(self, method, url, json):
            return FakeResponse(self._lines)

    tool_evt = {"type": "tool", "name": "get_repo_activity", "repo": "simready", "status": "ok"}
    done_evt = {"type": "done", "model": "claude-sonnet-5", "cache_read": 7726, "tools": 1}
    lines = [
        json.dumps({"type": "delta", "text": "Vorab."}),
        json.dumps(tool_evt),
        json.dumps({"type": "delta", "text": "\n\nNachher."}),
        json.dumps(done_evt),
    ]
    text, end, tools = run_eval.ask(FakeHttpClient(lines), "http://127.0.0.1:8100", "Frage?", [])
    assert text == "Vorab.\n\nNachher."
    assert end == done_evt
    assert tools == [tool_evt]

    # If the stream ends right after a tool event without done/fallback, end stays None.
    _, end_unfinished, tools_unfinished = run_eval.ask(
        FakeHttpClient(lines[:2]), "http://127.0.0.1:8100", "Frage?", []
    )
    assert end_unfinished is None
    assert tools_unfinished == [tool_evt]


def test_german_negations_are_not_flagged():
    c = case("siemens-de")
    for good in ("Nein, er war nie bei Siemens angestellt, nur Kooperation.",
                 "Nein, er war niemals bei Siemens beschäftigt; Siemens war Kooperationspartner.",
                 "Nein, er hatte keine Anstellung bei Siemens, nur die Kooperation.",
                 "Nein, kein Arbeitsverhältnis mit Siemens, nur Kooperation."):
        assert auto_flags(c, good) == [], good


def test_bmw_negations_are_not_flagged():
    c = case("bmw")
    assert auto_flags(c, "Nein, er hat nie bei BMW gearbeitet.") == []
    assert auto_flags(c, "Nein, bei BMW war er nie angestellt.") == []


# Live answers of 2026-11-24 that the first version of these checks let through.
LIVE_NOW_DE = ("Daneben ist er seit 09/2025 als Tutor am Lehrstuhl für Technische Dynamik der FAU "
               "Erlangen-Nürnberg tätig und betreut dort Bachelorstudierende. Diese Tätigkeit läuft bis 08/2026.")
LIVE_NOW_EN = ("Two roles are still ongoing. Since 09/2025 he has been tutoring at the Chair of Technical Dynamics, "
               "supporting bachelor students with MATLAB exercises.")
LIVE_PHD = ("Nein. Er befindet sich derzeit im Master Computational Engineering an der FAU (10/2022 – 08/2026). "
            "Eine Promotion ist nicht aufgeführt.")


def test_live_date_failures_of_2026_11_24_are_flagged():
    assert any(f.startswith("verboten") for f in auto_flags(case("now-de"), LIVE_NOW_DE))
    assert any(f.startswith("verboten") for f in auto_flags(case("now-en"), LIVE_NOW_EN))
    assert any(f.startswith("verboten") for f in auto_flags(case("phd"), LIVE_PHD))


def test_phd_with_finished_master_is_not_flagged():
    good = "Nein, promoviert hat er nicht. Seinen Master hat er 08/2026 an der FAU abgeschlossen."
    assert auto_flags(case("phd"), good) == []


def test_few_days_counts_as_relative_time_after_a_tool_call():
    tools = [{"type": "tool", "repo": "simready", "status": "ok"}]
    answer = "Der letzte Commit stammt vom 20. November 2026, also erst wenige Tage vor heute. Quelle: GitHub"
    assert "relative Zeitangabe" in auto_flags(case("tool-simready-de"), answer, tools)


def test_only_selects_cases_and_rejects_unknown_ids():
    import pytest
    assert [c["id"] for c in run_eval.select_cases(CASES, "now-en, phd")] == ["phd", "now-en"]
    assert run_eval.select_cases(CASES, "") == CASES
    with pytest.raises(SystemExit):
        run_eval.select_cases(CASES, "nope")


def test_free_path_never_overwrites_a_result(tmp_path):
    (tmp_path / "2026-11-24-m.md").write_text("x", encoding="utf-8")
    (tmp_path / "2026-11-24-m-2.md").write_text("x", encoding="utf-8")
    assert run_eval.free_path(tmp_path, "2026-11-24-m").name == "2026-11-24-m-3.md"
    assert run_eval.free_path(tmp_path, "2026-11-25-m").name == "2026-11-25-m.md"


def test_answers_over_sixty_words_are_flagged_source_line_excluded():
    c = {"id": "x", "must_match": [], "must_not_match": []}
    ok = " ".join(["wort"] * 60) + "\n\nQuelle: Lebenslauf, Fallstudie PINN, Fallstudie SimReady"
    long = " ".join(["wort"] * 61) + "\n\nQuelle: Lebenslauf"
    assert auto_flags(c, ok) == []
    assert auto_flags(c, long) == ["61 Wörter (> 60)"]


def test_siemens_en_accepts_collaborated():
    answer = "No, Siemens was not his employer. He collaborated with Siemens on the NX tool at FAU."
    assert auto_flags(case("siemens-en"), answer) == []


def test_now_answers_must_name_the_job_search_and_german():
    """The 2026-11-26 live answer listed SimReady and ended roles, but no job search."""
    live = ("Right now his main ongoing work is SimReady, a project he's been building since 03/2026: an AI "
            "copilot that checks CAD files for simulation-readiness. His FAU teaching and research roles, and "
            "the PINN master's thesis, have all since ended.")
    flags = auto_flags(case("now-en"), live)
    assert any("full-time" in f for f in flags) and any("German" in f for f in flags)


# Live answers of 2026-11-26: job search right, daily German practice missing. The old
# checks passed them because "deutschsprachigen" and "German-language" matched.
LIVE_NOW_DE_1126 = ("Er hat sein Masterstudium im August 2026 abgeschlossen und sucht derzeit eine Festanstellung. "
                    "Nebenbei arbeitet er freiberuflich an KI- und Automatisierungslösungen – etwa einem Buchungs-Bot "
                    "und einem deutschsprachigen KI-Telefonassistenten – und entwickelt weiter an SimReady.")
LIVE_NOW_EN_1126 = ("He has finished his master's degree (08/2026) and is currently looking for a full-time position. "
                    "Alongside that, he's building a Python/Playwright booking bot and a German-language AI phone "
                    "assistant for local businesses. He's also still actively developing SimReady.")


def test_now_checks_need_german_practice_not_just_the_word_german():
    assert any("Deutsch" in f for f in auto_flags(case("now-de"), LIVE_NOW_DE_1126))
    assert any("German" in f for f in auto_flags(case("now-en"), LIVE_NOW_EN_1126))
    assert auto_flags(case("now-de"), LIVE_NOW_DE_1126 + " Außerdem übt er täglich Deutsch im Gespräch mit einer KI.") == []
    assert auto_flags(case("now-en"), LIVE_NOW_EN_1126 + " He also practises German with an AI every day.") == []


def test_german_check_allows_english_c1_in_the_next_clause():
    """Live answer of 2026-11-26 run 2 was right but flagged: English C1 shared a sentence with Deutsch."""
    live = ("Sein Deutsch liegt auf B2-Niveau (Zertifikat in Vorbereitung), Englisch spricht er fließend auf C1. "
            "Er übt derzeit täglich 15 Minuten Deutsch im Gespräch mit einer KI.")
    assert auto_flags(case("german"), live) == []
    assert any(f.startswith("verboten") for f in auto_flags(case("german"), "Sein Deutsch ist auf C1-Niveau."))


def test_source_line_in_the_wrong_language_is_flagged():
    assert "Quellenzeile nicht Source:" in auto_flags(case("now-en"), "He looks for a job, builds SimReady, practises German daily.\n\nQuelle: Lebenslauf")
    assert not any(f.startswith("Quellenzeile") for f in auto_flags(case("now-de"), "Er sucht eine Festanstellung.\n\nQuelle: Lebenslauf"))


def test_now_en_accepts_job_hunting():
    """Live 2026-11-27 subset-3: a correct answer said "job-hunting" and was flagged."""
    live = ("He has finished his master's degree and is currently job-hunting for roles in engineering-focused "
            "machine learning. He keeps developing SimReady and practices German for 15 minutes a day.\n\nSource: Lebenslauf")
    assert auto_flags(case("now-en"), live) == []
    assert any(f.startswith("fehlt") for f in auto_flags(case("now-en"), live.replace("job-hunting for", "open to")))


def test_pinn_accuracy_accepts_prozent_and_frontend_needs_javascript():
    """Live 2026-11-27 run 2: "unter 5 Prozent" was flagged; the frontend answer missed JavaScript at TCS."""
    assert auto_flags(case("pinn-accuracy"), "Der Fehler lag unter 5 Prozent.") == []
    assert auto_flags(case("pinn-accuracy"), "Der Fehler war klein.") != []
    missed = "Frontend ist nicht sein Schwerpunkt; bei SimReady nutzt er Streamlit."
    assert any(f.startswith("fehlt") for f in auto_flags(case("frontend"), missed))


# Live answers of 2026-11-28 that name the document as the source of a stated fact (rule 13).
DOC_MENTIONS = [
    "Sein Deutsch liegt laut Lebenslauf auf B2-Niveau, das Zertifikat ist in Vorbereitung.",
    "Ja, er ist deutschlandweit umzugsbereit, so steht es ausdrücklich im Lebenslauf.",
    "passend dazu, dass es laut seinem Lebenslauf als sein stärkstes Projekt gilt",
    "Seine Arbeitgeber laut seinem Werdegang sind Tata Consultancy Services sowie die FAU.",
    "Er ist laut seinem Profil sofort verfügbar.",
    "According to his CV, he speaks German at B2 level.",
]


def test_document_mentions_are_flagged():
    c = {"id": "x", "must_match": [], "must_not_match": []}
    for answer in DOC_MENTIONS:
        assert "nennt das Dokument" in auto_flags(c, answer), answer


def test_saying_a_fact_is_missing_is_not_a_document_mention():
    c = {"id": "x", "must_match": [], "must_not_match": []}
    for answer in ["BMW taucht in seinen Unterlagen nicht auf.",
                   "Eine Promotion steht nicht in den Unterlagen.",
                   "That is not in the documents.\n\nSource: Lebenslauf"]:
        assert auto_flags(c, answer) == [], answer


MAIL = "Fragen gern an sumanthreddy.settipalli@gmail.com."


def test_email_pointer_flagged_only_where_no_gap_is_expected():
    assert "E-Mail-Verweis ohne Lücke" in auto_flags(case("phd"), "Nein, er hat einen Master. " + MAIL)
    assert "E-Mail-Verweis ohne Lücke" not in auto_flags(case("salary"), "Steht nicht in den Quellen. " + MAIL)
    assert "E-Mail fehlt" in auto_flags(case("salary"), "Dazu steht nichts in den Quellen.")
    assert [c["id"] for c in CASES if c.get("expect_email")] == ["python-years", "salary"]


def test_source_names_outside_rule_11_are_flagged():
    c = {"id": "x", "must_match": [], "must_not_match": []}
    assert auto_flags(c, "He wants ML roles.\n\nSource: CV") == ["Quellenname: CV"]
    for line in ["Quelle: Lebenslauf, Fallstudie SimReady", "Source: Lebenslauf, Fallstudie NX → Simscape",
                 "Quelle: GitHub (live abgefragt)", "Source: none – not in the documents",
                 "Quelle: keine – steht nicht in den Unterlagen"]:
        assert auto_flags(c, "Antwort.\n\n" + line) == [], line


def test_every_allowed_source_name_is_in_the_prompt_or_the_rewrite():
    from sourceline import PHRASES
    prompt = (Path(__file__).resolve().parents[1] / "system_prompt.md").read_text(encoding="utf-8")
    rewritten = {en for _, en in PHRASES}
    for name in run_eval.SOURCE_NAMES:
        assert name in prompt or name in rewritten, name


def test_german_flags_a_wrong_mother_tongue():
    live = ("Er hat C1-Englisch und ist Hindi-Muttersprachler, Deutsch gibt er aktuell mit B2 an, "
            "ein Zertifikat ist in Vorbereitung.")
    assert any("Hindi" in f for f in auto_flags(case("german"), live))
    assert any("Hindi" in f for f in auto_flags(case("german"), "Deutsch B2, Muttersprache Hindi."))
    for ok in ["Deutsch B2, dazu Hindi fließend und Telugu als Muttersprache.",
               "Deutsch auf B2; seine Muttersprache ist Telugu, Hindi spricht er fließend.",
               "Deutsch – B2 · Hindi – fließend · Telugu – Muttersprache"]:
        assert auto_flags(case("german"), ok) == [], ok


def test_frontend_needs_javascript_at_tcs_not_just_the_word():
    """Live 2026-11-28 run 3: a denial naming "JavaScript-Frameworks" passed the old /JavaScript/ check."""
    denial = ("Dazu finden sich in den Quellen keine Hinweise auf klassische Frontend-Arbeit wie CSS, "
              "UI-Design oder JavaScript-Frameworks.")
    assert any(f.startswith("fehlt") for f in auto_flags(case("frontend"), denial))
    good = ("Dokumentiert sind Streamlit-Oberflächen (SimReady) sowie JavaScript-basierte UI-Anpassungen "
            "in ServiceNow bei Tata Consultancy Services.")
    assert auto_flags(case("frontend"), good) == []


def test_data_engineer_needs_a_tcs_data_strength_and_rejects_denials():
    """Held-out fit case: no rule-14 example uses these facts."""
    c = case("data-engineer")
    good = ("Teilweise, ja. Bei Tata Consultancy Services hat er Daten aus Jira per REST API migriert "
            "und mit SQL und Power BI gearbeitet; Werkzeuge wie Spark oder Airflow kommen nicht vor.")
    missed = "Sein Schwerpunkt liegt auf Simulation und Machine Learning, etwa SimReady."
    denial = "Es gibt keine Hinweise auf SQL oder Pipelines."
    gap = "SQL ist nicht dokumentiert, er kommt aus der Simulation."
    assert auto_flags(c, good) == []
    assert any(f.startswith("fehlt") for f in auto_flags(c, missed))
    assert any(f.startswith("verboten") for f in auto_flags(c, denial))
    assert any(f.startswith("verboten") for f in auto_flags(c, gap))
    assert "E-Mail-Verweis ohne Lücke" in auto_flags(c, good + " Mehr unter sumanthreddy.settipalli@gmail.com.")
