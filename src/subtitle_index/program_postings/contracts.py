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


POLICY = "构造有位置倒排和可重现的文档统计。词表规则更改会使旧指纹失效。"
STAGE = "program_postings"


class WordStreamsRow(TypedDict):
    length: StrictInt
    program: StrictStr
    revision: StrictInt
    terms: list[JsonValue]


class ProgramPostings(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    word_streams: list[WordStreamsRow]
    stop_terms: list[StrictStr]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(stream["length"] != len(stream["terms"]) for stream in self.word_streams):
            raise ValueError("倒排词流长度与字幕位置条目数不符")
        if any(any(not term["term"] for term in stream["terms"]) for stream in self.word_streams):
            raise ValueError("倒排词项不可为空")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ProgramPostings:
    try:
        return ProgramPostings.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ProgramPostings.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
