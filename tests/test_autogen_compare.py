"""Scripted synthetic AutoGen orchestration tests, not real-model validation."""

import asyncio
import json

import pytest

pytest.importorskip("autogen_agentchat")
from autogen_core import FunctionCall
from autogen_core.models import CreateResult, RequestUsage
from autogen_ext.models.replay import ReplayChatCompletionClient

from financial_report_rag.autogen_compare import AutoGenReviewer

CLAIM = {
    "evidence_sha256": "a" * 64,
    "value": "42",
    "unit": "CNY",
    "metric": "revenue",
    "year": 2025,
}


def calls(*items):
    return CreateResult(
        finish_reason="function_calls",
        content=list(items),
        usage=RequestUsage(prompt_tokens=2, completion_tokens=3),
        cached=False,
    )


def client(responses):
    return ReplayChatCompletionClient(
        responses,
        model_info={
            "vision": False,
            "function_calling": True,
            "json_output": True,
            "family": "unknown",
            "structured_output": False,
        },
    )


def test_executes_evidence_tool_and_returns_claim():
    reads = []
    reviewer = AutoGenReviewer(
        client(
            [
                calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}")),
                json.dumps(CLAIM),
            ]
        )
    )
    result = reviewer.review(
        "revenue?", lambda: reads.append(True) or {"claim": CLAIM, "answer": {"citations": []}}
    )
    assert reads == [True]
    assert result["claim"] == CLAIM
    assert any(event["kind"] == "tool" for event in result["events"])
    assert any(event.get("input_tokens") == 2 for event in result["events"])


@pytest.mark.parametrize(
    "response",
    [
        json.dumps(CLAIM),
        calls(FunctionCall(id="1", name="evil", arguments="{}")),
        calls(FunctionCall(id="1", name="read_financial_evidence", arguments='{"path":"private"}')),
        calls(
            FunctionCall(id="1", name="read_financial_evidence", arguments="{}"),
            FunctionCall(id="2", name="read_financial_evidence", arguments="{}"),
        ),
    ],
)
def test_refuses_missing_or_unauthorized_tools(response):
    reads = []
    with pytest.raises(ValueError):
        AutoGenReviewer(client([response, json.dumps(CLAIM)])).review(
            "q", lambda: reads.append(True) or {}
        )
    assert reads == []


def test_rejects_fabricated_payload_and_verifier_requires_verdict():
    for payload, proposal in [(dict(CLAIM, value="999"), None), (CLAIM, CLAIM)]:
        reviewer = AutoGenReviewer(
            client(
                [
                    calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}")),
                    json.dumps(payload),
                ]
            )
        )
        with pytest.raises(ValueError):
            reviewer.review("q", lambda: {"claim": CLAIM, "answer": {}}, proposal)


def test_timeout_is_bounded():
    class SlowReplay(ReplayChatCompletionClient):
        async def create(self, *args, **kwargs):
            await asyncio.sleep(1)
            return await super().create(*args, **kwargs)

    reviewer = AutoGenReviewer(
        SlowReplay([json.dumps(CLAIM)], model_info=client([]).model_info), timeout=0.01
    )
    with pytest.raises(TimeoutError):
        reviewer.review("q", lambda: {"claim": CLAIM, "answer": {}})


def test_independent_worker_and_verifier_contexts():
    model = client(
        [
            calls(FunctionCall(id="w", name="read_financial_evidence", arguments="{}")),
            json.dumps(CLAIM),
            calls(FunctionCall(id="v", name="read_financial_evidence", arguments="{}")),
            json.dumps(dict(CLAIM, verdict="supported")),
        ]
    )
    reads = []

    def evidence():
        reads.append(True)
        return {"claim": CLAIM, "answer": {}}

    worker = AutoGenReviewer(model).review("q", evidence)
    verifier = AutoGenReviewer(model).review("q", evidence, worker["claim"])
    assert reads == [True, True]
    assert verifier["claim"]["verdict"] == "supported"
    assert all(event["role"] == "verifier" for event in verifier["events"])


def test_partial_failure_retains_model_usage_and_resets_next_review():
    model = client([calls(FunctionCall(id="1", name="evil", arguments="{}")), json.dumps(CLAIM)])
    reviewer = AutoGenReviewer(model)
    with pytest.raises(ValueError):
        reviewer.review("q", dict)
    assert reviewer.events == [
        {
            "role": "worker",
            "framework": "autogen",
            "kind": "model",
            "input_tokens": 2,
            "output_tokens": 3,
            "total_tokens": 5,
        }
    ]
    with pytest.raises(ValueError):
        reviewer.review("q", dict)
    assert len(reviewer.events) == 1


@pytest.mark.parametrize(
    "payload", [json.dumps(CLAIM)[:-1] + ',"year":2025}', json.dumps(dict(CLAIM, year=True))]
)
def test_rejects_duplicate_keys_and_boolean_year(payload):
    reviewer = AutoGenReviewer(
        client(
            [calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}")), payload]
        )
    )
    with pytest.raises(ValueError):
        reviewer.review(
            "q",
            lambda: {"claim": dict(CLAIM, year=1) if "true" in payload else CLAIM, "answer": {}},
        )


