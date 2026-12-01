from copy import deepcopy

import pytest
from subtitle_index.submission_clock.service import execute, inspect, schema
from subtitle_index.submission_clock.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "events": [
        {
            "program": "NB-708",
            "rev": 1,
            "known": 1,
            "effective": 2,
            "action": "publish",
            "text": "桥北 供水 维修",
        },
        {
            "program": "NB-708",
            "rev": 2,
            "known": 4,
            "effective": 4,
            "action": "publish",
            "text": "桥南 供水 检修",
        },
        {
            "program": "NB-708",
            "rev": 3,
            "known": 12,
            "effective": 6,
            "action": "withdraw",
            "text": "",
        },
        {
            "program": "NB-721",
            "rev": 1,
            "known": 2,
            "effective": 3,
            "action": "publish",
            "text": "供水 通报 供水",
        },
        {
            "program": "NB-733",
            "rev": 1,
            "known": 8,
            "effective": 8,
            "action": "publish",
            "text": "道路 通行",
        },
    ],
    "as_of": 9,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_submission_clock_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "future_caption_count") == 1
    assert value_at(payload, "visible_captions.1.rev") == 2


def test_late_withdrawal_is_invisible_to_historical_index(inputs):
    amendment = {"as_of": 4}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "future_caption_count") == 2
    assert value_at(payload, "visible_captions.1.rev") == 2


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "submission_clock"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["events"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "events"
    assert "events" in schema()["required"]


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
