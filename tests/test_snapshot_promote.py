from copy import deepcopy

import pytest
from subtitle_index.snapshot_promote.service import execute, inspect, schema
from subtitle_index.snapshot_promote.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "broadcast_index": {
        "供水": {
            "df": 2,
            "weight": 0.470004,
            "postings": {"NB-708": [[2, 3, 5]], "NB-721": [[1, 0, 2], [3, 6, 8]]},
        },
        "桥南": {"df": 1, "weight": 0.980829, "postings": {"NB-708": [[1, 0, 2]]}},
        "检修": {"df": 1, "weight": 0.980829, "postings": {"NB-708": [[3, 6, 8]]}},
        "通行": {"df": 1, "weight": 0.980829, "postings": {"NB-733": [[2, 3, 5]]}},
        "道路": {"df": 1, "weight": 0.980829, "postings": {"NB-733": [[1, 0, 2]]}},
    },
    "broadcast_docs": {"NB-708": [2, 3], "NB-721": [1, 2], "NB-733": [1, 2]},
    "index_sha": "76073bc4739f403e237b44af032de588a07d6e7cf6bcdd68bd8da96746f1b96b",
    "must_retain": ["供水", "检修"],
    "required_programs": ["NB-708", "NB-721"],
    "minimum_documents": 2,
    "revision_conflicts": [],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_snapshot_promote_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "decision") == "PROMOTE_SNAPSHOT"
    assert value_at(payload, "document_count") == 3


def test_new_index_rule_cannot_reuse_an_incompatible_snapshot(inputs):
    amendment = {"must_retain": ["通报", "供水"]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "KEEP_PREVIOUS"
    assert value_at(payload, "missing_terms") == ["通报"]
    assert value_at(payload, "snapshot") == None


def test_unrelated_mandatory_terms_do_not_relax_program_coverage(inputs):
    amendment = {"required_programs": ["NB-799"]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "reasons") == ["MANDATORY_PROGRAM_MISSING"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "snapshot_promote"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["broadcast_index"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "broadcast_index"
    assert "broadcast_index" in schema()["required"]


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
