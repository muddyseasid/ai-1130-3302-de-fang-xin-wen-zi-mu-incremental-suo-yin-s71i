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


POLICY = "分词用原始 Unicode 词段位置。对每个词段单独兼容归一，位置保持在原字幕。"
STAGE = "broadcast_terms"


class ActiveCaptionsRow(TypedDict):
    program: StrictStr
    revision: StrictInt
    text: StrictStr


class BroadcastTerms(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    active_captions: list[ActiveCaptionsRow]
    stop_terms: list[StrictStr]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not caption["text"].strip() for caption in self.active_captions):
            raise ValueError("有效节目必须含字幕词段")
        if any(not stop.strip() for stop in self.stop_terms):
            raise ValueError("停用词不得为空")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> BroadcastTerms:
    try:
        return BroadcastTerms.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = BroadcastTerms.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
