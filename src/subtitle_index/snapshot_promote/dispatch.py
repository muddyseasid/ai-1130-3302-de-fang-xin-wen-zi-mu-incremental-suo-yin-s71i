from .contracts import SnapshotPromote


def handoff(request: SnapshotPromote, outcome: dict) -> dict:
    """由文档快照和权重倒排生成台站同步指令，所有强制节目被收录后才移交。"""
    if outcome["decision"] == "KEEP_PREVIOUS":
        return {
            "promote": None,
            "retry_programs": sorted(
                set(outcome["missing_programs"]) | set(outcome["revision_conflicts"])
            ),
            "rescan_terms": outcome["missing_terms"],
        }
    priority_terms = []
    for term in sorted(set(request.must_retain)):
        listing = request.broadcast_index[term]
        positions = {
            program: matches[0] for program, matches in listing["postings"].items() if matches
        }
        priority_terms.append(
            {"term": term, "audited_frequency": listing["df"], "first_cue": positions}
        )
    manifest = []
    for program, summary in sorted(request.broadcast_docs.items()):
        revision, token_length = summary
        manifest.append(
            {
                "program": program,
                "broadcast_revision": revision,
                "indexed_tokens": token_length,
                "forced": program in request.required_programs,
            }
        )
    return {"promote": outcome["snapshot"], "manifest": manifest, "priority_terms": priority_terms}
