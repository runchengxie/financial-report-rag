"""Synthetic blind inputs; no labels, real reports, downloads, or model weights."""
import hashlib
import json
import os
from types import SimpleNamespace

import pytest

from financial_report_rag import a_share, human_run


def blind(*questions):
    return {'schema': 'human-evaluation-input-v1', 'freeze_sha256': 'a' * 64,
            'questions': [{'id': str(i), 'question': q, 'cutoff': '2025-06-01'}
                          for i, q in enumerate(questions)]}


def setup_run(tmp_path, value):
    source = tmp_path / 'input.json'
    source.write_text(json.dumps(value))
    root = tmp_path / 'acquired'
    root.mkdir()
    return source, tmp_path / 'run', root


@pytest.mark.parametrize('change', [
    lambda p: p.update(expected_action='answer'),
    lambda p: p.update(schema='bad'),
    lambda p: p.update(freeze_sha256='A' * 64),
    lambda p: p.update(questions=[]),
    lambda p: p['questions'][0].update(expected_value='1'),
    lambda p: p['questions'][0].update(cutoff='2025-02-30'),
    lambda p: p['questions'][0].update(cutoff='20250601'),
    lambda p: p['questions'][0].update(question=' '),
    lambda p: p['questions'].append(dict(p['questions'][0])),
])
def test_bad_input_never_plans(tmp_path, monkeypatch, change):
    value = blind('贵州茅台2024财年营业收入')
    change(value)
    args = setup_run(tmp_path, value)
    monkeypatch.setattr(a_share, 'parse_a_share_query', lambda *a, **k: pytest.fail('planned'))
    with pytest.raises(ValueError):
        human_run.run(*args)
    assert not args[1].exists()


def test_duplicate_json_keys_rejected():
    with pytest.raises(ValueError, match='Duplicate JSON'):
        human_run.read_input(b'{"schema":1,"schema":2}')


def test_write_once_and_status_mapping(tmp_path):
    args = setup_run(tmp_path, blind('贵州茅台营业收入', '贵州茅台2024财年EBITDA'))
    environment = dict(os.environ)
    manifest = human_run.run(*args)
    assert dict(os.environ) == environment
    answers = json.loads((args[1] / 'answers.json').read_bytes())
    assert answers['answers'] == [{'id': '0', 'action': 'clarify'},
                                  {'id': '1', 'action': 'refuse'}]
    assert manifest['input_sha256'] == hashlib.sha256((args[1] / 'input.json').read_bytes()).hexdigest()
    before = {p: p.read_bytes() for p in args[1].rglob('*') if p.is_file()}
    with pytest.raises(FileExistsError):
        human_run.run(*args)
    assert before == {p: p.read_bytes() for p in args[1].rglob('*') if p.is_file()}


def test_cutoff_refusal_records_excluded_profile_without_loading(tmp_path, monkeypatch):
    value = blind('贵州茅台2024财年营业收入')
    value['questions'][0]['cutoff'] = '2024-01-01'
    args = setup_run(tmp_path, value)
    monkeypatch.setattr(a_share, 'load_report', lambda *a, **k: pytest.fail('loaded'))
    manifest = human_run.run(*args)
    assert manifest['selected_profiles'][0]['sha256'] == a_share.PROFILES['600519-2024']['sha256']
    raw = json.loads((args[1] / 'raw/000001.json').read_bytes())
    assert raw['output'] == {'status': 'refused', 'code': 'evidence_unavailable'}
    assert json.loads((args[1] / 'answers.json').read_bytes())['answers'] == [
        {'id': '0', 'action': 'refuse'}]


def test_missing_corpus_aborts_not_refusal(tmp_path, monkeypatch):
    args = setup_run(tmp_path, blind('贵州茅台2024财年营业收入'))
    from financial_report_rag import cninfo
    monkeypatch.setattr(cninfo, 'acquire_report', lambda *a, **k: pytest.fail('download'))
    with pytest.raises(FileNotFoundError):
        human_run.run(*args)
    assert not args[1].exists()


def test_backend_error_keeps_incremental_raw_without_answers(tmp_path, monkeypatch):
    args = setup_run(tmp_path, blind('贵州茅台营业收入', '贵州茅台营业收入'))
    original = a_share.answer_plan
    count = 0

    def fail_second(plan, **kwargs):
        nonlocal count
        count += 1
        if count == 2:
            raise RuntimeError('private path and question')
        return original(plan, **kwargs)

    monkeypatch.setattr(a_share, 'answer_plan', fail_second)
    with pytest.raises(RuntimeError):
        human_run.run(*args)
    assert (args[1] / 'raw/000001.json').is_file()
    assert not (args[1] / 'answers.json').exists()
    assert json.loads((args[1] / 'run.json').read_bytes())['status'] == 'failed'


