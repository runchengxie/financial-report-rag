"""Run blinded questions with the offline, pinned A-share rules application."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
from datetime import date
from importlib.metadata import version
from pathlib import Path
from typing import Any

from pypdf.errors import PyPdfError

from financial_report_rag import a_share
from financial_report_rag.human_evaluation import ANSWERS_VERSION, _number, _outside, write_artifact

PLANNER = 'offline-a-share-rules-v1'


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def read_input(payload: bytes) -> dict[str, Any]:
    """Accept only the blind export; validate every row before planning any row."""
    value = json.loads(payload, object_pairs_hook=_object)
    if not isinstance(value, dict) or set(value) != {'schema', 'freeze_sha256', 'questions'}:
        raise ValueError('Expected only blind input fields')
    if value['schema'] != 'human-evaluation-input-v1':
        raise ValueError('Unsupported input schema')
    digest = value['freeze_sha256']
    if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Invalid freeze SHA-256')
    rows = value['questions']
    if not isinstance(rows, list) or not rows:
        raise ValueError('Questions must be a nonempty list')
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'id', 'question', 'cutoff'}:
            raise ValueError('Expected only blind question fields')
        for key in ('id', 'question', 'cutoff'):
            if not isinstance(row[key], str) or not row[key].strip():
                raise ValueError('Question fields must be nonempty strings')
        if row['id'] in seen:
            raise ValueError('Duplicate question ID')
        seen.add(row['id'])
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', row['cutoff']):
            raise ValueError('Cutoff must be YYYY-MM-DD')
        date.fromisoformat(row['cutoff'])
    return value


def adapt_answer(identifier: str, result: dict[str, Any]) -> dict[str, Any]:
    """Map application statuses without converting infrastructure errors to refusals."""
    status = result['status']
    actions = {'clarify': 'clarify', 'unsupported': 'refuse', 'refused': 'refuse'}
    if status in actions:
        return {'id': identifier, 'action': actions[status]}
    if status != 'answered':
        raise ValueError('Unexpected application status')
    answer = result['answer']
    citations = answer['citations']
    if not citations:
        raise ValueError('Answer has no source evidence')
    _number(answer['value'])
    if type(answer['year']) is not int or not 1 <= answer['year'] <= 9999:
        raise ValueError('Invalid answer period')
    if not isinstance(answer['unit'], str) or not answer['unit'].strip():
        raise ValueError('Invalid answer unit')
    for citation in citations:
        digest = citation['sha256']
        if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('Invalid citation hash')
        if type(citation['pdf_page']) is not int or citation['pdf_page'] < 1:
            raise ValueError('Invalid citation page')
        if not isinstance(citation['currency'], str) or not citation['currency'].strip():
            raise ValueError('Invalid answer currency')
    currencies = {c['currency'] for c in citations}
    if len(currencies) != 1:
        raise ValueError('Inconsistent source currencies')
    return {'id': identifier, 'action': 'answer', 'value': answer['value'],
            'period': f"FY{answer['year']}", 'currency': currencies.pop(),
            'unit': answer['unit'], 'citations': [
                {'report_sha256': c['sha256'], 'page': c['pdf_page']} for c in citations]}


def run(input_path: Path, output_dir: Path, corpus_root: Path) -> dict[str, Any]:
    """Execute once, using task-local corpus copies and no global environment changes.

    A failed run retains its partial artifacts and failed manifest. Use a new
    directory for a new attempt. No answers artifact is published on failure.
    """
    input_path = _outside(input_path)
    payload = input_path.read_bytes()
    blind = read_input(payload)
    root = _outside(corpus_root)
    if not root.is_dir():
        raise FileNotFoundError('Already acquired corpus directory is required')
    target = _outside(output_dir)
    if target == root or root in target.parents or target in root.parents:
        raise ValueError('Output and acquired corpus must be separate directory trees')
    if target == input_path or target in input_path.parents:
        raise ValueError('Output must not contain the input')
    if target.exists():
        raise FileExistsError('Run directory already exists; choose a new task directory')
    plans = [a_share.parse_a_share_query(row['question'], as_of=row['cutoff'])
             for row in blind['questions']]
    sources = {}
    selected_profiles = {}
    for plan in plans:
        if plan['status'] != 'ready':
            continue
        profiles = [p for p in a_share.PROFILES.values()
                    if p['company'] == plan['company'] and p['year'] == plan['year']]
        if len(profiles) != 1:
            continue  # The application will return unsupported_corpus.
        profile = profiles[0]
        selected_profiles[profile['source_identity']] = dict(profile)
        if profile['published'] > plan['as_of']:
            continue  # A legitimate evidence_unavailable refusal.
        key = f"{profile['stock_code']}-{profile['year']}"
        if key not in sources:
            path, metadata = a_share.load_report(profile['stock_code'], profile['year'],
                                                 root=root, acquire=False)
            sources[key] = (path, metadata, profile)
    # A source revision is a content digest, including uncommitted implementation.
    files = sorted(Path(__file__).parent.glob('*.py'))
    code = {p.name: _sha(p.read_bytes()) for p in files}
    revision = _sha(json.dumps(code, sort_keys=True).encode())
    project_root = next(
        (parent for parent in Path(__file__).resolve().parents
         if (parent / 'pyproject.toml').is_file() and (parent / 'uv.lock').is_file()),
        None,
    )
    project_files = {
        name: _sha(path.read_bytes())
        for name in ('pyproject.toml', 'uv.lock')
        if project_root is not None and (path := project_root / name).is_file()
    }
    runtime = {'python': platform.python_version(), 'dependencies': {
        name: version(name) for name in ('pypdf', 'llama-index-core', 'langgraph')
    }}
    manifest: dict[str, Any] = {
        'schema': 'human-evaluation-run-v1', 'status': 'running', 'planner': PLANNER,
        'freeze_sha256': blind['freeze_sha256'], 'input_sha256': _sha(payload),
        'revision': {'kind': 'python-source-sha256', 'sha256': revision, 'files': code},
        'runtime': runtime, 'project_files_sha256': project_files,
        'sources': [], 'selected_profiles': list(selected_profiles.values()),
    }
    target.mkdir(parents=True, exist_ok=False)
    try:
        with (target / 'input.json').open('xb') as stream:
            stream.write(payload)
        for key, (path, metadata, profile) in sources.items():
            folder = target / 'corpus' / key
            folder.mkdir(parents=True)
            source_manifest = path.with_name('manifest.json').read_bytes()
            if json.loads(source_manifest) != metadata:
                raise ValueError('Source manifest changed during the run')
            shutil.copyfile(path, folder / 'report.pdf')
            a_share.verify_report(folder / 'report.pdf', metadata, profile)
            with (folder / 'manifest.json').open('xb') as stream:
                stream.write(source_manifest)
            manifest['sources'].append({
                'source_path': str(path.resolve()), 'report_sha256': metadata['sha256'],
                'source_identity': metadata['source_identity'],
                'manifest_sha256': _sha(source_manifest),
                'pdf_page': profile['pdf_page'],
            })
        raw = []
        answers = []
        for ordinal, (row, plan) in enumerate(
            zip(blind['questions'], plans, strict=True), 1
        ):
            result = a_share.answer_plan(plan, root=target / 'corpus')
            record = {'id': row['id'], 'plan': plan, 'output': result}
            write_artifact(target / 'raw' / f'{ordinal:06d}.json', record)
            raw.append(record)
            answers.append(adapt_answer(row['id'], result))
        write_artifact(target / 'raw.json', {'planner': PLANNER, 'results': raw})
        submission = {'schema': ANSWERS_VERSION, 'freeze_sha256': blind['freeze_sha256'],
                      'answers': answers}
        write_artifact(target / 'answers.json', submission)
        manifest.update(status='complete', answers_sha256=_sha((target / 'answers.json').read_bytes()),
                        raw_sha256=_sha((target / 'raw.json').read_bytes()))
        write_artifact(target / 'run.json', manifest)
    except Exception as exc:
        (target / 'answers.json').unlink(missing_ok=True)
        manifest.update(status='failed', error_type=type(exc).__name__)
        write_artifact(target / 'run.json', manifest)
        raise
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--corpus-root', type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.input, args.output_dir, args.corpus_root)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, ImportError,
            IndexError, ArithmeticError, PyPdfError) as exc:
        parser.exit(2, f'Run aborted ({type(exc).__name__}). No completed run was published.\n')
    print('Blinded offline run saved.')


if __name__ == '__main__':
    main()
