"""
Unit tests for embeddings + recognizer logic. Face detection/encoding calls
are mocked so these tests run fast and without camera/dlib model downloads.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from recognition.embeddings import (  # noqa: E402
    average_embeddings, euclidean_distance, distance_to_confidence,
)
from recognition.recognizer import Recognizer, RecognitionResult  # noqa: E402


def make_embedding(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.normal(size=128)


def test_average_embeddings_shape():
    embs = [make_embedding(i) for i in range(5)]
    avg = average_embeddings(embs)
    assert avg.shape == (128,)


def test_average_embeddings_is_mean():
    a = np.array([1.0, 2.0, 3.0])
    b = np.array([3.0, 2.0, 1.0])
    avg = average_embeddings([a, b])
    np.testing.assert_allclose(avg, [2.0, 2.0, 2.0])


def test_euclidean_distance_zero_for_identical():
    a = make_embedding(1)
    assert euclidean_distance(a, a) == pytest.approx(0.0, abs=1e-9)


def test_euclidean_distance_symmetric():
    a, b = make_embedding(1), make_embedding(2)
    assert euclidean_distance(a, b) == pytest.approx(euclidean_distance(b, a))


def test_distance_to_confidence_decreases_with_distance():
    high_conf = distance_to_confidence(0.0, tolerance=0.5)
    low_conf = distance_to_confidence(0.9, tolerance=0.5)
    assert high_conf > low_conf
    assert 0.0 <= low_conf <= 1.0
    assert 0.0 <= high_conf <= 1.0


class FakeQueryRow:
    """Mimics the (student_id, embedding_path) tuples returned by list_all_embeddings."""
    pass


def test_recognizer_matches_closest_known_face(monkeypatch, tmp_path):
    recognizer = Recognizer()

    known_embedding = make_embedding(42)
    other_embedding = make_embedding(99)

    # Save fake embeddings to disk so load_embedding() works normally.
    known_path = tmp_path / "student_1.npy"
    other_path = tmp_path / "student_2.npy"
    np.save(known_path, known_embedding)
    np.save(other_path, other_embedding)

    fake_rows = [(1, str(known_path)), (2, str(other_path))]
    monkeypatch.setattr(
        "recognition.recognizer.queries.list_all_embeddings",
        lambda db: fake_rows,
    )

    fake_db = object()  # not used by the monkeypatched query
    recognizer.load_known_faces(fake_db, force=True)

    # A near-identical embedding to student 1 should match student 1.
    probe = known_embedding + np.random.default_rng(0).normal(scale=0.01, size=128)
    result = recognizer.recognize(fake_db, probe, tolerance=1.0)

    assert isinstance(result, RecognitionResult)
    assert result.matched is True
    assert result.student_id == 1


def test_recognizer_no_match_when_distance_exceeds_tolerance(monkeypatch, tmp_path):
    recognizer = Recognizer()
    known_embedding = make_embedding(1)
    known_path = tmp_path / "student_1.npy"
    np.save(known_path, known_embedding)

    monkeypatch.setattr(
        "recognition.recognizer.queries.list_all_embeddings",
        lambda db: [(1, str(known_path))],
    )

    far_probe = make_embedding(777) * 100  # deliberately far away
    result = recognizer.recognize(object(), far_probe, tolerance=0.1)

    assert result.matched is False
    assert result.student_id is None


def test_recognizer_empty_known_faces_returns_unmatched(monkeypatch):
    recognizer = Recognizer()
    monkeypatch.setattr(
        "recognition.recognizer.queries.list_all_embeddings",
        lambda db: [],
    )
    result = recognizer.recognize(object(), make_embedding(1))
    assert result.matched is False
    assert result.confidence == 0.0
