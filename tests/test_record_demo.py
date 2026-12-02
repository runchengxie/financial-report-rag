"""Recorder preflight rejects unsafe targets before optional browser imports."""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'record_demo.py'


@pytest.mark.parametrize('url', [
    'https://example.com', 'http://example.com',
    'http://user:secret@127.0.0.1:18754', 'http://127.0.0.1:18754/?token=secret',
])
def test_recording_rejects_nonlocal_or_credentialed_urls(tmp_path, url):
    result = subprocess.run([sys.executable, str(SCRIPT), '--url', url,
                             '--corpus-root', str(tmp_path), '--output-dir', str(tmp_path/'video')],
                            check=False, capture_output=True, text=True)
    assert result.returncode == 2
    assert 'local HTTP address' in result.stderr
    assert not (tmp_path/'video').exists()


def test_existing_recording_directory_is_preserved(tmp_path):
    saved = tmp_path/'existing.webm'
    saved.write_bytes(b'existing recording')
    result = subprocess.run([sys.executable, str(SCRIPT), '--corpus-root', str(tmp_path),
                             '--output-dir', str(tmp_path)], check=False, capture_output=True, text=True)
    assert result.returncode == 2
    assert saved.read_bytes() == b'existing recording'
