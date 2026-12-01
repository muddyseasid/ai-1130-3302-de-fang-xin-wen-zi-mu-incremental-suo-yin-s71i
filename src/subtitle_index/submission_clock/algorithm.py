from .contracts import SubmissionClock


def calculate(request: SubmissionClock) -> dict:
    events = request.events
    as_of = request.as_of
    visible = []
    pending = []
    invalid = []
    for event in events:
        key = str(event["program"])
        if not key.strip():
            invalid.append("blank_program")
            continue
        known = event["known"]
        effective = event["effective"]
        if type(known) is not int or type(effective) is not int or min(known, effective) < 0:
            invalid.append(key)
            continue
        if known > as_of or effective > as_of:
            pending.append(key)
        else:
            visible.append(event)
    visible.sort(
        key=lambda e: (e["program"], e["rev"], e["known"], e["effective"], e["action"], e["text"])
    )
    return {
        "visible_captions": visible,
        "future_caption_count": len(pending),
        "clock_rejections": sorted(invalid),
    }


def review(request: SubmissionClock, output: dict) -> dict:
    if not (
        len(request.events)
        == len(output["visible_captions"])
        + output["future_caption_count"]
        + len(output["clock_rejections"])
    ):
        raise ValueError("submission_clock" + " 结果无法与业务输入对账")
    result = {
        "known_caption_events": len(output["visible_captions"]),
        "deferred_caption_events": output["future_caption_count"],
        "rejected_clock_rows": len(output["clock_rejections"]),
    }
    known_event_states = {"publish": 0, "withdraw": 0}
    for metadata in output["visible_captions"]:
        state = metadata["action"]
        known_event_states[state] = known_event_states.get(state, 0) + 1
    result["publication_event_states"] = known_event_states
    result["last_received_caption_minute"] = max(
        (event["known"] for event in output["visible_captions"]), default=None
    )
    return result
