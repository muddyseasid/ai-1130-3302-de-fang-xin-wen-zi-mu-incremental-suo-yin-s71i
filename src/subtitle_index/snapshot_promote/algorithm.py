from .contracts import SnapshotPromote

from .dispatch import handoff


def calculate(request: SnapshotPromote) -> dict:
    broadcast_index = request.broadcast_index
    broadcast_docs = request.broadcast_docs
    index_sha = request.index_sha
    must_retain = request.must_retain
    required_programs = request.required_programs
    minimum_documents = request.minimum_documents
    revision_conflicts = request.revision_conflicts
    if minimum_documents < 1:
        raise ValueError("minimum document count")
    missing_terms = sorted(set(must_retain) - broadcast_index.keys())
    missing_programs = sorted(set(required_programs) - broadcast_docs.keys())
    problems = []
    if revision_conflicts:
        problems.append("REVISION_COLLISION")
    if missing_terms:
        problems.append("MANDATORY_TERM_MISSING")
    if missing_programs:
        problems.append("MANDATORY_PROGRAM_MISSING")
    if len(broadcast_docs) < minimum_documents:
        problems.append("DOCUMENT_COUNT_LOW")
    outcome = {
        "decision": "KEEP_PREVIOUS" if problems else "PROMOTE_SNAPSHOT",
        "snapshot": None if problems else index_sha,
        "document_count": len(broadcast_docs),
        "term_count": len(broadcast_index),
        "missing_terms": missing_terms,
        "missing_programs": missing_programs,
        "revision_conflicts": sorted(set(revision_conflicts)),
        "reasons": problems,
    }
    outcome["handoff"] = handoff(request, outcome)
    return outcome


def review(request: SnapshotPromote, output: dict) -> dict:
    if not (bool(output["snapshot"]) != bool(output["reasons"])):
        raise ValueError("snapshot_promote" + " 结果无法与业务输入对账")
    result = {
        "required_term_count": len(set(request.must_retain)),
        "mandatory_programs_missing": len(output["missing_programs"]),
        "release_block_reasons": len(output["reasons"]),
    }
    return result
