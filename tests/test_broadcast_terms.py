from copy import deepcopy

import pytest
from subtitle_index.broadcast_terms.service import execute, inspect, schema
from subtitle_index.broadcast_terms.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "active_captions": [
        {"program": "NB-708", "revision": 2, "text": "桥南 供水 检修"},
        {"program": "NB-721", "revision": 1, "text": "供水 通报 供水"},
        {"program": "NB-733", "revision": 1, "text": "道路 通行"},
    ],
    "stop_terms": ["通报"],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_broadcast_terms_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "word_streams.1.terms.1.ordinal") == 3
    assert value_at(payload, "word_streams.1.terms.1.start") == 6


def test_compatibility_characters_do_not_move_program_anchors(inputs):
    amendment = {"active_captions": [{"program": "NB-X", "revision": 1, "text": "Ａß 🔊 供水"}]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "word_streams.0.terms.0.term") == "ass"
    assert value_at(payload, "word_streams.0.terms.1.start") == 5


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "broadcast_terms"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["active_captions"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "active_captions"
    assert "active_captions" in schema()["required"]


def test_stage_observations_are_present_and_stable(inputs):
    stage_record = inspect(inputs)
    assert stage_record["observations"]
    assert stage_record["observations"] == inspect(inputs)["observations"]


def test_stage_never_mutates_the_request(inputs):
    pristine = deepcopy(inputs)
    first = execute(inputs)
    second = execute(inputs)
    assert inputs == pristine
    assert first == second
    assert first is not second
