"""Synthetic scripted models exercise real LangChain tool/message handling; no model-quality claim."""
import copy
import json

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


class ScriptedModel(BaseChatModel):
    mode: str = 'agree'
    seen: list = Field(default_factory=list)

    @property
    def _llm_type(self):
        return 'synthetic-scripted-tools'

    def bind_tools(self, tools, **kwargs):
        return self.bind(tools=tools, **kwargs)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.seen.append(messages)
        evidence = next((m for m in messages if isinstance(m, ToolMessage)), None)
        if self.mode == 'timeout':
            raise TimeoutError('/private/secret')
        if evidence is None:
            name = 'unauthorized' if self.mode == 'bad-tool' else 'read_financial_evidence'
            args = {'sql': 'DROP'} if self.mode == 'bad-args' else {}
            message = (AIMessage(content='unverified') if self.mode == 'no-tool' else
                       AIMessage(content='', tool_calls=[{'name': name, 'args': args, 'id': 'one'}]))
        else:
            claim = json.loads(evidence.content)['claim']
            if self.mode == 'fabricate':
                claim['value'] = '999999'
            if 'verifier' in messages[0].content:
                claim['verdict'] = 'rejected' if self.mode == 'reject' else 'supported'
            message = AIMessage(content=json.dumps(claim),
                                usage_metadata={'input_tokens': 20, 'output_tokens': 10,
                                                'total_tokens': 30})
        return ChatResult(generations=[ChatGeneration(message=message)])


def result():
    return {'status': 'answered', 'answer': {
        'value': '123.50', 'unit': 'CNY', 'metric': 'revenue', 'year': 2024,
        'citations': [{'sha256': 'a'*64, 'pdf_page': 3, 'published': '2025-01-01',
                       'fiscal_period': 'FY2024', 'currency': 'CNY',
                       'source_identity': 'synthetic-report', 'quote': 'Synthetic revenue 123.50',
                       'source_path': '/private/report.pdf'}]}}


def run(worker=None, verifier=None, answer_fn=None, **kwargs):
    from financial_report_rag.agent_workflow import LangChainReviewer, run_collaboration
    return run_collaboration('贵州茅台2024财年营业收入', as_of='2025-06-01',
                             worker=LangChainReviewer(worker or ScriptedModel()),
                             verifier=LangChainReviewer(verifier or ScriptedModel()),
                             answer_fn=answer_fn or (lambda *a, **k: result()), **kwargs)


def test_two_contexts_execute_readonly_tools_and_return_deterministic_value():
    worker, verifier = ScriptedModel(), ScriptedModel()
    answer = run(worker, verifier)
    assert answer['status'] == 'answered'
    assert answer['answer']['value'] == '123.50'
    assert len(worker.seen) == len(verifier.seen) == 2
    assert 'proposal' not in worker.seen[0][-1].content
    assert 'proposal' in verifier.seen[0][-1].content
    assert all('/private/' not in str(m) for calls in (worker.seen, verifier.seen)
               for messages in calls for m in messages)
    assert answer['collaboration']['model_calls'] == 4
    assert answer['collaboration']['total_tokens'] == 60
    assert answer['collaboration']['usage_complete'] is False


@pytest.mark.parametrize('mode', ['no-tool', 'bad-tool', 'bad-args', 'fabricate', 'timeout'])
def test_worker_cannot_bypass_tools_or_deterministic_evidence(mode):
    answer = run(ScriptedModel(mode=mode))
    assert answer['status'] == 'refused'
    assert 'answer' not in answer
    assert '/private' not in str(answer)


def test_verifier_disagreement_retries_only_once_then_refuses():
    worker, verifier = ScriptedModel(), ScriptedModel(mode='reject')
    answer = run(worker, verifier)
    assert answer['status'] == 'refused'
    assert len(worker.seen) == len(verifier.seen) == 4
    assert answer['collaboration']['attempts'] == 2


def test_no_correction_budget_means_one_attempt():
    verifier = ScriptedModel(mode='reject')
    answer = run(verifier=verifier, max_corrections=0)
    assert answer['status'] == 'refused'
    assert len(verifier.seen) == 2


def test_unsupported_question_never_calls_model():
    worker = ScriptedModel()
    answer = run(worker, answer_fn=lambda *a, **k: {'status': 'clarify','code':'missing_year'})
    assert answer['status'] == 'clarify'
    assert not worker.seen


def test_changed_evidence_between_roles_is_rejected():
    n = 0
    def changing(*args, **kwargs):
        nonlocal n
        n += 1
        value = result()
        if n > 2:
            value['answer']['citations'][0]['sha256'] = 'b'*64
        return value
    answer = run(answer_fn=changing)
    assert answer['status'] == 'refused'


@pytest.mark.parametrize('field,value', [('value','NaN'), ('citations',[]),('year',True)])
def test_malformed_engine_output_cannot_be_reviewed(field,value):
    invalid=copy.deepcopy(result());invalid['answer'][field]=value
    assert run(answer_fn=lambda *a,**k: invalid)['status']=='refused'


def test_correction_and_token_budgets_are_bounded():
    with pytest.raises(ValueError):
        run(max_corrections=2)
    assert run(reported_token_stop=1)['status']=='refused'


def test_local_model_rejects_external_or_credentialed_urls():
    from financial_report_rag.agent_workflow import local_chat_model
    for url in ('https://example.com','http://user:pass@localhost:9876','http://localhost:9876/x'):
        with pytest.raises(ValueError):
            local_chat_model(base_url=url, model='test')


def test_source_changed_only_at_publication_is_rejected():
    count=0
    def engine(*args, **kwargs):
        nonlocal count
        count+=1
        output=result()
        if count==4:
            output['answer']['value']='999'
        return output
    assert run(answer_fn=engine)['status']=='refused'
    assert count==4


def test_optional_audit_records_raw_responses_outside_public_result():
    from financial_report_rag.agent_workflow import LangChainReviewer, run_collaboration
    audit=[]
    answer=run_collaboration('贵州茅台2024财年营业收入',as_of='2025-06-01',
                             worker=LangChainReviewer(ScriptedModel(),audit=audit.append),
                             verifier=LangChainReviewer(ScriptedModel(),audit=audit.append),
                             answer_fn=lambda *a,**k:result())
    assert answer['status']=='answered'
    assert len(audit)==4
    assert {r['role'] for r in audit}=={'evidence-worker','verifier'}
    assert any(r['tool_calls'] for r in audit)
    assert 'raw_responses' not in answer


def test_timed_out_model_call_remains_visible_with_incomplete_usage():
    class TimeoutOnFinal(ScriptedModel):
        def _generate(self,messages,**kwargs):
            if any(isinstance(m,ToolMessage) for m in messages):
                raise TimeoutError('private')
            return super()._generate(messages,**kwargs)
    output=run(worker=TimeoutOnFinal())
    assert output['status']=='refused'
    assert output['collaboration']['model_calls']==2
    assert output['collaboration']['usage_complete'] is False
