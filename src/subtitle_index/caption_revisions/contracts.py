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


POLICY = "按节目和修订号合并，修订号冲突时隔离节目并保留撤销证据。"
STAGE = "caption_revisions"


class VisibleCaptionsRow(TypedDict):
    action: StrictStr
    effective: NotRequired[StrictInt]
    known: NotRequired[StrictInt]
    program: StrictStr
    rev: StrictInt
    text: StrictStr


class CaptionRevisions(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    visible_captions: list[VisibleCaptionsRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(
            event["action"] == "withdraw" and str(event["text"]).strip()
            for event in self.visible_captions
        ):
            raise ValueError("撤稿公告不能带可播字幕")
        if any(not str(event["program"]).strip() for event in self.visible_captions):
            raise ValueError("修订必须归属节目单")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> CaptionRevisions:
    try:
        return CaptionRevisions.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = CaptionRevisions.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
