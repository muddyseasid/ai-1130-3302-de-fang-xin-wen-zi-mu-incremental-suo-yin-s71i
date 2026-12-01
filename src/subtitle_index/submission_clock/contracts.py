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


POLICY = "冻结入库水位和播出生效时间，记录尚未对旧快照可见的事件数。"
STAGE = "submission_clock"


class EventsRow(TypedDict):
    action: StrictStr
    effective: StrictInt
    known: StrictInt
    program: StrictStr
    rev: StrictInt
    text: StrictStr


class SubmissionClock(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    events: list[EventsRow]
    as_of: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.as_of < 0:
            raise ValueError("播出水位不能早于节目账起点")
        if len(self.events) > 100_000:
            raise ValueError("请按台站拆分播出事件批")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> SubmissionClock:
    try:
        return SubmissionClock.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = SubmissionClock.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
