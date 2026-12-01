from .contracts import CaptionRevisions
from collections import defaultdict


def calculate(request: CaptionRevisions) -> dict:
    visible_captions = request.visible_captions
    revisions = defaultdict(lambda: defaultdict(set))
    for event in visible_captions:
        if type(event["rev"]) is not int or event["rev"] < 1:
            raise ValueError("invalid caption revision")
        action = event["action"]
        text = event["text"].strip()
        if action not in {"publish", "withdraw"} or (action == "publish" and not text):
            raise ValueError("invalid caption event")
        revisions[event["program"]][event["rev"]].add((action, text))
    active = []
    withdrawn = []
    conflicts = []
    for program, series in sorted(revisions.items()):
        rev = max(series)
        alternatives = series[rev]
        if len(alternatives) != 1:
            conflicts.append(program)
            continue
        action, text = next(iter(alternatives))
        if action == "withdraw":
            withdrawn.append(program)
        else:
            active.append({"program": program, "revision": rev, "text": text})
    return {
        "active_captions": active,
        "withdrawn_programs": withdrawn,
        "revision_conflicts": conflicts,
    }


def review(request: CaptionRevisions, output: dict) -> dict:
    if not (
        len({row["program"] for row in request.visible_captions})
        == len(output["active_captions"])
        + len(output["withdrawn_programs"])
        + len(output["revision_conflicts"])
    ):
        raise ValueError("caption_revisions" + " 结果无法与业务输入对账")
    result = {
        "active_program_count": len(output["active_captions"]),
        "withdrawn_program_count": len(output["withdrawn_programs"]),
        "conflicting_program_count": len(output["revision_conflicts"]),
    }
    return result
