"""Optional, local-only E5 embeddings. Importing this module needs no ML packages."""

from hashlib import sha256
from pathlib import Path


def _model_directory(model_dir):
    directory = Path(model_dir).expanduser().resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("model_dir must be a local directory")
    for name in ("model.onnx", "tokenizer.json"):
        if not (directory / name).is_file():
            raise FileNotFoundError(directory / name)
    return directory


def fingerprint_model(model_dir) -> dict:
    """Hash every local artifact, including any ONNX external weight files.

    Returns ``{"files": {relative_posix_path: sha256_hex}}``; no absolute paths
    or mutable process cache are included.
    """
    directory = _model_directory(model_dir)
    hashes = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            digest = sha256()
            with path.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(chunk)
            hashes[path.relative_to(directory).as_posix()] = digest.hexdigest()
    return {"files": hashes}


# Increment when adapter semantics change, including tokenization and pooling.
ADAPTER_REVISION = "e5-onnx-v1"


def embedding_provenance(*, max_length: int = 512, batch_size: int = 8) -> dict:
    """Resolve optional runtime versions only when explicitly requested.

    Missing distributions raise PackageNotFoundError. Importing the application
    and fingerprinting weights still require no model dependencies.
    """
    import platform
    from importlib.metadata import version

    return {
        "adapter": "financial_report_rag.embeddings.embed_texts",
        "adapter_revision": ADAPTER_REVISION,
        "runtime": {name: version(name) for name in ("onnxruntime", "tokenizers", "numpy")},
        "python": platform.python_version(),
        "configuration": {
            "provider": "CPUExecutionProvider",
            "intra_op_num_threads": 2,
            "inter_op_num_threads": 2,
            "pooling": "attention-mask-mean-float64",
            "prefixes": {"query": "query: ", "passage": "passage: "},
            "normalization": "L2",
            "padding": "right-batch-longest",
            "max_length": max_length,
            "batch_size": batch_size,
        },
    }


def embed_texts(
    texts, *, model_dir, kind="passage", batch_size=8, max_length=512
) -> list[list[float]]:
    """Embed nonblank strings with a local multilingual-e5-small ONNX model.

    ``kind`` is ``query`` or ``passage``. Prefixes are added by this function;
    callers should supply unprefixed text. Optional dependencies are imported
    only here. Each invocation owns its tokenizer/session, with CPU threads
    bounded to two, so different directories never share model state.
    """
    if kind not in ("query", "passage"):
        raise ValueError("kind must be 'query' or 'passage'")
    if isinstance(texts, (str, bytes)):
        raise TypeError("texts must be a nonempty iterable of nonblank strings")
    texts = list(texts)
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("texts must contain nonblank strings")
    for name, value in (("batch_size", batch_size), ("max_length", max_length)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if max_length > 512:
        raise ValueError("multilingual-e5-small supports max_length at most 512")
    directory = _model_directory(model_dir)

    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=max_length)
    pad_id = tokenizer.token_to_id("<pad>")
    if pad_id is None:
        raise ValueError("E5 tokenizer must define <pad>")
    tokenizer.enable_padding(pad_id=pad_id, pad_token="<pad>", direction="right")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 2
    session = ort.InferenceSession(
        str(directory / "model.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    input_names = [item.name for item in session.get_inputs()]
    supported = {"input_ids", "attention_mask", "token_type_ids"}
    if not {"input_ids", "attention_mask"}.issubset(input_names):
        raise ValueError("ONNX model must accept input_ids and attention_mask")
    if set(input_names) - supported:
        raise ValueError(f"Unsupported ONNX inputs: {set(input_names) - supported}")
    output_names = [item.name for item in session.get_outputs()]
    output_name = "last_hidden_state" if "last_hidden_state" in output_names else output_names[0]
    result = []
    dimension = None
    for start in range(0, len(texts), batch_size):
        encodings = tokenizer.encode_batch(
            [f"{kind}: {text}" for text in texts[start : start + batch_size]]
        )
        fields = {
            "input_ids": [encoding.ids for encoding in encodings],
            "attention_mask": [encoding.attention_mask for encoding in encodings],
            "token_type_ids": [encoding.type_ids for encoding in encodings],
        }
        inputs = {name: np.asarray(fields[name], dtype=np.int64) for name in input_names}
        mask = np.asarray(fields["attention_mask"], dtype=np.int64)
        if mask.ndim != 2 or mask.shape[1] > max_length or not np.isin(mask, [0, 1]).all():
            raise ValueError("Invalid tokenizer attention mask or sequence length")
        counts = mask.sum(axis=1, keepdims=True)
        if (counts == 0).any():
            raise ValueError("Cannot pool an empty attention mask")
        hidden = np.asarray(session.run([output_name], inputs)[0], dtype=np.float64)
        if hidden.ndim != 3 or hidden.shape[:2] != mask.shape or hidden.shape[2] == 0:
            raise ValueError("ONNX output must have shape (batch, tokens, dimensions)")
        if not np.isfinite(hidden).all():
            raise ValueError("ONNX output contains nonfinite values")
        if dimension is not None and hidden.shape[2] != dimension:
            raise ValueError("Inconsistent embedding dimensions across batches")
        dimension = hidden.shape[2]
        pooled = (hidden * mask[..., None]).sum(axis=1) / counts
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        if not np.isfinite(pooled).all() or not np.isfinite(norms).all() or (norms == 0).any():
            raise ValueError("Cannot normalize nonfinite or zero embedding vectors")
        result.extend((pooled / norms).tolist())
    return result
