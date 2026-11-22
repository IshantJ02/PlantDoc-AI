// PlantDoc AI — Admin Feedback Page

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../../lib/api';
import { formatDate } from '../../lib/utils';

interface FeedbackItem {
  id: string;
  diagnosis_id: string;
  user_id: string;
  rating: string;
  expected_disease: string | null;
  comments: string | null;
  created_at: string;
}

export default function AdminFeedback() {
  const [items, setItems] = useState<FeedbackItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi.feedback()
      .then((data: { items: FeedbackItem[] }) => setItems(data.items))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">Loading...</div>;

  const ratingColor = (r: string) => {
    if (r === 'correct') return 'text-[var(--color-botanical)] bg-[var(--color-botanical-light)]';
    if (r === 'incorrect') return 'text-[var(--color-rust)] bg-[var(--color-rust-light)]';
    return 'text-[var(--color-amber)] bg-[var(--color-amber-light)]';
  };

  return (
    <div className="p-8 max-w-5xl">
      <p className="label-technical mb-2">Admin / Feedback</p>
      <h1 className="heading-editorial text-3xl mb-6">User feedback review</h1>

      {items.length === 0 ? (
        <div className="surface p-8 text-center text-sm text-[var(--color-text-secondary)]">No feedback submitted yet.</div>
      ) : (
        <div className="space-y-3">
          {items.map(f => (
            <div key={f.id} className="surface p-4 flex items-start justify-between">
              <div>
                <div className="flex items-center gap-3 mb-1">
                  <span className={`px-2 py-0.5 rounded text-xs font-medium ${ratingColor(f.rating)}`}>
                    {f.rating}
                  </span>
                  <Link to={`/app/diagnosis/${f.diagnosis_id}`} className="font-mono text-xs text-[var(--color-botanical)] hover:underline">
                    View diagnosis
                  </Link>
                </div>
                {f.expected_disease && (
                  <p className="text-sm text-[var(--color-text-secondary)]">Expected: {f.expected_disease}</p>
                )}
                {f.comments && (
                  <p className="text-sm text-[var(--color-text-secondary)] mt-1">{f.comments}</p>
                )}
              </div>
              <span className="text-xs text-[var(--color-text-tertiary)]">{formatDate(f.created_at)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
