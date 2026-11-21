# spaced repetition for concepts the student already knows.
# recall is modelled as exponential forgetting: recall(t) = 2 ** (-t / half_life)
# every new piece of evidence doubles the half life, so well-practised concepts come back less often.
# a concept is due for review once its estimated recall drops below REVIEW_THRESHOLD.

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .learning_path import MASTERED_THRESHOLD

BASE_HALF_LIFE_DAYS = 1.0
MAX_HALF_LIFE_DAYS = 64.0
REVIEW_THRESHOLD = 0.8


@dataclass(frozen=True)
class ReviewItem:
    concept_id: str
    score: float
    recall: float
    due_at: datetime
    is_due: bool


def as_utc(value: datetime) -> datetime:
    # sqlite gives back naive datetimes, we always store utc
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def half_life_days(evidence_count: int) -> float:
    if evidence_count < 1:
        raise ValueError("need at least one piece of evidence")
    # cap the exponent first so a long history can't overflow
    return min(MAX_HALF_LIFE_DAYS, BASE_HALF_LIFE_DAYS * 2 ** min(evidence_count - 1, 32))


def recall(elapsed_days: float, half_life: float) -> float:
    return 2 ** (-max(0.0, elapsed_days) / half_life)


def days_until_due(half_life: float, threshold: float = REVIEW_THRESHOLD) -> float:
    # solve 2 ** (-t / h) = threshold for t
    return half_life * math.log2(1 / threshold)


def review_item(concept_id: str, score: float, evidence_count: int,
                last_seen: datetime, now: datetime) -> ReviewItem | None:
    if evidence_count == 0 or score < MASTERED_THRESHOLD:
        return None  # not learned yet, that's the learning path's job
    last_seen, now = as_utc(last_seen), as_utc(now)
    h = half_life_days(evidence_count)
    elapsed = (now - last_seen).total_seconds() / 86400
    due_at = last_seen + timedelta(days=days_until_due(h))
    return ReviewItem(concept_id=concept_id, score=score, recall=round(recall(elapsed, h), 3),
                      due_at=due_at, is_due=now >= due_at)


def review_queue(rows, now: datetime) -> list[ReviewItem]:
    # rows: (concept_id, score, evidence_count, last_seen)
    items = [item for row in rows if (item := review_item(*row, now=now)) is not None]
    # due ones first (most forgotten on top), then the upcoming ones by date
    return sorted(items, key=lambda i: (not i.is_due, i.recall if i.is_due else 0, i.due_at))
