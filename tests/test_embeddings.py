"""Numeric unit tests with injected runtimes; these do not measure model quality."""

import sys
from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import pytest

from financial_report_rag.embeddings import embed_texts, fingerprint_model


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    (tmp_path / "model.onnx").write_bytes(b"synthetic model placeholder")
    (tmp_path / "tokenizer.json").write_text("{}")
    state = SimpleNamespace(calls=[], sessions=[], tokenizers=[], hidden=None, inputs=None)

    class FakeTokenizer:
        @classmethod
        def from_file(cls, path):
            instance = cls()
            instance.path = path
            state.tokenizers.append(instance)
            return instance

        def enable_truncation(self, **kwargs):
            self.max_length = kwargs["max_length"]

        def token_to_id(self, token):
            assert token == "<pad>"
            return 1

        def enable_padding(self, **kwargs):
            self.padding = kwargs

        def encode_batch(self, texts):
            state.calls.append(texts)
            length = min(3, self.max_length)
            return [SimpleNamespace(
                ids=[2, 3, 1][:length], attention_mask=[1, 1, 0][:length],
                type_ids=[0] * length,
            ) for _ in texts]

    class FakeSession:
        def __init__(self, path, sess_options, providers):
            state.sessions.append((path, sess_options, providers))

        def get_inputs(self):
            return [SimpleNamespace(name=name) for name in (
                state.inputs or ["attention_mask", "input_ids", "token_type_ids"]
            )]

        def get_outputs(self):
            return [SimpleNamespace(name="last_hidden_state")]

        def run(self, names, inputs):
            assert names == ["last_hidden_state"]
            assert all(value.dtype == np.int64 for value in inputs.values())
            state.last_inputs = inputs
            batch, length = inputs["input_ids"].shape
            hidden = np.tile([[2., 0.], [0., 4.], [100., 100.]], (batch, 1, 1))
            if state.hidden is not None:
                hidden = state.hidden(batch, length)
            return [hidden[:, :length]]

    monkeypatch.setitem(sys.modules, "tokenizers", SimpleNamespace(Tokenizer=FakeTokenizer))
    monkeypatch.setitem(sys.modules, "onnxruntime", SimpleNamespace(
        InferenceSession=FakeSession, SessionOptions=SimpleNamespace,
    ))
    return tmp_path, state


@pytest.mark.parametrize("kind", ["query", "passage"])
def test_prefix_pooling_normalization_and_batches(runtime, kind):
    path, state = runtime
    result = embed_texts(["财报", "earnings", "third"], model_dir=path, kind=kind, batch_size=2)
    # Mask excludes [100, 100]; mean is [1, 2], then normalized.
    np.testing.assert_allclose(result, np.tile([1 / np.sqrt(5), 2 / np.sqrt(5)], (3, 1)))
    assert state.calls == [[f"{kind}: 财报", f"{kind}: earnings"], [f"{kind}: third"]]
    _, options, providers = state.sessions[0]
    assert options.intra_op_num_threads == options.inter_op_num_threads == 2
    assert providers == ["CPUExecutionProvider"]


def test_truncation_and_optional_token_types(runtime):
    path, state = runtime
    state.inputs = ["input_ids", "attention_mask"]
    result = embed_texts(["text"], model_dir=path, max_length=1)
    assert result == [[1., 0.]]
    assert state.tokenizers[0].max_length == 1
    assert state.last_inputs["input_ids"].shape == (1, 1)
    assert set(state.last_inputs) == set(state.inputs)


@pytest.mark.parametrize("texts,kwargs", [
    ([], {}), ([""], {}), (["  "], {}), ([42], {}), ("text", {}),
    (["text"], {"kind": "document"}), (["text"], {"batch_size": 0}),
    (["text"], {"batch_size": True}), (["text"], {"max_length": 0}),
    (["text"], {"max_length": 513}),
])
def test_invalid_arguments(runtime, texts, kwargs):
    path, state = runtime
    with pytest.raises((ValueError, TypeError)):
        embed_texts(texts, model_dir=path, **kwargs)
    assert not state.sessions


@pytest.mark.parametrize("value", [0., np.nan, np.inf])
def test_rejects_zero_and_nonfinite_vectors(runtime, value):
    path, state = runtime
    state.hidden = lambda batch, length: np.full((batch, length, 2), value)
    with pytest.raises(ValueError, match="nonfinite|zero"):
        embed_texts(["text"], model_dir=path)


def test_local_files_required_and_no_path_cache(runtime, tmp_path):
    path, state = runtime
    other = tmp_path / "other"
    other.mkdir()
    with pytest.raises(FileNotFoundError):
        embed_texts(["text"], model_dir=other)
    for name in ("model.onnx", "tokenizer.json"):
        (other / name).write_bytes(b"different")
    embed_texts(["text"], model_dir=path)
    embed_texts(["text"], model_dir=other)
    assert [item[0] for item in state.sessions] == [
        str(path / "model.onnx"), str(other / "model.onnx")]
    assert len(state.tokenizers) == 2


def test_fingerprint_includes_external_weights(runtime):
    path, _ = runtime
    (path / "weights.data").write_bytes(b"weights")
    fingerprint = fingerprint_model(path)
    assert fingerprint == {"files": {
        name: sha256((path / name).read_bytes()).hexdigest()
        for name in ("model.onnx", "tokenizer.json", "weights.data")
    }}
    (path / "weights.data").write_bytes(b"changed")
    assert fingerprint_model(path) != fingerprint


def test_rejects_unknown_graph_input(runtime):
    path, state = runtime
    state.inputs = ["input_ids", "attention_mask", "unknown"]
    with pytest.raises(ValueError, match="Unsupported ONNX inputs"):
        embed_texts(["text"], model_dir=path)


def test_rejects_malformed_hidden_state(runtime):
    path, state = runtime
    state.hidden = lambda batch, length: np.zeros((batch, length))
    with pytest.raises(ValueError, match="shape"):
        embed_texts(["text"], model_dir=path)


def test_rejects_empty_attention_mask(runtime, monkeypatch):
    path, state = runtime
    embed_texts(["initial"], model_dir=path)
    tokenizer_class = type(state.tokenizers[0])
    original = tokenizer_class.encode_batch

    def encode_empty(self, texts):
        encodings = original(self, texts)
        for encoding in encodings:
            encoding.attention_mask = [0] * len(encoding.ids)
        return encodings

    monkeypatch.setattr(tokenizer_class, "encode_batch", encode_empty)
    with pytest.raises(ValueError, match="empty attention mask"):
        embed_texts(["text"], model_dir=path)
