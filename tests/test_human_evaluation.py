"""Synthetic handoff checks. No real disclosures or human labels."""

import hashlib
import json

import pytest

from financial_report_rag import human_evaluation as h


def completed(tmp_path):
    source = tmp_path / "synthetic.txt"
    source.write_text("SYNTHETIC evidence")
    pack = h.template(24)
    pack["provenance"] = {
        "author": "synthetic-author",
        "reviewer": "synthetic-reviewer",
        "human_authored": True,
        "human_review_confirmed": True,
        "independent_of_system": True,
    }
    for row in pack["questions"]:
        row.update(
            question="SYNTHETIC question " + row["id"],
            cutoff="2026-01-01",
            expected_action="answer",
            expected_value="12.50",
            period="FY2025",
            currency="USD",
            unit="million",
            citations=[
                {
                    "source_path": str(source),
                    "report_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                    "page": 1,
                    "published": "2025-12-01",
                }
            ],
        )
    return pack


def save(path, value):
    path.write_text(json.dumps(value))
    return path


def test_template_is_pending_blank_and_bounded():
    pack = h.template(24)
    assert pack["status"] == "pending"
    assert all(r["question"] == r["expected_value"] == "" for r in pack["questions"])
    with pytest.raises(ValueError):
        h.template(19)


def test_blind_round_trip_and_write_once(tmp_path):
    pack = completed(tmp_path)
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    assert set(plan["questions"][0]) == {"id", "question", "cutoff"}
    assert "synthetic-reviewer" not in json.dumps(plan)
    with pytest.raises(FileExistsError):
        h.freeze(tmp_path / "labels.json", frozen)
    answers = {
        "schema": h.ANSWERS_VERSION,
        "freeze_sha256": plan["freeze_sha256"],
        "answers": [
            {
                "id": r["id"],
                "action": "answer",
                "value": "12.5",
                "period": r["period"],
                "currency": r["currency"],
                "unit": r["unit"],
                "citations": [{"report_sha256": r["citations"][0]["report_sha256"], "page": 1}],
            }
            for r in pack["questions"]
        ],
    }
    result = h.score(frozen, save(tmp_path / "answers.json", answers), tmp_path / "score.json")
    assert result["passed"] == 24
    with pytest.raises(FileExistsError):
        h.export_questions(frozen, tmp_path / "plan.json")


