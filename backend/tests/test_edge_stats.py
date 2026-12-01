from app.services.diagnosis import ConceptState
from app.services.edge_stats import edge_strengths

WEAK, OK = ConceptState(0.2, 2), ConceptState(0.8, 2)
EDGES = [("loop-logic", "variable-update"), ("loop-logic", "indentation-blocks")]


def test_strength_counts_students_weak_in_both():
    students = [
        {"loop-logic": WEAK, "variable-update": WEAK, "indentation-blocks": OK},
        {"loop-logic": WEAK, "variable-update": WEAK, "indentation-blocks": OK},
        {"loop-logic": WEAK, "variable-update": OK, "indentation-blocks": OK},
        {"loop-logic": OK, "variable-update": WEAK},  # not weak in the concept: ignored
    ]
    stats = {s.prerequisite_id: s for s in edge_strengths(EDGES, students)}
    update = stats["variable-update"]
    assert (update.support, update.both_weak) == (3, 2)
    assert update.strength == round(3 / 5, 3)  # (2 + 1) / (3 + 2)
    assert stats["indentation-blocks"].strength == round(1 / 5, 3)
    assert [s.prerequisite_id for s in edge_strengths(EDGES, students)][0] == "variable-update"


def test_untested_prerequisites_and_min_support():
    students = [{"loop-logic": WEAK}]  # prerequisites never tested
    assert edge_strengths(EDGES, students) == []
    one = [{"loop-logic": WEAK, "variable-update": WEAK}]
    assert len(edge_strengths(EDGES, one, min_support=1)) == 1
    assert edge_strengths(EDGES, one, min_support=2) == []


def test_teacher_endpoint_uses_the_demo_class(demo_client):
    response = demo_client.get("/api/teacher/edges", params={"min_support": 1})
    assert response.status_code == 200
    rows = response.json()
    assert rows, "demo class should give at least one edge"
    assert all(0 < row["strength"] < 1 for row in rows)
    strengths = [row["strength"] for row in rows]
    assert strengths == sorted(strengths, reverse=True)
