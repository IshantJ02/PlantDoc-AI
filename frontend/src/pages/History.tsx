// PlantDoc AI — Diagnostic Archive & History
// Comprehensive history system with search, multi-axis filtering, sorting, visual card/table views, and report generation.

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search, Download, Trash2, LayoutGrid,
  List, Leaf, AlertTriangle, Eye
} from 'lucide-react';
import { diagnosisApi, reportsApi } from '../lib/api';
import {
  formatDiagnosisId, formatDate, formatConfidence, formatPercentage,
  severityLabel, severityClass
} from '../lib/utils';
import type { DiagnosisSummary, PaginatedResponse } from '../types';

export default function History() {
  const [data, setData] = useState<PaginatedResponse<DiagnosisSummary> | null>(null);
  const [page, setPage] = useState(1);
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState({
    crop: '',
    disease: '',
    severity: '',
  });
  const [sortBy, setSortBy] = useState<'date_desc' | 'date_asc' | 'conf_desc' | 'sev_desc'>('date_desc');
  const [viewMode, setViewMode] = useState<'table' | 'grid'>('table');
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  // Delete modal state
  const [deleteTarget, setDeleteTarget] = useState<DiagnosisSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = () => {
    setLoading(true);
    diagnosisApi.history({
      page,
      per_page: 20,
      crop: filters.crop || undefined,
      disease: filters.disease || undefined,
      severity: filters.severity || undefined,
    })
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [page, filters.crop, filters.disease, filters.severity]);

  const handleDownloadReport = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    setDownloadingId(id);
    try {
      await reportsApi.download(id);
    } catch {
      /* ignore */
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await diagnosisApi.delete(deleteTarget.id);
      setDeleteTarget(null);
      loadData();
    } catch {
      /* ignore */
    } finally {
      setDeleting(false);
    }
  };

  // Client-side search and sorting on returned page items
  const filteredItems = (data?.items || []).filter(item => {
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    const idStr = formatDiagnosisId(item.diagnosis_number).toLowerCase();
    const cropStr = (item.crop_name || '').toLowerCase();
    const diseaseStr = (item.disease_name || '').toLowerCase();
    const sevStr = (item.severity_category || '').toLowerCase();
    return idStr.includes(term) || cropStr.includes(term) || diseaseStr.includes(term) || sevStr.includes(term);
  }).sort((a, b) => {
    if (sortBy === 'date_desc') {
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    } else if (sortBy === 'date_asc') {
      return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
    } else if (sortBy === 'conf_desc') {
      return (b.disease_confidence || 0) - (a.disease_confidence || 0);
    } else if (sortBy === 'sev_desc') {
      return (b.affected_area_percentage || 0) - (a.affected_area_percentage || 0);
    }
    return 0;
  });

  return (
    <div className="p-6 md:p-8 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[var(--color-border)] pb-6">
        <div>
          <p className="label-technical text-[10px] text-[var(--color-botanical)] mb-1">Specimen Repository</p>
          <h1 className="heading-editorial text-3xl md:text-4xl">Diagnostic History</h1>
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            Archival records of validated botanical observations, neural inference telemetry, and generated diagnostic reports.
          </p>
        </div>

        <Link to="/app/diagnose" className="btn btn-botanical btn-sm self-start md:self-auto">
          + New Diagnosis
        </Link>
      </div>

      {/* Filter and Search Bar */}
      <div className="surface p-4 space-y-3">
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
          {/* Search */}
          <div className="relative flex-1">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-tertiary)]" />
            <input
              type="text"
              placeholder="Search by diagnosis ID, crop species, disease name..."
              value={searchTerm}
              onChange={e => setSearchTerm(e.target.value)}
              className="pl-9 text-xs"
            />
          </div>

          {/* Filters & Controls */}
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              placeholder="Filter Crop"
              value={filters.crop}
              onChange={e => {
                setPage(1);
                setFilters(f => ({ ...f, crop: e.target.value }));
              }}
              className="!w-28 text-xs"
            />

            <input
              type="text"
              placeholder="Filter Disease"
              value={filters.disease}
              onChange={e => {
                setPage(1);
                setFilters(f => ({ ...f, disease: e.target.value }));
              }}
              className="!w-28 text-xs"
            />

            <select
              value={filters.severity}
              onChange={e => {
                setPage(1);
                setFilters(f => ({ ...f, severity: e.target.value }));
              }}
              className="!w-32 text-xs"
            >
              <option value="">All Severities</option>
              <option value="healthy_very_mild">Healthy</option>
              <option value="mild">Mild</option>
              <option value="moderate">Moderate</option>
              <option value="severe">Severe</option>
            </select>

            {/* Sort Dropdown */}
            <select
              value={sortBy}
              onChange={e => setSortBy(e.target.value as any)}
              className="!w-36 text-xs font-mono"
            >
              <option value="date_desc">Newest First</option>
              <option value="date_asc">Oldest First</option>
              <option value="conf_desc">Highest Confidence</option>
              <option value="sev_desc">Highest Affected</option>
            </select>

            {/* View Switcher */}
            <div className="flex items-center border border-[var(--color-border)] rounded-md overflow-hidden bg-[var(--color-bg-surface)]">
              <button
                onClick={() => setViewMode('table')}
                className={`p-1.5 ${viewMode === 'table' ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)]' : 'text-[var(--color-text-tertiary)]'}`}
                title="Table View"
              >
                <List size={16} />
              </button>
              <button
                onClick={() => setViewMode('grid')}
                className={`p-1.5 ${viewMode === 'grid' ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)]' : 'text-[var(--color-text-tertiary)]'}`}
                title="Grid Card View"
              >
                <LayoutGrid size={16} />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      {loading ? (
        <div className="py-16 text-center text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">
          Querying diagnostic repository records...
        </div>
      ) : !data || filteredItems.length === 0 ? (
        <div className="surface p-12 text-center max-w-lg mx-auto">
          <Leaf size={36} className="text-[var(--color-text-tertiary)] mx-auto mb-3" />
          <h3 className="font-semibold text-base text-[var(--color-text-primary)]">No Diagnostic Records Found</h3>
          <p className="text-xs text-[var(--color-text-secondary)] mt-1 mb-5">
            {searchTerm || filters.crop || filters.disease || filters.severity
              ? 'No diagnoses match the selected filters. Clear your query to view all records.'
              : 'You have not submitted any plant leaf images for diagnosis yet.'}
          </p>
          {(searchTerm || filters.crop || filters.disease || filters.severity) ? (
            <button
              onClick={() => {
                setSearchTerm('');
                setFilters({ crop: '', disease: '', severity: '' });
              }}
              className="btn btn-secondary btn-sm"
            >
              Reset Filters
            </button>
          ) : (
            <Link to="/app/diagnose" className="btn btn-botanical btn-sm inline-flex">
              Submit Specimen for Analysis
            </Link>
          )}
        </div>
      ) : viewMode === 'table' ? (
        /* TABLE VIEW */
        <div className="surface border border-[var(--color-border)] rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-[var(--color-bg-secondary)] text-left border-b border-[var(--color-border)]">
                  <th className="px-4 py-3 label-technical text-[10px]">Specimen ID</th>
                  <th className="px-4 py-3 label-technical text-[10px]">Crop Taxon</th>
                  <th className="px-4 py-3 label-technical text-[10px]">Disease Finding</th>
                  <th className="px-4 py-3 label-technical text-[10px]">Confidence</th>
                  <th className="px-4 py-3 label-technical text-[10px]">Severity Category</th>
                  <th className="px-4 py-3 label-technical text-[10px]">Affected Region</th>
                  <th className="px-4 py-3 label-technical text-[10px]">Timestamp</th>
                  <th className="px-4 py-3 label-technical text-[10px] text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {filteredItems.map(d => (
                  <tr key={d.id} className="hover:bg-[var(--color-bg-secondary)]/40 transition-colors">
                    {/* ID */}
                    <td className="px-4 py-3">
                      <Link
                        to={`/app/diagnosis/${d.id}`}
                        className="font-mono text-xs font-semibold text-[var(--color-botanical)] hover:underline flex items-center gap-1.5"
                      >
                        <Eye size={13} />
                        <span>{formatDiagnosisId(d.diagnosis_number)}</span>
                      </Link>
                    </td>

                    {/* Crop */}
                    <td className="px-4 py-3 font-medium text-[var(--color-text-primary)]">
                      {d.crop_name || '—'}
                    </td>

                    {/* Disease */}
                    <td className="px-4 py-3 text-[var(--color-text-primary)] font-medium">
                      {d.disease_name || '—'}
                    </td>

                    {/* Confidence */}
                    <td className="px-4 py-3 font-mono text-xs">
                      {formatConfidence(d.disease_confidence)}
                    </td>

                    {/* Severity */}
                    <td className="px-4 py-3">
                      <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${severityClass(d.severity_category)}`}>
                        {severityLabel(d.severity_category)}
                      </span>
                    </td>

                    {/* Affected */}
                    <td className="px-4 py-3 font-mono text-xs">
                      {formatPercentage(d.affected_area_percentage)}
                    </td>

                    {/* Date */}
                    <td className="px-4 py-3 text-xs text-[var(--color-text-secondary)] font-mono">
                      {formatDate(d.created_at)}
                    </td>

                    {/* Actions */}
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={e => handleDownloadReport(e, d.id)}
                          disabled={downloadingId === d.id}
                          className="p-1.5 rounded hover:bg-[var(--color-bg-secondary)] text-[var(--color-botanical)] hover:text-black transition-colors"
                          title="Download PDF Diagnosis Report"
                        >
                          <Download size={15} />
                        </button>
                        <button
                          onClick={() => setDeleteTarget(d)}
                          className="p-1.5 rounded hover:bg-red-50 text-[var(--color-text-tertiary)] hover:text-red-600 transition-colors"
                          title="Delete diagnosis record"
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        /* GRID CARD VIEW */
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredItems.map(d => (
            <div
              key={d.id}
              className="surface overflow-hidden hover:border-[var(--color-botanical)] transition-all flex flex-col justify-between"
            >
              <div className="p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-[var(--color-botanical)]">
                    {formatDiagnosisId(d.diagnosis_number)}
                  </span>
                  <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-medium ${severityClass(d.severity_category)}`}>
                    {severityLabel(d.severity_category)}
                  </span>
                </div>

                <div>
                  <h3 className="font-semibold text-base text-[var(--color-text-primary)] leading-tight">
                    {d.crop_name ? `${d.crop_name} — ` : ''}{d.disease_name || 'Observation'}
                  </h3>
                  <p className="text-xs text-[var(--color-text-secondary)] mt-1 font-mono">
                    {formatDate(d.created_at)}
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs font-mono pt-2 border-t border-[var(--color-border)]">
                  <div>
                    <span className="text-[var(--color-text-tertiary)] block text-[10px]">CONFIDENCE</span>
                    <span className="font-semibold">{formatConfidence(d.disease_confidence)}</span>
                  </div>
                  <div>
                    <span className="text-[var(--color-text-tertiary)] block text-[10px]">AFFECTED</span>
                    <span className="font-semibold">{formatPercentage(d.affected_area_percentage)}</span>
                  </div>
                </div>
              </div>

              {/* Actions Footer */}
              <div className="p-3 bg-[var(--color-bg-secondary)] border-t border-[var(--color-border)] flex items-center justify-between text-xs">
                <Link
                  to={`/app/diagnosis/${d.id}`}
                  className="text-[var(--color-botanical)] font-semibold hover:underline flex items-center gap-1"
                >
                  <Eye size={13} />
                  <span>Inspect Specimen</span>
                </Link>

                <div className="flex items-center gap-1">
                  <button
                    onClick={e => handleDownloadReport(e, d.id)}
                    disabled={downloadingId === d.id}
                    className="p-1 text-[var(--color-text-secondary)] hover:text-black"
                    title="Download Report"
                  >
                    <Download size={14} />
                  </button>
                  <button
                    onClick={() => setDeleteTarget(d)}
                    className="p-1 text-[var(--color-text-tertiary)] hover:text-red-600"
                    title="Delete"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pagination Footer */}
      {data && data.pages > 1 && (
        <div className="flex items-center justify-between pt-4 border-t border-[var(--color-border)] text-sm">
          <span className="text-xs text-[var(--color-text-tertiary)] font-mono">
            Page {data.page} of {data.pages} ({data.total} total diagnoses)
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="btn btn-secondary btn-sm"
            >
              Previous
            </button>
            <button
              onClick={() => setPage(p => p + 1)}
              disabled={page >= data.pages}
              className="btn btn-secondary btn-sm"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="surface p-6 max-w-sm w-full space-y-4 shadow-xl">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-full bg-red-100 text-red-600 shrink-0">
                <AlertTriangle size={20} />
              </div>
              <div>
                <h3 className="font-semibold text-base text-[var(--color-text-primary)]">
                  Delete Diagnosis Record?
                </h3>
                <p className="text-xs text-[var(--color-text-secondary)] mt-1">
                  Are you sure you want to permanently delete specimen <b>{formatDiagnosisId(deleteTarget.diagnosis_number)}</b>? This will remove its associated evidence artifacts.
                </p>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-[var(--color-border)]">
              <button
                onClick={() => setDeleteTarget(null)}
                disabled={deleting}
                className="btn btn-secondary btn-sm"
              >
                Cancel
              </button>
              <button
                onClick={handleDelete}
                disabled={deleting}
                className="btn btn-sm bg-red-600 text-white hover:bg-red-700"
              >
                {deleting ? 'Deleting...' : 'Delete Permanently'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
