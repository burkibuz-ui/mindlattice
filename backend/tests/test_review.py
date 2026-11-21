from datetime import datetime, timedelta, timezone

import pytest

from app.models import Mastery
from app.services.review import (
    MAX_HALF_LIFE_DAYS, REVIEW_THRESHOLD, days_until_due, half_life_days, recall, review_item, review_queue,
)

NOW = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)


def days_ago(n: float) -> datetime:
    return NOW - timedelta(days=n)


def test_half_life_doubles_with_evidence_and_is_capped():
    assert [half_life_days(n) for n in (1, 2, 3, 4)] == [1, 2, 4, 8]
    assert half_life_days(500) == MAX_HALF_LIFE_DAYS
    with pytest.raises(ValueError):
        half_life_days(0)


def test_recall_halves_after_one_half_life():
    assert recall(0, 4) == 1
    assert recall(4, 4) == pytest.approx(0.5)
    assert recall(-1, 4) == 1  # clock skew shouldn't give recall > 1


def test_due_date_is_where_recall_hits_the_threshold():
    h = 8
    assert recall(days_until_due(h), h) == pytest.approx(REVIEW_THRESHOLD)


def test_unlearned_concepts_are_not_reviewed():
    assert review_item("loops", 0.5, 3, days_ago(30), NOW) is None
    assert review_item("loops", 0.9, 0, days_ago(30), NOW) is None


def test_concept_becomes_due_after_some_time():
    fresh = review_item("loops", 0.9, 1, NOW, NOW)
    assert not fresh.is_due and fresh.recall == 1
    old = review_item("loops", 0.9, 1, days_ago(2), NOW)
    assert old.is_due and old.recall == pytest.approx(0.25)


def test_naive_datetimes_are_treated_as_utc():
    item = review_item("loops", 0.9, 1, days_ago(2).replace(tzinfo=None), NOW)
    assert item.is_due and item.due_at.tzinfo is not None


def test_queue_puts_the_most_forgotten_first_then_upcoming_by_date():
    rows = [
        ("a", 0.9, 1, days_ago(1)),  # due, recall 0.5
        ("b", 0.9, 1, days_ago(3)),  # due, recall 0.125
        ("c", 0.9, 5, days_ago(1)),  # upcoming, half life 16 days
        ("d", 0.9, 3, days_ago(1)),  # upcoming, half life 4 days -> sooner than c
        ("e", 0.3, 2, days_ago(9)),  # weak, skipped
    ]
    queue = review_queue(rows, NOW)
    assert [i.concept_id for i in queue] == ["b", "a", "d", "c"]
    assert [i.is_due for i in queue] == [True, True, False, False]


def test_reviews_endpoint(client, student_id):
    good = "total = 0\nfor n in range(1, 6):\n    total = total + n\nprint(total)\n"
    for _ in range(3):  # push for-loops past the mastered threshold
        client.post(f"/api/students/{student_id}/attempts", json={"problem_id": "sum-1-to-5", "code": good})

    body = client.get(f"/api/students/{student_id}/reviews").json()
    assert body["due_count"] == 0
    assert "for-loops" in [i["concept_id"] for i in body["items"]]

    # pretend the student hasn't touched it for a month
    with client.app.state.session_factory() as db:
        row = db.get(Mastery, (student_id, "for-loops"))
        row.updated_at = datetime.now(timezone.utc) - timedelta(days=30)
        db.commit()

    body = client.get(f"/api/students/{student_id}/reviews").json()
    first = body["items"][0]
    assert body["due_count"] >= 1
    assert first["concept_id"] == "for-loops" and first["is_due"] and first["recall"] < REVIEW_THRESHOLD


def test_reviews_unknown_student_is_404(client):
    assert client.get("/api/students/999/reviews").status_code == 404
