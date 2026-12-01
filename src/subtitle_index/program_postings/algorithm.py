from .contracts import ProgramPostings
from collections import defaultdict
from hashlib import sha256
from math import log1p
import json


def calculate(request: ProgramPostings) -> dict:
    word_streams = request.word_streams
    stop_terms = request.stop_terms
    postings = defaultdict(dict)
    documents = {}
    for stream in word_streams:
        name = stream["program"]
        if name in documents:
            raise ValueError("duplicate program in word streams")
        documents[name] = [stream["revision"], stream["length"]]
        for token in stream["terms"]:
            occurrences = postings[token["term"]].setdefault(name, [])
            occurrences.append([token["ordinal"], token["start"], token["end"]])
    count = len(documents)
    index = {}
    for term, matches in sorted(postings.items()):
        df = len(matches)
        weight = round(log1p((count - df + 0.5) / (df + 0.5)), 6)
        index[term] = {"df": df, "weight": weight, "postings": dict(sorted(matches.items()))}
    manifest = {"documents": documents, "index": index, "remove": sorted(set(stop_terms))}
    encoded = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    return {
        "broadcast_index": index,
        "broadcast_docs": documents,
        "index_sha": sha256(encoded).hexdigest(),
    }


def review(request: ProgramPostings, output: dict) -> dict:
    if not (
        all(term["df"] == len(term["postings"]) for term in output["broadcast_index"].values())
    ):
        raise ValueError("program_postings" + " 结果无法与业务输入对账")
    result = {
        "posting_locations": sum(
            len(hits)
            for row in output["broadcast_index"].values()
            for hits in row["postings"].values()
        ),
        "posting_vocabulary": len(output["broadcast_index"]),
        "indexed_programs": len(output["broadcast_docs"]),
    }
    return result
