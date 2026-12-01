from copy import deepcopy

import pytest
from subtitle_index.program_postings.service import execute, inspect, schema
from subtitle_index.program_postings.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "word_streams": [
        {
            "program": "NB-708",
            "revision": 2,
            "terms": [
                {"term": "桥南", "ordinal": 1, "start": 0, "end": 2},
                {"term": "供水", "ordinal": 2, "start": 3, "end": 5},
                {"term": "检修", "ordinal": 3, "start": 6, "end": 8},
            ],
            "length": 3,
        },
        {
            "program": "NB-721",
            "revision": 1,
            "terms": [
                {"term": "供水", "ordinal": 1, "start": 0, "end": 2},
                {"term": "供水", "ordinal": 3, "start": 6, "end": 8},
            ],
            "length": 2,
        },
        {
            "program": "NB-733",
            "revision": 1,
            "terms": [
                {"term": "道路", "ordinal": 1, "start": 0, "end": 2},
                {"term": "通行", "ordinal": 2, "start": 3, "end": 5},
            ],
            "length": 2,
        },
    ],
    "stop_terms": ["通报"],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_program_postings_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "broadcast_index.供水.df") == 2
    assert value_at(payload, "broadcast_index.供水.postings.NB-721.1") == [3, 6, 8]


def test_empty_collection_does_not_compute_invalid_idf(inputs):
    amendment = {"word_streams": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "broadcast_index") == {}
    assert value_at(payload, "broadcast_docs") == {}


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "program_postings"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["word_streams"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "word_streams"
    assert "word_streams" in schema()["required"]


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
