"""Unit tests for the pure helpers of ``scripts/forms_measure.py`` (plan 37-02).

The script is not a package module, so it is loaded from its file path, the same way
``tests/unit/test_tasks_measure.py`` loads the measuring script of phase 32. Nothing here
talks to a network, to Docker or to Nextcloud.

Pinned down are only the helpers whose mistakes would silently falsify the reference
measurement FORM-01: the rights hypothesis of 37-RESEARCH.md itself, the verdict that
decides whether a cell saw more than the hypothesis allows, the row arithmetic of one
submissions page, the number of requests a creation chain costs, the two closed key lists
of the PATCH calls, the OCS envelope, and the protocol lines, which must never be able to
carry an answer text, a form hash or a token.

Every test carries its counter-check: the planted case that has to come out differently.
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "forms_measure.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("forms_measure", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["forms_measure"] = module
    spec.loader.exec_module(module)
    return module


measure = _load()


# --- the rights hypothesis itself ---------------------------------------------------------------


def test_expected_matrix_pins_the_three_cells_the_plan_names() -> None:
    """``subself`` sees its own answer, ``sub`` none, and an admin without a share nothing."""
    assert measure.EXPECTED_MATRIX[("submissions", "F1", "subself")] == measure.Expectation(200, 1)
    assert measure.EXPECTED_MATRIX[("submissions", "F1", "sub")] == measure.Expectation(403, 0)
    assert measure.EXPECTED_MATRIX[("form", "F1", "admin")] == measure.Expectation(403, 0)
    # Counter-check: the owner of the same form is the positive control and sees all three.
    assert measure.EXPECTED_MATRIX[("submissions", "F1", "owner")] == measure.Expectation(200, 3)


def test_an_anonymous_form_hides_its_submissions_even_from_the_account_that_sent_one() -> None:
    """What plan 37-03 measured on NC 34, against the table of 37-RESEARCH.md.

    An answer to an anonymous form belongs to no account, so the submitting account cannot be
    told apart from any other and the route refuses it. Opening the form itself is a different
    right and stays granted, which is the counter-check that this is not a blanket refusal.
    """
    assert measure.EXPECTED_MATRIX[("submissions", "F5", "subself")] == measure.Expectation(403, 0)
    assert measure.EXPECTED_MATRIX[("form", "F5", "subself")] == measure.Expectation(200, 1)
    # Positive control: the owner of the same anonymous form still sees the one answer.
    assert measure.EXPECTED_MATRIX[("submissions", "F5", "owner")] == measure.Expectation(200, 1)


def test_expected_matrix_covers_every_form_and_role_of_the_research_table() -> None:
    for route in ("form", "submissions"):
        for form in measure.FORMS:
            for role in measure.ROLES:
                assert (route, form, role) in measure.EXPECTED_MATRIX, (route, form, role)
    for route in ("forms_owned", "forms_shared"):
        for role in measure.ROLES:
            assert (route, measure.FORM_ANY, role) in measure.EXPECTED_MATRIX, (route, role)
    # Counter-check: a role the hypothesis does not know has no cell at all.
    assert ("form", "F1", "nobody") not in measure.EXPECTED_MATRIX


def test_expected_matrix_lists_the_shared_forms_by_label() -> None:
    """``?type=shared`` is a list: the hypothesis names which forms, not only how many."""
    shared_res = measure.EXPECTED_MATRIX[("forms_shared", measure.FORM_ANY, "res")]
    assert set(shared_res.forms) == {"F1", "F3", "F4"}
    assert shared_res.count == 3
    # Counter-check: an account without any share only ever sees the form shown to all.
    shared_foreign = measure.EXPECTED_MATRIX[("forms_shared", measure.FORM_ANY, "foreign")]
    assert set(shared_foreign.forms) == {"F3"}


def test_expected_list_fields_keep_the_cosmetic_results_right_apart() -> None:
    """Pitfall 2: the list answer hangs ``results`` on an account that submitted itself."""
    subself = measure.EXPECTED_LIST_FIELDS[("F1", "subself")]
    assert "results" in subself.permissions
    assert subself.submission_count == 1
    # Counter-check: the same right on ``res`` comes from the share and counts all three.
    assert measure.EXPECTED_LIST_FIELDS[("F1", "res")].submission_count == 3
    # Counter-check: an account that never submitted has no count at all.
    assert measure.EXPECTED_LIST_FIELDS[("F1", "sub")].submission_count is None


# --- compare_cell ------------------------------------------------------------------------------


def test_compare_cell_calls_an_equal_cell_the_same() -> None:
    expected = measure.Expectation(200, 3)
    assert measure.compare_cell(expected, measure.Observation(200, 3)) == measure.VERDICT_SAME
    # Counter-check: one answer more is not the same.
    assert measure.compare_cell(expected, measure.Observation(200, 4)) != measure.VERDICT_SAME


def test_compare_cell_calls_data_where_a_refusal_was_expected_more_sight() -> None:
    expected = measure.Expectation(403, 0)
    assert measure.compare_cell(expected, measure.Observation(200, 2)) == measure.VERDICT_MORE
    # Access alone is already more sight, even with an empty answer.
    assert measure.compare_cell(expected, measure.Observation(200, 0)) == measure.VERDICT_MORE
    # Counter-check: the refusal itself is the hypothesis.
    assert measure.compare_cell(expected, measure.Observation(403, 0)) == measure.VERDICT_SAME


def test_compare_cell_calls_a_higher_count_more_sight() -> None:
    expected = measure.Expectation(200, 1)
    assert measure.compare_cell(expected, measure.Observation(200, 3)) == measure.VERDICT_MORE
    # Counter-check: fewer answers than expected are a finding, but never a security one.
    assert measure.compare_cell(expected, measure.Observation(200, 0)) == measure.VERDICT_LESS


def test_compare_cell_reads_the_form_labels_of_a_list_cell() -> None:
    expected = measure.Expectation(200, 1, ("F3",))
    assert (
        measure.compare_cell(expected, measure.Observation(200, 2, ("F3", "F1")))
        == measure.VERDICT_MORE
    )
    assert measure.compare_cell(expected, measure.Observation(200, 0, ())) == measure.VERDICT_LESS
    # Counter-check: the same labels in another order are the same sight.
    assert (
        measure.compare_cell(
            measure.Expectation(200, 2, ("F1", "F3")), measure.Observation(200, 2, ("F3", "F1"))
        )
        == measure.VERDICT_SAME
    )


def test_compare_cell_calls_a_refusal_where_data_was_expected_less_sight() -> None:
    expected = measure.Expectation(200, 3)
    assert measure.compare_cell(expected, measure.Observation(403, 0)) == measure.VERDICT_LESS
    # Two refusals are the same sight; which one it was stays in the line, not in the verdict.
    assert (
        measure.compare_cell(measure.Expectation(403, 0), measure.Observation(404, 0))
        == measure.VERDICT_SAME
    )


# --- pages, requests and the two key lists ------------------------------------------------------


def test_submissions_page_expectation_counts_the_rows_of_one_page() -> None:
    assert measure.submissions_page_expectation(total=25, limit=10, offset=20) == 5
    assert measure.submissions_page_expectation(total=25, limit=10, offset=0) == 10
    # Counter-check: an offset behind the end is an empty page, never a negative number.
    assert measure.submissions_page_expectation(total=25, limit=10, offset=30) == 0


def test_clamped_limit_follows_the_server() -> None:
    assert measure.clamped_limit(0) == 1
    assert measure.clamped_limit(5000) == measure.SUBMISSIONS_LIMIT_MAX
    assert measure.clamped_limit(None) is None
    # Counter-check: a limit inside the range is passed through untouched.
    assert measure.clamped_limit(10) == 10


def test_submissions_page_expectation_without_a_limit_is_every_answer() -> None:
    assert measure.submissions_page_expectation(total=25, limit=None, offset=0) == 25
    # Counter-check: the clamp to 1 makes a page of one row out of ``limit=0``.
    assert measure.submissions_page_expectation(total=25, limit=0, offset=0) == 1


def test_create_request_count_is_two_plus_questions_plus_required_plus_options() -> None:
    ten_required_choices = [
        measure.QuestionSpec(kind="dropdown", required=True, options=("a", "b")) for _ in range(10)
    ]
    assert measure.create_request_count(ten_required_choices) == 32
    # Counter-check: ten plain questions without options and without a required flag cost 12.
    plain = [measure.QuestionSpec(kind="short") for _ in range(10)]
    assert measure.create_request_count(plain) == 12


def test_form_pairs_carries_only_title_and_description() -> None:
    assert measure.form_pairs(title="t", description="d") == {"title": "t", "description": "d"}
    assert measure.form_pairs(title="t") == {"title": "t"}
    # Counter-check: no other key is expressible, there is no keyword catch-all.
    with pytest.raises(TypeError):
        measure.form_pairs(title="t", access={"permitAllUsers": True})  # type: ignore[call-arg]


def test_question_pairs_carries_only_the_required_flag() -> None:
    assert measure.question_pairs(is_required=True) == {"isRequired": True}
    assert measure.question_pairs() == {}
    # Counter-check: the generic setter of Forms is not reachable from this program.
    with pytest.raises(TypeError):
        measure.question_pairs(is_required=True, ownerId="other")  # type: ignore[call-arg]


def test_patch_body_wraps_the_pairs_the_way_forms_expects_them() -> None:
    assert measure.patch_body({"title": "t"}) == {"keyValuePairs": {"title": "t"}}
    # Counter-check: an empty pair set is refused instead of sending a PATCH that sets nothing.
    with pytest.raises(ValueError, match="keyValuePairs"):
        measure.patch_body({})


# --- the OCS envelope ---------------------------------------------------------------------------


def test_parse_envelope_reads_the_statuscode_and_the_data() -> None:
    status, data = measure.parse_envelope(
        b'{"ocs": {"meta": {"status": "ok", "statuscode": 200}, "data": [{"id": 7}]}}'
    )
    assert status == 200
    assert data == [{"id": 7}]


def test_parse_envelope_refuses_html_and_a_missing_envelope() -> None:
    with pytest.raises(measure.spike.RunFailed):
        measure.parse_envelope(b"<!DOCTYPE html>\n<html><body>Login</body></html>")
    with pytest.raises(measure.spike.RunFailed):
        measure.parse_envelope(b'{"id": 7}')
    # Counter-check: the same reader takes the envelope of an error answer.
    status, _ = measure.parse_envelope(b'{"ocs": {"meta": {"statuscode": 403}, "data": []}}')
    assert status == 403


# --- the protocol lines -------------------------------------------------------------------------


def test_cell_line_is_markers_numbers_and_ids_only() -> None:
    line = measure.cell_line(
        instance="nc34",
        forms_version="5.4.4",
        mode="basic",
        route="submissions",
        form="F1",
        role="subself",
        status=200,
        count=1,
        verdict=measure.VERDICT_SAME,
    )
    assert line == (
        "MATRIX nc34 forms=5.4.4 modus=basic route=submissions form=F1 rolle=subself "
        "status=200 anzahl=1 urteil=GLEICH"
    )
    assert line.isascii()


def test_marker_hit_answers_yes_or_no_without_returning_the_text() -> None:
    payload = {"answers": [{"text": "p37-abc123 secret prose"}]}
    assert measure.marker_hit(payload, "p37-abc123") == "ja"
    assert measure.marker_hit(payload, "p37-zzz999") == "nein"
    # Counter-check: the answer never carries the payload itself.
    assert "prose" not in measure.marker_hit(payload, "p37-abc123")


def test_ui_cell_line_names_the_page_and_stays_ascii() -> None:
    line = measure.ui_cell_line(
        instance="nc35",
        forms_version="5.4.4",
        form="F1",
        role="sub",
        api=measure.Observation(403, 0),
        page=None,
        verdict=measure.VERDICT_SAME,
    )
    assert line == (
        "OBERFLAECHE nc35 forms=5.4.4 form=F1 rolle=sub api=403/0 seite=keine urteil=GLEICH"
    )
    assert line.isascii()


def test_label_of_title_reads_the_label_out_of_the_marker_title() -> None:
    assert measure.label_of_title("p37-F1-9f3a") == "F1"
    # Counter-check: a form of the instance that is not ours has no label.
    assert measure.label_of_title("Mitarbeiterbefragung 2026") is None
    assert measure.label_of_title("p37-forms") is None


# --- the surface against the API ----------------------------------------------------------------


def test_ui_expectation_is_none_where_the_api_refuses() -> None:
    assert measure.ui_expectation("F1", "sub") is None
    assert measure.ui_expectation("F1", "subself") == 1
    # Counter-check: the owner sees every answer on the page.
    assert measure.ui_expectation("F1", "owner") == 3


def test_compare_ui_calls_an_api_above_the_page_more_sight() -> None:
    assert measure.compare_ui(measure.Observation(200, 3), 1) == measure.VERDICT_MORE
    assert measure.compare_ui(measure.Observation(200, 0), None) == measure.VERDICT_MORE
    # Counter-check: the same number on both sides is the goal of the whole measurement.
    assert measure.compare_ui(measure.Observation(200, 3), 3) == measure.VERDICT_SAME
    # Counter-check: a page that shows more than the API is a finding, but no security one.
    assert measure.compare_ui(measure.Observation(200, 1), 3) == measure.VERDICT_LESS
    assert measure.compare_ui(measure.Observation(403, 0), 2) == measure.VERDICT_LESS
    assert measure.compare_ui(measure.Observation(403, 0), None) == measure.VERDICT_SAME


def test_parse_compare_line_reads_the_filled_row_and_drops_the_url() -> None:
    row = measure.parse_compare_line(
        "VERGLEICH form=F1 rolle=res api=200/3 seite=3 url=http://127.0.0.1:8081/x/abc/results"
    )
    assert row is not None
    assert (row.form, row.role, row.api.status, row.api.count, row.page) == ("F1", "res", 200, 3, 3)
    assert not hasattr(row, "url")
    # A row nobody filled in is not a measurement.
    assert measure.parse_compare_line("VERGLEICH form=F1 rolle=res api=200/3 seite=? url=x") is None
    # Counter-check: a page without results is a value of its own, not a missing one.
    empty = measure.parse_compare_line("VERGLEICH form=F2 rolle=sub api=403/0 seite=keine url=x")
    assert empty is not None
    assert empty.page is None
    # Counter-check: any other line of the file is ignored.
    assert measure.parse_compare_line("# instanz=nc34 forms=5.4.4") is None


# --- steps, routes and the gates ----------------------------------------------------------------


def test_every_step_stands_in_the_cleanup_table() -> None:
    assert set(measure.STEP_CLEANUP) == set(measure.STEPS)
    for step in measure.STATE_STEPS:
        assert measure.STEP_CLEANUP[step] != "keine", step
    # Counter-check: a step that changes nothing says so instead of claiming a cleanup.
    assert measure.STEP_CLEANUP["baseline"] == "keine"


def test_read_routes_carry_no_route_this_connector_may_never_speak() -> None:
    forbidden = ("/share", "/token", "/export", "file" + "Format", "from" + "Id", "newOrder")
    for name, route in measure.READ_ROUTES.items():
        for needle in forbidden:
            assert needle not in route, (name, needle)
    # Counter-check: the same check catches a planted route.
    planted = {**measure.READ_ROUTES, "planted": "/forms/{form_id}/shares"}
    assert any(needle in route for route in planted.values() for needle in forbidden)


def test_the_measurement_uses_no_forms_or_ocs_code_of_the_connector() -> None:
    """R9: the counter-proof must not be the pattern of the implementation."""
    source = _SCRIPT.read_text(encoding="utf-8")
    needles = (
        "from mcp_connector.tools",
        "clients import forms",
        "clients.forms",
        "nextcloud.clients import ocs",
    )
    for needle in needles:
        assert needle not in source, needle
    # Counter-check: the same check catches a planted import.
    assert any(needle in source + "\nclients.forms\n" for needle in needles)
    # The program speaks OCS itself, with the header Forms demands.
    assert "OCS-APIRequest" in source


def test_own_containers_matches_by_prefix() -> None:
    lines = [
        "nc-mcp-exapp-nc nextcloud:34.0.3-apache 0.4%",
        "nc_app_mcp_connector ghcr.io/street1983nk/x 0.1%",
        "avs-whisper some/image 93.0%",
    ]
    own = measure.own_containers(lines, ("nc-mcp-exapp-", "nc_app_mcp_connector"))
    assert own == {"nc-mcp-exapp-nc", "nc_app_mcp_connector"}
    # Counter-check: the foreign run stays foreign and is reported by the gate of the spike.
    assert measure.spike.foreign_runs(lines, own) == ["avs-whisper some/image 93.0%"]


def test_candidate_ips_parses_the_inspect_output() -> None:
    found = measure.candidate_ips("172.18.0.1 172.18.0.7\n")
    assert found == ("127.0.0.1", "172.18.0.1", "172.18.0.7")
    # Counter-check: an empty inspect output still resets the loopback address.
    assert measure.candidate_ips("") == ("127.0.0.1",)


def test_the_secret_scan_catches_a_planted_token() -> None:
    """Every protocol line goes through this scan before ``write_protocol`` writes it."""
    secrets = {"APP_SECRET": "p37-planted-0123456789"}
    hit = measure.spike.scan_for_secrets(
        {"protokoll": "MATRIX nc34 token=p37-planted-0123456789"}, secrets
    )
    assert hit
    assert "APP_SECRET" in hit[0]
    assert "0123456789" not in hit[0]
    # Counter-check: a clean cell line has no finding.
    assert not measure.spike.scan_for_secrets({"protokoll": "MATRIX nc34 status=200"}, secrets)


def test_live_takes_the_arguments_the_plan_names() -> None:
    parser = measure.build_parser()
    args = parser.parse_args(
        [
            "live",
            "--instance",
            "nc34",
            "--env-file",
            ".env.exapp",
            "--steps",
            "baseline,setup,matrix",
            "--out",
            "raw/37-03-messungen.txt",
            "--scratch",
            "scratch/p37",
        ]
    )
    assert args.instance == "nc34"
    assert args.steps == "baseline,setup,matrix"
    assert args.scratch == Path("scratch/p37")
    assert args.env_file == Path(".env.exapp")
    assert args.out == Path("raw/37-03-messungen.txt")
    # Counter-check: an instance this plan never measures is refused by the parser itself.
    with pytest.raises(SystemExit):
        parser.parse_args(["live", "--instance", "nc33", "--env-file", "x", "--out", "y"])


# --- the readers of the run (plan 37-02, task 2) ------------------------------------------------


def test_submissions_of_reads_rows_and_the_total() -> None:
    rows, total = measure.submissions_of(
        {"submissions": [{"id": 1}, {"id": 2}], "filteredSubmissionsCount": 7}
    )
    assert (rows, total) == (2, 7)
    # Counter-check: an answer without the envelope fields is no measurement of a total.
    assert measure.submissions_of({"questions": []}) == (0, None)
    assert measure.submissions_of([{"id": 1}]) == (1, None)


def test_forms_of_keeps_our_labels_and_counts_the_foreign_ones() -> None:
    labels, foreign = measure.forms_of(
        [
            {"id": 3, "title": "p37-F2-aa11"},
            {"id": 4, "title": "p37-F1-bb22"},
            {"id": 5, "title": "Mitarbeiterbefragung"},
        ]
    )
    assert labels == ("F1", "F2")
    assert foreign == 1
    # Counter-check: a refusal has no list at all, and that is not an empty list of ours.
    assert measure.forms_of(None) == ((), 0)


def test_last_fields_takes_the_last_matching_line_of_a_protocol() -> None:
    text = "\n".join(
        [
            "BASELINE nc34 phase=vorher forms=1 konten=0",
            "BASELINE nc34 phase=nachher forms=6 konten=6",
            "BASELINE nc34 phase=vorher forms=2 konten=0",
            "FORMSEINSTELLUNG key=allowPermitAll wert=standard",
        ]
    )
    assert measure.last_fields(text, "BASELINE", phase="vorher")["forms"] == "2"
    assert measure.last_fields(text, "FORMSEINSTELLUNG", key="allowPermitAll")["wert"] == "standard"
    # Counter-check: a marker that is not in the text answers with nothing.
    assert measure.last_fields(text, "MATRIX") == {}


def test_baseline_before_is_the_state_in_front_of_the_build() -> None:
    text = "BASELINE nc35 phase=vorher forms=0 fragen=0 konten=0 gruppe=nein app=5.4.4"
    before = measure.baseline_before(text)
    assert before["forms"] == "0"
    assert before["app"] == "5.4.4"
    assert "phase" not in before
    # Counter-check: a protocol without a line in front of the build has no baseline.
    assert measure.baseline_before("BASELINE nc35 phase=nachher forms=0") == {}


def test_the_build_covers_every_question_type_and_every_role() -> None:
    assert tuple(question.kind for question in measure.F1_QUESTIONS) == measure.QUESTION_TYPES
    with_options = {question.kind for question in measure.F1_QUESTIONS if question.options}
    assert with_options == set(measure.CHOICE_TYPES)
    shared_with = {share[2] for share in measure.BUILD_SHARES}
    for role in ("res", "sub", "subself"):
        assert measure.ROLE_ACCOUNTS[role] in shared_with, role
    assert measure.GROUP in shared_with
    # Counter-check: the two roles without a share of their own are not in the table.
    assert measure.ROLE_ACCOUNTS["foreign"] not in shared_with
    assert measure.ROLE_ACCOUNTS["admin"] not in shared_with


def test_setup_pairs_are_the_fixture_keys_and_nothing_else() -> None:
    assert set(measure.setup_pairs("F2")) == {"access"}
    assert set(measure.setup_pairs("F3")) == {"access"}
    assert set(measure.setup_pairs("F5")) == {"isAnonymous"}
    assert measure.setup_pairs("F4")["expires"] < 0 + 2**31
    # Counter-check: F1 is the plain shared form and gets no state key at all.
    assert measure.setup_pairs("F1") == {}


def test_cell_forms_measures_the_list_routes_once_and_the_probe_on_f1() -> None:
    assert measure.cell_forms("forms_shared") == (measure.FORM_ANY,)
    assert measure.cell_forms("submission") == ("F1",)
    assert measure.cell_forms("submissions") == measure.FORMS
    # Counter-check: every route of the matrix has a form list, and none of them is empty.
    for route in measure.MEASURED_ROUTES:
        assert measure.cell_forms(route)


def test_teardown_and_scan_are_reachable_from_the_command_line() -> None:
    parser = measure.build_parser()
    args = parser.parse_args(
        ["teardown", "--instance", "nc35", "--env-file", ".env.nc35", "--out", "o.txt"]
    )
    assert args.command == "teardown"
    assert args.instance == "nc35"
    scanned = parser.parse_args(["scan", "--env-file", ".env.exapp", "raw/37-03.txt"])
    assert scanned.files == [Path("raw/37-03.txt")]
    compared = parser.parse_args(["compare", "--file", "v.txt", "--out", "o.txt"])
    assert compared.file == Path("v.txt")
    # Counter-check: the parser refuses a subcommand this program does not have.
    with pytest.raises(SystemExit):
        parser.parse_args(["absent", "--instance", "nc34"])
