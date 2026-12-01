from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "上线闸按强制检索词、节目覆盖和不一致修订检验快照。"
STAGE = "snapshot_promote"


class SnapshotPromote(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    broadcast_index: dict[str, JsonValue]
    broadcast_docs: dict[str, JsonValue]
    index_sha: StrictStr
    must_retain: list[StrictStr]
    required_programs: list[StrictStr]
    minimum_documents: StrictInt
    revision_conflicts: list[StrictStr]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not key.strip() for key in self.required_programs):
            raise ValueError("覆盖节目清单含空编号")
        if len(self.index_sha) != 64:
            raise ValueError("候选索引指纹长度有误")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> SnapshotPromote:
    try:
        return SnapshotPromote.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = SnapshotPromote.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
