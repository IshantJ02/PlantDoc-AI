// PlantDoc AI — History Page

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { diagnosisApi } from '../lib/api';
import { formatDiagnosisId, formatDate, formatConfidence, formatPercentage, severityLabel, severityClass } from '../lib/utils';
import type { DiagnosisSummary, PaginatedResponse } from '../types';

export default function History() {
  const [data, setData] = useState<PaginatedResponse<DiagnosisSummary> | null>(null);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ crop: '', disease: '', severity: '' });
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    diagnosisApi.history({ page, per_page: 20, ...filters })
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [page]);

  const applyFilters = () => { setPage(1); load(); };

  return (
    <div className="p-8 max-w-5xl">
      <p className="label-technical mb-2">History</p>
      <h1 className="heading-editorial text-3xl mb-6">Diagnostic history</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-6">
        <input
          type="text" placeholder="Filter by crop" value={filters.crop}
          onChange={(e) => setFilters(f => ({ ...f, crop: e.target.value }))}
          className="!w-40 text-sm"
        />
        <input
          type="text" placeholder="Filter by disease" value={filters.disease}
          onChange={(e) => setFilters(f => ({ ...f, disease: e.target.value }))}
          className="!w-40 text-sm"
        />
        <select
          value={filters.severity}
          onChange={(e) => setFilters(f => ({ ...f, severity: e.target.value }))}
          className="!w-36 text-sm"
        >
          <option value="">All severities</option>
          <option value="healthy_very_mild">Healthy</option>
          <option value="mild">Mild</option>
          <option value="moderate">Moderate</option>
          <option value="severe">Severe</option>
        </select>
        <button onClick={applyFilters} className="btn btn-secondary btn-sm">Apply</button>
      </div>

      {loading ? (
        <div className="text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">Loading...</div>
      ) : !data || data.items.length === 0 ? (
        <div className="surface p-12 text-center">
          <p className="text-sm text-[var(--color-text-secondary)] mb-1">No diagnoses found</p>
          <p className="text-xs text-[var(--color-text-tertiary)]">Your diagnostic history will appear here.</p>
          <Link to="/app/diagnose" className="btn btn-botanical btn-sm mt-4">New Diagnosis</Link>
        </div>
      ) : (
        <>
          <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-[var(--color-bg-secondary)] text-left">
                  <th className="px-4 py-2.5 label-technical text-[10px]">ID</th>
                  <th className="px-4 py-2.5 label-technical text-[10px]">Crop</th>
                  <th className="px-4 py-2.5 label-technical text-[10px]">Disease</th>
                  <th className="px-4 py-2.5 label-technical text-[10px]">Confidence</th>
                  <th className="px-4 py-2.5 label-technical text-[10px]">Severity</th>
                  <th className="px-4 py-2.5 label-technical text-[10px]">Affected</th>
                  <th className="px-4 py-2.5 label-technical text-[10px]">Date</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((d) => (
                  <tr key={d.id} className="border-t border-[var(--color-border)] hover:bg-[var(--color-bg-secondary)]/50">
                    <td className="px-4 py-3">
                      <Link to={`/app/diagnosis/${d.id}`} className="font-mono text-xs text-[var(--color-botanical)] hover:underline">
                        {formatDiagnosisId(d.diagnosis_number)}
                      </Link>
                    </td>
                    <td className="px-4 py-3">{d.crop_name || '—'}</td>
                    <td className="px-4 py-3">{d.disease_name || '—'}</td>
                    <td className="px-4 py-3 font-mono text-xs">{formatConfidence(d.disease_confidence)}</td>
                    <td className="px-4 py-3">
                      <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${severityClass(d.severity_category)}`}>
                        {severityLabel(d.severity_category)}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">{formatPercentage(d.affected_area_percentage)}</td>
                    <td className="px-4 py-3 text-xs text-[var(--color-text-secondary)]">{formatDate(d.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {data.pages > 1 && (
            <div className="flex items-center justify-between mt-4 text-sm">
              <span className="text-xs text-[var(--color-text-tertiary)]">
                Page {data.page} of {data.pages} ({data.total} total)
              </span>
              <div className="flex gap-2">
                <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn btn-secondary btn-sm">Previous</button>
                <button onClick={() => setPage(p => p + 1)} disabled={page >= data.pages} className="btn btn-secondary btn-sm">Next</button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
