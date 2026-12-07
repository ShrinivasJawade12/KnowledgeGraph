import json

import pytest

from studygraph import subjects
from studygraph.config import settings


@pytest.fixture
def registry_file(tmp_path, monkeypatch):
    path = tmp_path / "subjects.json"
    path.write_text(json.dumps([{"id": "ml", "name": "Machine Learning", "subject_id": "subject7_ml",
                                 "doc_id": "Machine_Learning", "icon": "🤖", "description": ""}]),
                    encoding="utf-8")
    monkeypatch.setattr(settings, "subjects_file", path)
    return path


def test_registry_is_read_from_file(registry_file):
    assert [s["id"] for s in subjects.registry()] == ["ml"]


def test_missing_registry_file_is_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "subjects_file", tmp_path / "nope.json")
    assert subjects.registry() == []


def test_find_by_id_subject_id_or_db(registry_file):
    assert subjects.find("ml")["name"] == "Machine Learning"
    assert subjects.find("subject7_ml")["id"] == "ml"
    assert subjects.find("subject9_cloud_computing") is None
    found = subjects.find("subject9_cloud_computing", ["subject9_cloud_computing"])
    assert found["name"] == "Cloud Computing" and found["subject_id"] == "subject9_cloud_computing"


def test_names_and_doc_mapping(registry_file):
    assert subjects.name_for_subject_id("subject7_ml") == "Machine Learning"
    assert subjects.name_for_subject_id("subject3_deep_learning") == "Deep Learning"
    assert subjects.for_doc("Machine_Learning")["subject_id"] == "subject7_ml"
    new = subjects.for_doc("Natural Language Processing")
    assert new["subject_id"] == "subject_natural_language_processing"
    assert new["name"] == "Natural Language Processing"


def test_default_registry_keeps_existing_data_science_mapping():
    ds = subjects.for_doc("Data_Science")
    assert ds["id"] == "data_science" and ds["subject_id"] == "subject1_data_science"