def test_full_coordinator_accounts_for_autogen_roles():
    from financial_report_rag.agent_workflow import evidence_payload, run_collaboration

    result = {
        "status": "answered",
        "answer": {
            "value": "42",
            "unit": "CNY",
            "metric": "revenue",
            "year": 2025,
            "citations": [
                {
                    "sha256": "a" * 64,
                    "pdf_page": 1,
                    "published": "2025-01-01",
                    "fiscal_period": "FY2025",
                    "source_identity": "synthetic",
                    "quote": "Synthetic 42",
                }
            ],
        },
    }
    claim = evidence_payload(result, as_of="2025-12-01")["claim"]

    def role_client(verifier=False):
        final = dict(claim, verdict="supported") if verifier else claim
        return client(
            [
                calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}")),
                json.dumps(final),
            ]
        )

    answer = run_collaboration(
        "q",
        as_of="2025-12-01",
        worker=AutoGenReviewer(role_client()),
        verifier=AutoGenReviewer(role_client(True)),
        answer_fn=lambda *a, **k: result,
    )
    assert answer["status"] == "answered"
    assert answer["collaboration"]["model_calls"] == 4
    assert answer["collaboration"]["total_tokens"] >= 10
    assert len([e for e in answer["collaboration"]["events"] if e["kind"] == "tool"]) == 2


def test_optional_audit_captures_raw_responses_before_validation():
    captured = []
    reviewer = AutoGenReviewer(
        client(
            [
                calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}")),
                "malformed final",
            ]
        ),
        audit=captured.append,
    )
    with pytest.raises(ValueError):
        reviewer.review("q", lambda: {"claim": CLAIM, "answer": {}})
    assert captured[0]["tool_calls"] == [
        {"id": "1", "name": "read_financial_evidence", "arguments": "{}"}
    ]
    assert captured[-1]["content"] == "malformed final"
    assert all(item["role"] == "worker" for item in captured)
    assert "malformed final" not in str(reviewer.events)


def test_audit_captures_rejected_tool_request():
    captured = []
    reviewer = AutoGenReviewer(
        client([calls(FunctionCall(id="1", name="forbidden", arguments="{}"))]),
        audit=captured.append,
    )
    with pytest.raises(ValueError):
        reviewer.review("q", dict)
    assert captured[0]["tool_calls"][0]["name"] == "forbidden"


def test_second_model_timeout_preserves_unknown_attempted_usage():
    class TimeoutReflection(ReplayChatCompletionClient):
        async def create(self, *args, **kwargs):
            if self.create_calls:
                raise TimeoutError("synthetic reflection timeout")
            return await super().create(*args, **kwargs)

    model = TimeoutReflection(
        [calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}"))],
        model_info=client([]).model_info,
    )
    reviewer = AutoGenReviewer(model)
    with pytest.raises(TimeoutError):
        reviewer.review("q", lambda: {"claim": CLAIM, "answer": {}})
    attempts = [event for event in reviewer.events if event["kind"] == "model"]
    assert len(attempts) == 2
    assert attempts[0]["total_tokens"] == 5
    assert attempts[1]["total_tokens"] is None


def test_structured_schema_is_requested_and_audit_serializable():
    class ObservedReplay(ReplayChatCompletionClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.schemas = []

        async def create(self, *args, **kwargs):
            self.schemas.append(kwargs.get("json_output"))
            return await super().create(*args, **kwargs)

    model = ObservedReplay(
        [
            calls(FunctionCall(id="1", name="read_financial_evidence", arguments="{}")),
            json.dumps(CLAIM),
        ],
        model_info=client([]).model_info,
    )
    captured = []
    answer = AutoGenReviewer(model, audit=captured.append).review(
        "q", lambda: {"claim": CLAIM, "answer": {}}
    )
    assert answer["claim"] == CLAIM
    assert model.schemas[-1] is not None
    schema = model.schemas[-1].model_json_schema()
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(CLAIM)
    assert json.loads(captured[-1]["content"]) == CLAIM
    json.dumps(captured)


def test_structured_schema_is_reserved_for_final_after_required_tool():
    seen=[]
    class InspectReplay(ReplayChatCompletionClient):
        async def create(self,*args,**kwargs):
            seen.append(kwargs)
            return await super().create(*args,**kwargs)
    model=InspectReplay([calls(FunctionCall(id='one',name='read_financial_evidence',arguments='{}')),
                         json.dumps(CLAIM)],model_info=client([]).model_info)
    AutoGenReviewer(model).review('q',lambda:{'claim':CLAIM,'answer':{}})
    assert seen[0]['tool_choice']=='required'
    assert seen[0]['json_output'] is False
    assert seen[1]['json_output'] is not False