def test_real_application_synthetic_extraction(tmp_path, monkeypatch):
    """Real verification, planning, parsing, indexing, retrieval and adaptation.

    Only PDF extraction is synthetic; the fixture is not a real disclosure.
    """
    import pypdf

    from financial_report_rag import cninfo, reports

    args = setup_run(tmp_path, blind('贵州茅台2024财年营业收入', '贵州茅台2024财年营业收入同比增长率'))
    folder = args[2] / 'synthetic'
    folder.mkdir()
    pdf = folder / 'report.pdf'
    pdf.write_bytes(b'%PDF-synthetic-extraction-fixture')
    profile = {**a_share.PROFILES['600519-2024'], 'pdf_page': 1,
               'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest()}
    monkeypatch.setitem(a_share.PROFILES, '600519-2024', profile)
    (folder / 'manifest.json').write_text(json.dumps(profile))
    text = '''主要会计数据 单位：元
2024年 2023年
营业收入 120,000.12 100,000.10
归属于上市公司股东的净利润 12,000.00 10,000.00
归属于上市公司股东的扣除非经常性损益的净利润 11,000.00 9,000.00
'''
    reader = lambda *a, **k: SimpleNamespace(pages=[SimpleNamespace(extract_text=lambda **k: text)])
    monkeypatch.setattr(pypdf, 'PdfReader', reader)
    monkeypatch.setattr(reports, 'PdfReader', reader)
    monkeypatch.setattr(cninfo, 'acquire_report', lambda *a, **k: pytest.fail('download'))
    manifest = human_run.run(*args)
    rows = json.loads((args[1] / 'answers.json').read_bytes())['answers']
    assert rows[0] == {'id': '0', 'action': 'answer', 'value': '120000.12', 'period': 'FY2024',
                       'currency': 'CNY', 'unit': 'CNY',
                       'citations': [{'report_sha256': profile['sha256'], 'page': 1}]}
    assert rows[1]['value'] == '20.0'
    assert rows[1]['unit'] == 'percent'
    assert len(rows[1]['citations']) == 2  # Both comparative citations retained.
    raw = json.loads((args[1] / 'raw/000001.json').read_bytes())
    citation = raw['output']['answer']['citations'][0]
    assert citation['quote'] and citation['source_unit'] == '元'
    assert citation['sha256'] == profile['sha256']
    assert manifest['sources'][0]['manifest_sha256'] == hashlib.sha256(
        (folder / 'manifest.json').read_bytes()).hexdigest()
    assert sorted(p.name for p in folder.iterdir()) == ['manifest.json', 'report.pdf']


    # Exercise the actual custodian scoring contract using synthetic test-only
    # attestations. These are fixtures, not a claim of human authorship.
    from financial_report_rag import human_evaluation as handoff

    pack = handoff.template(20)
    pack['provenance'] = {
        'author': 'SYNTHETIC-TEST-AUTHOR', 'reviewer': 'SYNTHETIC-TEST-REVIEWER',
        'human_authored': True, 'human_review_confirmed': True, 'independent_of_system': True,
    }
    for i, gold in enumerate(pack['questions']):
        growth = bool(i % 2)
        gold.update(
            question=('贵州茅台2024财年营业收入同比增长率' if growth else
                      '贵州茅台2024财年营业收入'),
            cutoff='2025-06-01', expected_action='answer',
            expected_value='20.0' if growth else '120000.12', period='FY2024',
            currency='CNY', unit='percent' if growth else 'CNY',
            citations=[{'source_path': str(pdf), 'report_sha256': profile['sha256'],
                        'page': 1, 'published': profile['published']}] * (2 if growth else 1),
        )
    labels = tmp_path / 'synthetic-labels.json'
    labels.write_text(json.dumps(pack))
    handoff.freeze(labels, tmp_path / 'synthetic-freeze')
    exported = tmp_path / 'synthetic-blind.json'
    handoff.export_questions(tmp_path / 'synthetic-freeze', exported)
    scored_run = tmp_path / 'synthetic-scored-run'
    human_run.run(exported, scored_run, args[2])
    score = handoff.score(tmp_path / 'synthetic-freeze', scored_run / 'answers.json',
                          tmp_path / 'synthetic-score.json')
    assert score['passed'] == score['total'] == 20
    assert manifest['runtime']['dependencies']['pypdf']
    assert manifest['project_files_sha256']['uv.lock']


def test_cli_error_does_not_echo_paths_or_questions(tmp_path, monkeypatch, capsys):
    import sys
    args = setup_run(tmp_path, blind('private question'))
    monkeypatch.setattr(sys, 'argv', ['human_run', '--input', str(args[0]),
                                    '--output-dir', str(args[1]), '--corpus-root', str(args[2])])
    monkeypatch.setattr(human_run, 'run', lambda *a: (_ for _ in ()).throw(
        OSError('private question /private/path')))
    with pytest.raises(SystemExit) as error:
        human_run.main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert 'private' not in captured.err and str(tmp_path) not in captured.err
    assert captured.out == ''


@pytest.mark.parametrize('field,value', [
    ('value', 'NaN'), ('value', 'Infinity'), ('unit', ''), ('year', True),
    ('sha256', 'not-a-hash'), ('pdf_page', True), ('pdf_page', 0), ('currency', ' '),
])
def test_backend_answer_contract_rejected(field, value):
    result = {'status': 'answered', 'answer': {
        'value': '1.00', 'year': 2024, 'unit': 'CNY',
        'citations': [{'sha256': 'b' * 64, 'pdf_page': 1, 'currency': 'CNY'}]}}
    if field in ('sha256', 'pdf_page', 'currency'):
        result['answer']['citations'][0][field] = value
    else:
        result['answer'][field] = value
    with pytest.raises(ValueError):
        human_run.adapt_answer('synthetic', result)


def test_final_manifest_failure_removes_answers(tmp_path, monkeypatch):
    args = setup_run(tmp_path, blind('贵州茅台营业收入'))
    write = human_run.write_artifact

    def fail_complete(path, value):
        if path.name == 'run.json' and value['status'] == 'complete':
            raise OSError('synthetic final publication failure')
        return write(path, value)

    monkeypatch.setattr(human_run, 'write_artifact', fail_complete)
    with pytest.raises(OSError):
        human_run.run(*args)
    assert not (args[1] / 'answers.json').exists()
    assert (args[1] / 'raw/000001.json').exists()
    assert json.loads((args[1] / 'run.json').read_bytes())['status'] == 'failed'
