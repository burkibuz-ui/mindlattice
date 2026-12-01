# learn how strong each prerequisite edge is from the whole class.
# for an edge prereq -> concept: among students who are weak in `concept` and were tested on
# `prereq`, how many are weak in `prereq` too? smoothed with a Beta(1, 1) prior so a single
# student doesn't give 0% or 100%.

from dataclasses import dataclass

from .diagnosis import ConceptState
from .mastery import WEAK_THRESHOLD


@dataclass(frozen=True)
class EdgeStat:
    prerequisite_id: str
    concept_id: str
    strength: float  # estimated P(prereq weak | concept weak)
    support: int  # students weak in the concept with evidence on the prerequisite
    both_weak: int


def is_weak(state: ConceptState | None) -> bool:
    return state is not None and state.evidence_count > 0 and state.score < WEAK_THRESHOLD


def edge_strengths(edges: list[tuple[str, str]], students: list[dict[str, ConceptState]],
                   min_support: int = 1) -> list[EdgeStat]:
    # edges are (concept, prerequisite) pairs, same as ConceptGraph
    stats = []
    for concept_id, prereq_id in edges:
        support = both = 0
        for states in students:
            prereq = states.get(prereq_id)
            if not is_weak(states.get(concept_id)) or prereq is None or prereq.evidence_count == 0:
                continue
            support += 1
            both += is_weak(prereq)
        if support < min_support:
            continue
        stats.append(EdgeStat(prereq_id, concept_id, round((both + 1) / (support + 2), 3), support, both))
    return sorted(stats, key=lambda s: (-s.strength, -s.support, s.prerequisite_id, s.concept_id))
