"""Synthetic local HTTP responses; no real model is exercised here."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from financial_report_rag.local_model import plan_with_local_model

PLAN = {'company': 'Example Co', 'year': 2024, 'metric': 'revenue', 'operation': 'value'}


@pytest.fixture
def endpoint():
    state = {'content': json.dumps(PLAN), 'status': 200, 'requests': []}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            state['requests'].append((self.path, json.loads(self.rfile.read(
                int(self.headers['Content-Length']))), dict(self.headers)))
            self.send_response(state['status'])
            self.send_header('Location', 'http://example.com/stolen')
            self.end_headers()
            self.wfile.write(state.get('raw', json.dumps({
                'model': 'test-gguf', 'choices': [{'finish_reason': 'stop',
                    'message': {'content': state['content']}}],
                'usage': {'prompt_tokens': 80, 'completion_tokens': 25, 'total_tokens': 105},
            }).encode()))

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{server.server_port}/v1', state
    server.shutdown()
    server.server_close()
    thread.join()


def call(url, **kwargs):
    return plan_with_local_model('Example FY2024 revenue?', as_of=kwargs.pop('as_of', '2025-03-01'),
                                 base_url=url, model='local',
                                 companies={'Example Co': ['Example']}, **kwargs)


def test_request_and_ready(endpoint, monkeypatch):
    url, state = endpoint
    monkeypatch.setenv('http_proxy', 'http://invalid.example:1')
    result = call(url)
    assert result['status'] == 'ready'
    assert result['code'] == 'ready'
    assert {key: result[key] for key in PLAN} == PLAN
    assert result['as_of'] == '2025-03-01'
    assert result['model'] == 'test-gguf'
    assert result['usage']['total_tokens'] == 105
    assert result['latency_ms'] >= 0
    path, body, headers = state['requests'][0]
    assert path == '/v1/chat/completions'
    assert body['model'] == 'local'
    assert body['temperature'] == 0
    assert body['max_tokens'] == 256
    schema = body['response_format']
    assert schema['type'] == 'json_schema'
    assert schema['json_schema']['strict'] is True
    assert '2025-03-01' in body['messages'][0]['content']
    assert 'Example Co' in body['messages'][0]['content']
    assert not any(key.lower() == 'authorization' for key in headers)


@pytest.mark.parametrize('payload', [
    {**PLAN, 'year': True}, {**PLAN, 'year': 2100}, {**PLAN, 'company': 'Other'},
    {**PLAN, 'metric': 'profit'}, {**PLAN, 'operation': 'sql'},
    {**PLAN, 'sql': 'select 1'}, {**PLAN, 'as_of': '2099-01-01'},
    {'status': 'clarify', 'code': 'anything'}, {'status': 'unsupported', 'code': 'unsupported_query',
     'explanation': 'run code'}, [], None,
])
def test_untrusted_slots_rejected(endpoint, payload):
    url, state = endpoint
    state['content'] = json.dumps(payload)
    assert call(url)['code'] == 'invalid_response'


@pytest.mark.parametrize('content', ['{} {}', '```json\n{}\n```',
                                      '{"company":"Other","company":"Example Co"}', 'x' * 9000])
def test_strict_json(endpoint, content):
    url, state = endpoint
    state['content'] = content
    assert call(url)['status'] == 'refused'


@pytest.mark.parametrize('status,code', [('clarify', 'missing_year'),
                                          ('unsupported', 'unsupported_query')])
def test_explicit_outcomes(endpoint, status, code):
    url, state = endpoint
    state['content'] = json.dumps({'status': status, 'code': code})
    result = call(url)
    assert (result['status'], result['code']) == (status, code)


@pytest.mark.parametrize('url', ['https://localhost/v1', 'http://example.com/v1',
                                'http://user:secret@localhost/v1', 'http://127.0.0.2',
                                'http://localhost/v1?key=secret', 'http://localhost/#secret',
                                'http://localhost.evil/v1'])
def test_nonlocal_urls_refused(url):
    assert call(url)['code'] == 'invalid_base_url'


@pytest.mark.parametrize('cutoff', ['2025-02-29', '2025-1-01', None, '2025-01-01T00:00:00'])
def test_invalid_cutoff_does_not_contact_server(endpoint, cutoff):
    url, state = endpoint
    assert call(url, as_of=cutoff)['code'] == 'invalid_as_of'
    assert not state['requests']


def test_redirect_and_http_errors_are_sanitized(endpoint):
    url, state = endpoint
    for status in (302, 401, 500):
        state['status'] = status
        result = call(url)
        assert result['code'] == 'transport_error'
        assert 'example.com' not in str(result)
    assert len(state['requests']) == 3


def test_bounds_and_future_year(endpoint):
    url, state = endpoint
    state['content'] = json.dumps({**PLAN, 'year': 2026})
    assert call(url)['code'] == 'year_after_cutoff'
    assert call(url, timeout=float('nan'))['code'] == 'invalid_input'
    assert plan_with_local_model('x' * 4001, as_of='2025-01-01', base_url=url,
                                 model='local', companies={'Example Co': []})['code'] == 'invalid_input'


def test_envelope_size_and_invalid_json(endpoint):
    url, state = endpoint
    for raw in (b'x' * 65537, b'{broken', b'[]'):
        state['raw'] = raw
        assert call(url)['code'] == 'invalid_response'


@pytest.mark.parametrize('metric', ['net_income', 'attributable_net_income',
                                   'adjusted_attributable_net_income'])
def test_additional_metrics_and_growth(endpoint, metric):
    url, state = endpoint
    state['content'] = json.dumps({**PLAN, 'metric': metric, 'operation': 'growth'})
    result = call(url)
    assert (result['metric'], result['operation']) == (metric, 'growth')


def test_truncated_completion_refused(endpoint):
    url, state = endpoint
    state['raw'] = json.dumps({'choices': [{'finish_reason': 'length',
                              'message': {'content': json.dumps(PLAN)}}]}).encode()
    assert call(url)['code'] == 'invalid_response'


def test_zero_port_refused():
    assert call('http://localhost:0/v1')['code'] == 'invalid_base_url'


def test_transport_failure_sanitized(monkeypatch):
    import http.client

    def fail(*args, **kwargs):
        raise OSError('secret transport details')

    monkeypatch.setattr(http.client.HTTPConnection, 'connect', fail)
    result = call('http://localhost:8080/v1')
    assert result['code'] == 'transport_error'
    assert 'secret' not in str(result)


def test_bilingual_examples_are_sent_before_actual_question(endpoint):
    """The HTTP contract includes value, growth, adjusted and ambiguous demonstrations."""
    url, state = endpoint
    call(url)
    messages = state['requests'][0][1]['messages']
    demonstrations = [json.loads(message['content']) for message in messages[1:-1]
                      if message['role'] == 'assistant']
    assert {**PLAN, 'year': 2023} in demonstrations
    assert {**PLAN, 'year': 2023, 'metric': 'attributable_net_income',
            'operation': 'growth'} in demonstrations
    assert {**PLAN, 'year': 2023, 'metric': 'adjusted_attributable_net_income'} in demonstrations
    assert {**PLAN, 'year': 2023, 'metric': 'net_income'} in demonstrations
    assert {'status': 'clarify', 'code': 'ambiguous_query'} in demonstrations
    assert messages[-1] == {'role': 'user', 'content': 'Example FY2024 revenue?'}
