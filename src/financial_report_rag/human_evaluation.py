"""Offline handoff for independently authored labels. No human identity verification."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any

PACK_VERSION = "human-evaluation-pack-v1"
ANSWERS_VERSION = "human-evaluation-answers-v1"
WARNING = "Software cannot verify human identity or independence. Human review is required."
CATEGORIES = ("value", "growth", "period_currency_unit", "cutoff", "clarify", "refuse")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()


def _outside(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if any(
        (parent / ".git").is_file() or (parent / ".git" / "HEAD").is_file()
        for parent in (resolved, *resolved.parents)
    ):
        raise ValueError("Artifact and source paths must be outside repositories")
    return resolved


def write_artifact(path: Path, value: Any) -> None:
    target = _outside(path)
    payload = _bytes(value)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(payload)


def _read(payload: bytes) -> dict[str, Any]:
    value = json.loads(payload)
    if not isinstance(value, dict):
        raise TypeError("Expected a JSON object")
    return value


def template(count: int = 24) -> dict[str, Any]:
    if not 20 <= count <= 30:
        raise ValueError("Choose 20 to 30 questions")
    return {
        "schema": PACK_VERSION,
        "status": "pending",
        "warning": WARNING,
        "provenance": {
            "author": "",
            "reviewer": "",
            "human_authored": False,
            "human_review_confirmed": False,
            "independent_of_system": False,
        },
        "questions": [
            {
                "id": f"human-v1-{i + 1:03}",
                "suggested_category": CATEGORIES[i % len(CATEGORIES)],
                "question": "",
                "cutoff": "",
                "expected_action": "",
                "expected_value": "",
                "period": "",
                "currency": "",
                "unit": "",
                "citations": [],
            }
            for i in range(count)
        ],
    }


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("A nonempty string is required")
    return value


def _number(value: Any) -> Decimal:
    text = _text(value)
    if len(text) > 2048:
        raise ValueError("Decimal input exceeds 2048 characters")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal") from exc
    if not number.is_finite():
        raise ValueError("Decimal must be finite")
    parts = number.as_tuple()
    if len(parts.digits) > 1000 or abs(int(parts.exponent)) > 1000:
        raise ValueError("Decimal exceeds 1000 coefficient digits or exponent magnitude 1000")
    return number


def _within_tolerance(actual: Decimal, expected: Decimal, tolerance: Decimal) -> bool:
    numbers = (actual, expected, tolerance)
    precision = (
        max(n.adjusted() for n in numbers) - min(int(n.as_tuple().exponent) for n in numbers) + 3
    )
    with localcontext() as context:
        context.prec = max(precision, 1)
        context.Emax = 10000
        context.Emin = -10000
        return abs(actual - expected) <= tolerance


def _ids(rows: list[dict[str, Any]]) -> set[str]:
    ids = {_text(row["id"]) for row in rows}
    if len(ids) != len(rows):
        raise ValueError("Duplicate IDs")
    return ids


def _validate(pack: dict[str, Any]) -> None:
    if pack["schema"] != PACK_VERSION or pack["status"] not in ("pending", "registered"):
        raise ValueError("Unsupported pack schema or status")
    provenance = pack["provenance"]
    if not all(
        provenance[k] is True
        for k in ("human_authored", "human_review_confirmed", "independent_of_system")
    ):
        raise ValueError("Confirmed independent human authorship and review are required")
    if _text(provenance["author"]) == _text(provenance["reviewer"]):
        raise ValueError("Author and reviewer must be different")
    rows = pack["questions"]
    if not 20 <= len(rows) <= 30:
        raise ValueError("Expected 20 to 30 questions")
    _ids(rows)
    for row in rows:
        _text(row["question"])
        if _number(row.get("absolute_tolerance", "0")) < 0:
            raise ValueError("Absolute tolerance must be nonnegative")
        cutoff = date.fromisoformat(_text(row["cutoff"]))
        if row["expected_action"] not in ("answer", "clarify", "refuse"):
            raise ValueError("Unknown expected action")
        if row["expected_action"] == "answer":
            _number(row["expected_value"])
            for key in ("period", "currency", "unit"):
                _text(row[key])
        elif row["expected_value"] != "":
            raise ValueError("Non-answer labels must have a blank value")
        if not row["citations"]:
            raise ValueError("Source evidence is required for every label")
        for citation in row["citations"]:
            if type(citation["page"]) is not int or citation["page"] < 1:
                raise ValueError("Pages must be positive integers")
            role = citation.get("role", "eligible")
            if role not in ("eligible", "excluded"):
                raise ValueError("Unknown citation role")
            if role == "excluded" and row["expected_action"] != "refuse":
                raise ValueError("Excluded provenance is allowed only for refusal labels")
            if date.fromisoformat(_text(citation["published"])) > cutoff and role != "excluded":
                raise ValueError("Eligible evidence was published after the cutoff")
            source = _outside(Path(_text(citation["source_path"])))
            if _digest(source.read_bytes()) != citation["report_sha256"]:
                raise ValueError("Source hash mismatch")


def freeze(labels: Path, directory: Path) -> dict[str, Any]:
    original = _outside(labels).read_bytes()
    pack = json.loads(original)
    _validate(pack)
    pack["status"] = "registered"
    payload = _bytes(pack)
    manifest = {
        "schema": "human-evaluation-freeze-v1",
        "status": "registered",
        "warning": WARNING,
        "labels_sha256": _digest(payload),
        "submitted_sha256": _digest(original),
    }
    target = _outside(directory)
    target.mkdir(parents=True, exist_ok=False)
    write_artifact(target / "labels.json", pack)
    write_artifact(target / "manifest.json", manifest)
    for name in ("labels.json", "manifest.json"):
        (target / name).chmod(0o444)
    return manifest


def _frozen(directory: Path) -> tuple[dict[str, Any], str]:
    directory = _outside(directory)
    manifest_bytes = (directory / "manifest.json").read_bytes()
    manifest = _read(manifest_bytes)
    payload = (directory / "labels.json").read_bytes()
    if (
        manifest.get("schema") != "human-evaluation-freeze-v1"
        or manifest.get("status") != "registered"
        or _digest(payload) != manifest["labels_sha256"]
    ):
        raise ValueError("Frozen labels were changed")
    pack = json.loads(payload)
    _validate(pack)
    return pack, _digest(manifest_bytes)


def export_questions(directory: Path, output: Path) -> dict[str, Any]:
    pack, digest = _frozen(directory)
    plan = {
        "schema": "human-evaluation-input-v1",
        "freeze_sha256": digest,
        "questions": [
            {k: row[k] for k in ("id", "question", "cutoff")} for row in pack["questions"]
        ],
    }
    write_artifact(output, plan)
    return plan


def score(directory: Path, answers_path: Path, output: Path) -> dict[str, Any]:
    pack, digest = _frozen(directory)
    answer_bytes = _outside(answers_path).read_bytes()
    answers = _read(answer_bytes)
    if answers["schema"] != ANSWERS_VERSION or answers["freeze_sha256"] != digest:
        raise ValueError("Answers must reference the frozen manifest")
    rows = answers["answers"]
    if _ids(rows) != _ids(pack["questions"]):
        raise ValueError("Answers must cover each frozen ID exactly once")
    by_id = {row["id"]: row for row in rows}
    results = []
    for gold in pack["questions"]:
        actual = by_id[gold["id"]]
        if actual["action"] not in ("answer", "clarify", "refuse"):
            raise ValueError("Unknown answer action")
        if actual["action"] != "answer" and any(
            key in actual for key in ("value", "citations", "period", "currency", "unit")
        ):
            raise ValueError("Non-answer submissions must omit all answer fields")
        passed = actual["action"] == gold["expected_action"]
        if actual["action"] == "answer":
            value = _number(actual["value"])
            citations = actual["citations"]
            for citation in citations:
                if type(citation["page"]) is not int or citation["page"] < 1:
                    raise ValueError("Pages must be positive integers")
                digest_text = _text(citation["report_sha256"])
                if len(digest_text) != 64 or any(c not in "0123456789abcdef" for c in digest_text):
                    raise ValueError("Invalid report hash")
            expected = {(c["report_sha256"], c["page"]) for c in gold["citations"]}
            observed = {(c["report_sha256"], c["page"]) for c in citations}
            passed = (
                passed
                and _within_tolerance(
                    value,
                    _number(gold["expected_value"]),
                    _number(gold.get("absolute_tolerance", "0")),
                )
                and all(actual[k] == gold[k] for k in ("period", "currency", "unit"))
                and observed == expected
            )
        results.append({"id": gold["id"], "passed": passed})
    result = {
        "schema": "human-evaluation-score-v1",
        "freeze_sha256": digest,
        "answers_sha256": _digest(answer_bytes),
        "warning": WARNING,
        "total": len(results),
        "passed": sum(r["passed"] for r in results),
        "results": results,
    }
    write_artifact(output, result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--count", type=int, default=24)
    prepare.add_argument("--output", type=Path, required=True)
    register = commands.add_parser("freeze")
    register.add_argument("--labels", type=Path, required=True)
    register.add_argument("--directory", type=Path, required=True)
    export = commands.add_parser("export")
    export.add_argument("--directory", type=Path, required=True)
    export.add_argument("--output", type=Path, required=True)
    evaluate = commands.add_parser("score")
    evaluate.add_argument("--directory", type=Path, required=True)
    evaluate.add_argument("--answers", type=Path, required=True)
    evaluate.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            write_artifact(args.output, template(args.count))
        elif args.command == "freeze":
            freeze(args.labels, args.directory)
        elif args.command == "export":
            export_questions(args.directory, args.output)
        else:
            score(args.directory, args.answers, args.output)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"Invalid handoff artifact. {exc}\n")
    print("Artifact saved. " + WARNING)


if __name__ == "__main__":
    main()
