import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import type { ReviewItem, ReviewQueue } from "../types";

interface Props {
  studentId: number;
}

const HOUR = 60 * 60 * 1000;

function whenDue(item: ReviewItem, now: number) {
  if (item.is_due) return "Due now";
  const hours = Math.max(1, Math.round((new Date(item.due_at).getTime() - now) / HOUR));
  return hours < 24 ? `In ${hours} h` : `In ${Math.round(hours / 24)} d`;
}

export function ReviewCard({ studentId }: Props) {
  const [queue, setQueue] = useState<ReviewQueue | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api.reviews(studentId)
      .then((q) => { if (!cancelled) setQueue(q); })
      .catch((e: Error) => { if (!cancelled) setError(e.message); });
    return () => { cancelled = true; };
  }, [studentId]);

  if (error) return <section className="card"><p className="error">{error}</p></section>;
  if (!queue) return null;

  const now = Date.now();

  return (
    <section className="card">
      <div className="card-header">
        <h2>Review</h2>
        <span className={`badge ${queue.due_count > 0 ? "badge--medium" : "badge--low"}`}>
          {queue.due_count > 0 ? `${queue.due_count} due` : "Nothing due"}
        </span>
      </div>
      <p className="muted">
        Concepts you already know fade over time. Each one comes back when your estimated recall drops
        below 80%, and the gap gets longer every time you practise it.
      </p>

      {queue.items.length === 0 ? (
        <p className="muted">Master a concept first, it will show up here for review.</p>
      ) : (
        <ul className="review-list">
          {queue.items.map((item) => (
            <li key={item.concept_id} className={`review-item${item.is_due ? " review-item--due" : ""}`}>
              <div className="path-info">
                <span className="path-title">{item.name}</span>
                <span className="path-meta">
                  Recall ≈ {Math.round(item.recall * 100)}% · {whenDue(item, now)}
                </span>
                <span className="review-meter" aria-hidden="true">
                  <span style={{ width: `${Math.round(item.recall * 100)}%` }} />
                </span>
              </div>
              {item.is_due && (
                <Link className="button" to={`/practice/${item.concept_id}`}>Review</Link>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
