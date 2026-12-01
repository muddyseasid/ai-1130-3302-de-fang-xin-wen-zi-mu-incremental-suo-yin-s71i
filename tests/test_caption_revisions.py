from copy import deepcopy

import pytest
from subtitle_index.caption_revisions.service import execute, inspect, schema
from subtitle_index.caption_revisions.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "visible_captions": [
        {
            "action": "publish",
            "effective": 2,
            "known": 1,
            "program": "NB-708",
            "rev": 1,
            "text": "桥北 供水 维修",
        },
        {
            "action": "publish",
            "effective": 4,
            "known": 4,
            "program": "NB-708",
            "rev": 2,
            "text": "桥南 供水 检修",
        },
        {
            "action": "publish",
            "effective": 3,
            "known": 2,
            "program": "NB-721",
            "rev": 1,
            "text": "供水 通报 供水",
        },
        {
            "action": "publish",
            "effective": 8,
            "known": 8,
            "program": "NB-733",
            "rev": 1,
            "text": "道路 通行",
        },
    ]
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_caption_revisions_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "active_captions.0.text") == "桥南 供水 检修"
    assert value_at(payload, "revision_conflicts") == []


def test_equal_revision_conflicts_cannot_use_arrival_order(inputs):
    amendment = {
        "visible_captions": [
            {"program": "NB-X", "rev": 2, "action": "publish", "text": "更正"},
            {"program": "NB-X", "rev": 2, "action": "withdraw", "text": ""},
        ]
    }
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "active_captions") == []
    assert value_at(payload, "revision_conflicts") == ["NB-X"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "caption_revisions"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["visible_captions"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "visible_captions"
    assert "visible_captions" in schema()["required"]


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
