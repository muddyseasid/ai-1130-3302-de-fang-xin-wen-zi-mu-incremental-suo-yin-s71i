from .contracts import BroadcastTerms
import re
import unicodedata as ud


def calculate(request: BroadcastTerms) -> dict:
    active_captions = request.active_captions
    stop_terms = request.stop_terms

    def token_form(text):
        return ud.normalize("NFKC", text).casefold()

    stop = {token_form(term) for term in stop_terms}
    word_streams = []
    for caption in active_captions:
        positions = []
        ordinal = 0
        for matched in re.finditer(r"[^\W_]+", caption["text"]):
            label = token_form(matched.group())
            ordinal += 1
            if label in stop:
                continue
            positions.append(
                {"term": label, "ordinal": ordinal, "start": matched.start(), "end": matched.end()}
            )
        word_streams.append(
            {
                "program": caption["program"],
                "revision": caption["revision"],
                "terms": positions,
                "length": len(positions),
            }
        )
    return {"word_streams": word_streams}


def review(request: BroadcastTerms, output: dict) -> dict:
    if not (len(output["word_streams"]) == len(request.active_captions)):
        raise ValueError("broadcast_terms" + " 结果无法与业务输入对账")
    result = {
        "indexed_segments": sum(stream["length"] for stream in output["word_streams"]),
        "programs_with_no_words": sum(not stream["length"] for stream in output["word_streams"]),
        "configured_stop_terms": len(set(request.stop_terms)),
    }
    return result