@pytest.mark.parametrize("fault", ["duplicate", "nan", "page", "cutoff", "review", "hash"])
def test_invalid_labels_fail_before_registration(tmp_path, fault):
    pack = completed(tmp_path)
    row = pack["questions"][0]
    if fault == "duplicate":
        pack["questions"][1]["id"] = row["id"]
    elif fault == "nan":
        row["expected_value"] = "NaN"
    elif fault == "page":
        row["citations"][0]["page"] = 0
    elif fault == "cutoff":
        row["cutoff"] = "2020-01-01"
    elif fault == "review":
        pack["provenance"]["human_review_confirmed"] = False
    else:
        row["citations"][0]["report_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        h.freeze(save(tmp_path / "labels.json", pack), tmp_path / "freeze")
    assert not (tmp_path / "freeze").exists()


def test_tamper_and_source_drift(tmp_path):
    h.freeze(save(tmp_path / "labels.json", completed(tmp_path)), tmp_path / "freeze")
    (tmp_path / "synthetic.txt").write_text("changed")
    with pytest.raises(ValueError):
        h.export_questions(tmp_path / "freeze", tmp_path / "plan.json")


def test_output_guard_and_symlink(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    (repo / ".git" / "HEAD").write_text("ref: refs/heads/main")
    link = tmp_path / "link"
    link.symlink_to(repo, target_is_directory=True)
    with pytest.raises(ValueError):
        h.write_artifact(link / "output.json", {})


def test_missing_or_duplicate_answers_rejected(tmp_path):
    pack = completed(tmp_path)
    h.freeze(save(tmp_path / "labels.json", pack), tmp_path / "freeze")
    plan = h.export_questions(tmp_path / "freeze", tmp_path / "plan.json")
    answers = {"schema": h.ANSWERS_VERSION, "freeze_sha256": plan["freeze_sha256"], "answers": []}
    with pytest.raises(ValueError):
        h.score(
            tmp_path / "freeze", save(tmp_path / "answers.json", answers), tmp_path / "score.json"
        )


def test_frozen_label_tampering_detected(tmp_path):
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", completed(tmp_path)), frozen)
    labels = frozen / "labels.json"
    labels.chmod(0o644)
    labels.write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        h.export_questions(frozen, tmp_path / "plan.json")


@pytest.mark.parametrize("fault", ["value", "unit", "period", "currency", "citation", "action"])
def test_scoring_detects_wrong_answer_components(tmp_path, fault):
    pack = completed(tmp_path)
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    rows = []
    for gold in pack["questions"]:
        rows.append(
            {
                "id": gold["id"],
                "action": "answer",
                "value": "12.5",
                "period": gold["period"],
                "currency": gold["currency"],
                "unit": gold["unit"],
                "citations": [{"report_sha256": gold["citations"][0]["report_sha256"], "page": 1}],
            }
        )
    if fault == "citation":
        rows[0]["citations"][0]["page"] = 2
    else:
        rows[0][fault] = {
            "value": "13",
            "unit": "billion",
            "period": "FY2024",
            "currency": "CNY",
            "action": "refuse",
        }[fault]
    if fault == "action":
        rows[0] = {"id": rows[0]["id"], "action": "refuse"}
    answers = {"schema": h.ANSWERS_VERSION, "freeze_sha256": plan["freeze_sha256"], "answers": rows}
    result = h.score(frozen, save(tmp_path / "answers.json", answers), tmp_path / "score.json")
    assert result["passed"] == 23


def test_answer_binding_duplicates_and_nonfinite(tmp_path):
    pack = completed(tmp_path)
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    rows = [{"id": row["id"], "action": "refuse"} for row in pack["questions"]]
    answers = {"schema": h.ANSWERS_VERSION, "freeze_sha256": "wrong", "answers": rows}
    path = save(tmp_path / "answers.json", answers)
    with pytest.raises(ValueError, match="manifest"):
        h.score(frozen, path, tmp_path / "score.json")
    answers["freeze_sha256"] = plan["freeze_sha256"]
    rows[0] = {"id": rows[0]["id"], "action": "answer", "value": "Infinity"}
    save(path, answers)
    with pytest.raises(ValueError, match="finite"):
        h.score(frozen, path, tmp_path / "score.json")
    rows[0] = rows[1]
    save(path, answers)
    with pytest.raises(ValueError, match="Duplicate"):
        h.score(frozen, path, tmp_path / "score.json")


def test_cli_prepares_blank_rows_and_refuses_overwrite(tmp_path, monkeypatch, capsys):
    output = tmp_path / "blank.json"
    monkeypatch.setattr(
        "sys.argv", ["human_evaluation", "prepare", "--count", "24", "--output", str(output)]
    )
    h.main()
    pack = json.loads(output.read_text())
    assert pack["status"] == "pending"
    assert len(pack["questions"]) == 24
    assert all(not row["question"] for row in pack["questions"])
    assert "cannot verify human identity" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        h.main()
    assert exc.value.code == 2


def test_refusal_and_clarification_can_be_scored_without_numeric_gold(tmp_path):
    pack = completed(tmp_path)
    for index, row in enumerate(pack["questions"]):
        row["expected_action"] = "clarify" if index % 2 else "refuse"
        row["expected_value"] = ""
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    answers = {
        "schema": h.ANSWERS_VERSION,
        "freeze_sha256": plan["freeze_sha256"],
        "answers": [
            {"id": row["id"], "action": row["expected_action"]} for row in pack["questions"]
        ],
    }
    result = h.score(frozen, save(tmp_path / "answers.json", answers), tmp_path / "score.json")
    assert result["passed"] == 24


@pytest.mark.parametrize("action", ["answer", "clarify", "refuse"])
@pytest.mark.parametrize("role", [None, "eligible", "excluded", "unknown"])
def test_future_report_requires_excluded_refusal_provenance(tmp_path, action, role):
    pack = completed(tmp_path)
    row = pack["questions"][0]
    row["expected_action"] = action
    if action != "answer":
        row["expected_value"] = ""
    citation = row["citations"][0]
    citation["published"] = "2026-02-01"
    if role is not None:
        citation["role"] = role
    frozen = tmp_path / "freeze"
    labels = save(tmp_path / "labels.json", pack)
    if action != "refuse" or role != "excluded":
        with pytest.raises(ValueError):
            h.freeze(labels, frozen)
        assert not frozen.exists()
        return
    assert h.freeze(labels, frozen)["status"] == "registered"
    snapshot = json.loads((frozen / "labels.json").read_text())
    assert snapshot["questions"][0]["citations"][0]["role"] == "excluded"
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    assert set(plan["questions"][0]) == {"id", "question", "cutoff"}
    assert all(
        key not in json.dumps(plan)
        for key in ["citations", "source_path", "report_sha256", "expected_action", "excluded"]
    )


def test_excluded_report_cannot_support_numeric_answer_even_before_cutoff(tmp_path):
    pack = completed(tmp_path)
    pack["questions"][0]["citations"][0]["role"] = "excluded"
    with pytest.raises(ValueError):
        h.freeze(save(tmp_path / "labels.json", pack), tmp_path / "freeze")


@pytest.mark.parametrize("replaced", ["answers", "manifest"])
def test_score_digest_binds_bytes_parsed_before_concurrent_replacement(
    tmp_path, monkeypatch, replaced
):
    pack = completed(tmp_path)
    for row in pack["questions"]:
        row["expected_action"] = "refuse"
        row["expected_value"] = ""
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    answer_path = save(
        tmp_path / "answers.json",
        {
            "schema": h.ANSWERS_VERSION,
            "freeze_sha256": plan["freeze_sha256"],
            "answers": [{"id": row["id"], "action": "refuse"} for row in pack["questions"]],
        },
    )
    target = answer_path if replaced == "answers" else frozen / "manifest.json"
    original = target.read_bytes()
    target.chmod(0o644)
    loads = json.loads
    replacements = []

    def replacing_loads(data, *args, **kwargs):
        parsed = loads(data, *args, **kwargs)
        if data == original or data == original.decode():
            # Deterministically schedule replacement immediately after parsing.
            target.write_bytes(b'{"concurrent_replacement": true}')
            replacements.append(True)
        return parsed

    monkeypatch.setattr(h.json, "loads", replacing_loads)
    result = h.score(frozen, answer_path, tmp_path / "score.json")
    assert replacements == [True]
    assert result["passed"] == 24
    key = "answers_sha256" if replaced == "answers" else "freeze_sha256"
    assert result[key] == hashlib.sha256(original).hexdigest()
    assert result[key] != hashlib.sha256(target.read_bytes()).hexdigest()


@pytest.mark.parametrize("action", ["refuse", "clarify"])
@pytest.mark.parametrize(
    "field,value",
    [
        ("value", "12.5"),
        ("citations", []),
        ("period", "FY2025"),
        ("currency", "USD"),
        ("unit", "million"),
    ],
)
def test_nonanswer_submissions_reject_answer_payload(tmp_path, action, field, value):
    pack = completed(tmp_path)
    for row in pack["questions"]:
        row["expected_action"] = action
        row["expected_value"] = ""
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    rows = [{"id": row["id"], "action": action} for row in pack["questions"]]
    rows[0][field] = value
    answers = {"schema": h.ANSWERS_VERSION, "freeze_sha256": plan["freeze_sha256"], "answers": rows}
    with pytest.raises(ValueError, match="Non-answer"):
        h.score(frozen, save(tmp_path / "answers.json", answers), tmp_path / "score.json")
    assert not (tmp_path / "score.json").exists()


@pytest.mark.parametrize("tolerance", ["-0.01", "NaN", "Infinity", "-Infinity", "invalid"])
def test_freeze_rejects_invalid_absolute_tolerance(tmp_path, tolerance):
    pack = completed(tmp_path)
    pack["questions"][0]["absolute_tolerance"] = tolerance
    with pytest.raises(ValueError):
        h.freeze(save(tmp_path / "labels.json", pack), tmp_path / "freeze")
    assert not (tmp_path / "freeze").exists()


@pytest.mark.parametrize(
    "tolerance,value,passed",
    [
        (None, "12.5001", 23),
        (None, "12.5", 24),
        ("0", "12.5001", 23),
        ("0.01", "12.51", 24),
        ("0.01", "12.49", 24),
        ("0.01", "12.5101", 23),
        ("0.01", "12.4899", 23),
    ],
)
def test_declared_tolerance_only_and_no_export_leak(tmp_path, tolerance, value, passed):
    pack = completed(tmp_path)
    if tolerance is not None:
        pack["questions"][0]["absolute_tolerance"] = tolerance
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    assert all(set(row) == {"id", "question", "cutoff"} for row in plan["questions"])
    assert "absolute_tolerance" not in json.dumps(plan)
    rows = [
        {
            "id": row["id"],
            "action": "answer",
            "value": "12.5",
            "period": row["period"],
            "currency": row["currency"],
            "unit": row["unit"],
            "citations": [{"report_sha256": row["citations"][0]["report_sha256"], "page": 1}],
        }
        for row in pack["questions"]
    ]
    rows[0]["value"] = value
    answers = {"schema": h.ANSWERS_VERSION, "freeze_sha256": plan["freeze_sha256"], "answers": rows}
    result = h.score(frozen, save(tmp_path / "answers.json", answers), tmp_path / "score.json")
    assert result["passed"] == passed


@pytest.mark.parametrize(
    "value,passed",
    [("1.10000000000000000000000000001", 0), ("1.09999999999999999999999999999", 24), ("1.1", 24)],
)
def test_scoring_preserves_high_precision_tolerance_boundary(tmp_path, value, passed):
    pack = completed(tmp_path)
    for row in pack["questions"]:
        row["expected_value"] = "1"
        row["absolute_tolerance"] = "0.1"
    frozen = tmp_path / "freeze"
    h.freeze(save(tmp_path / "labels.json", pack), frozen)
    plan = h.export_questions(frozen, tmp_path / "plan.json")
    answers = {
        "schema": h.ANSWERS_VERSION,
        "freeze_sha256": plan["freeze_sha256"],
        "answers": [
            {
                "id": row["id"],
                "action": "answer",
                "value": value,
                "period": row["period"],
                "currency": row["currency"],
                "unit": row["unit"],
                "citations": [{"report_sha256": row["citations"][0]["report_sha256"], "page": 1}],
            }
            for row in pack["questions"]
        ],
    }
    assert (
        h.score(frozen, save(tmp_path / "answers.json", answers), tmp_path / "score.json")["passed"]
        == passed
    )


@pytest.mark.parametrize(
    "value", ["1e1001", "1e-1001", "1e999999999", "1" * 1001, "0." + "0" * 2048 + "1"]
)
def test_decimal_bounds_reject_pathological_inputs(tmp_path, value):
    with pytest.raises(ValueError):
        h._number(value)
    pack = completed(tmp_path)
    pack["questions"][0]["absolute_tolerance"] = value
    with pytest.raises(ValueError):
        h.freeze(save(tmp_path / "labels.json", pack), tmp_path / "freeze")
    assert not (tmp_path / "freeze").exists()
