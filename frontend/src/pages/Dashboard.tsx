// PlantDoc AI — Plant Intelligence Command Center (Dashboard)
// Displays authentic database telemetry, neural model state, longitudinal tracking & diagnostic distributions.

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Plus, ArrowRight, ShieldCheck, Activity,
  Leaf, Clock, BookOpen, BarChart3, Sparkles
} from 'lucide-react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer
} from 'recharts';
import { diagnosisApi } from '../lib/api';
import {
  formatDiagnosisId, formatDate, severityLabel, severityClass,
  formatConfidence
} from '../lib/utils';
import { useAuth } from '../features/auth/AuthProvider';
import type { DashboardStats } from '../types';

export default function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [distTab, setDistTab] = useState<'crops' | 'diseases'>('crops');

  useEffect(() => {
    diagnosisApi.dashboardStats()
      .then(setStats)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8 max-w-7xl mx-auto">
        <div className="flex items-center gap-3 text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">
          <Activity size={18} className="animate-spin text-[var(--color-botanical)]" />
          <span>Synchronizing botanical intelligence telemetry...</span>
        </div>
      </div>
    );
  }

  const chartData = stats?.activity_timeline && stats.activity_timeline.length > 0
    ? stats.activity_timeline.map(item => ({
        date: item.date.slice(5),
        total: item.count,
        healthy: item.healthy,
        diseased: item.diseased,
      }))
    : [];

  const plantData = stats?.plant_distribution || [];
  const diseaseData = stats?.disease_distribution || [];

  return (
    <div className="p-6 md:p-8 max-w-7xl mx-auto space-y-8">
      {/* ========================================================
          HEADER & STATUS BANNER
          ======================================================== */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[var(--color-border)] pb-6">
        <div>
          <div className="flex items-center gap-2 mb-1.5">
            <span className="label-technical text-[10px] text-[var(--color-botanical)]">
              Plant Intelligence Command Center
            </span>
            <span className="inline-block w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)] animate-pulse" />
          </div>
          <h1 className="heading-editorial text-3xl md:text-4xl">
            Good {new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}, {user?.full_name || user?.username}
          </h1>
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            Real-time foliar pathology diagnostics, computer vision attention, and specimen health monitoring.
          </p>
        </div>

        {/* Model State Pill */}
        <div className="flex items-center gap-3 self-start md:self-auto">
          <div className="surface px-3 py-2 flex items-center gap-2.5 text-xs">
            <ShieldCheck size={16} className="text-[var(--color-botanical)]" />
            <div>
              <p className="font-mono text-[11px] font-semibold leading-tight text-[var(--color-text-primary)]">
                {stats?.model_provider || 'MobileNetV2 Vision Engine'}
              </p>
              <p className="label-technical text-[9px] text-[var(--color-text-tertiary)]">
                {stats?.is_production_model ? 'Resident PyTorch 2.5.1' : 'Development Fallback'}
              </p>
            </div>
          </div>
          <Link to="/app/diagnose" className="btn btn-botanical btn-sm">
            <Plus size={15} />
            <span>New Analysis</span>
          </Link>
        </div>
      </div>

      {/* ========================================================
          A. OVERVIEW METRICS (AUTHENTIC DATABASE VALUES)
          ======================================================== */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="surface p-4">
          <p className="label-technical text-[10px] mb-1">Total Diagnoses</p>
          <p className="font-mono text-2xl font-semibold text-[var(--color-text-primary)]">
            {stats?.total_diagnoses ?? 0}
          </p>
          <span className="text-[11px] text-[var(--color-text-tertiary)]">Inference runs</span>
        </div>

        <div className="surface p-4">
          <p className="label-technical text-[10px] mb-1">Confirmed Predictions</p>
          <p className="font-mono text-2xl font-semibold text-[var(--color-botanical)]">
            {stats?.confirmed_predictions ?? stats?.healthy_count ?? 0}
          </p>
          <span className="text-[11px] text-[var(--color-text-tertiary)]">&ge; 70% threshold</span>
        </div>

        <div className="surface p-4">
          <p className="label-technical text-[10px] mb-1">Unconfirmed / Review</p>
          <p className="font-mono text-2xl font-semibold text-[var(--color-amber)]">
            {stats?.unconfirmed_predictions ?? 0}
          </p>
          <span className="text-[11px] text-[var(--color-text-tertiary)]">Low confidence / OOD</span>
        </div>

        <div className="surface p-4">
          <p className="label-technical text-[10px] mb-1">Healthy Foliage</p>
          <p className="font-mono text-2xl font-semibold text-[var(--color-text-primary)]">
            {stats?.healthy_count ?? 0}
          </p>
          <span className="text-[11px] text-[var(--color-text-tertiary)]">Negative pathology</span>
        </div>

        <div className="surface p-4">
          <p className="label-technical text-[10px] mb-1">Tracked Observations</p>
          <p className="font-mono text-2xl font-semibold text-[var(--color-text-primary)]">
            {stats?.total_observations ?? 0}
          </p>
          <span className="text-[11px] text-[var(--color-text-tertiary)]">Timeline checkpoints</span>
        </div>

        <div className="surface p-4">
          <p className="label-technical text-[10px] mb-1">Supported Crops</p>
          <p className="font-mono text-2xl font-semibold text-[var(--color-text-primary)]">
            {stats?.supported_crops ?? 7}
          </p>
          <span className="text-[11px] text-[var(--color-text-tertiary)]">38 classes trained</span>
        </div>
      </div>

      {/* ========================================================
          B & C. DIAGNOSTIC ACTIVITY & DISTRIBUTIONS
          ======================================================== */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Activity Chart */}
        <div className="lg:col-span-2 surface p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <div>
              <p className="label-technical text-[10px] text-[var(--color-botanical)]">Temporal Telemetry</p>
              <h2 className="font-semibold text-base text-[var(--color-text-primary)]">Diagnostic Activity Over Time</h2>
            </div>
            <span className="label-technical text-[10px] bg-[var(--color-bg-secondary)] px-2.5 py-1 rounded">
              Real DB Timeline
            </span>
          </div>

          {chartData.length > 0 ? (
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorTotal" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#4A6741" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#4A6741" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E2DC" vertical={false} />
                  <XAxis dataKey="date" stroke="#9A9A9A" fontSize={11} tickLine={false} />
                  <YAxis stroke="#9A9A9A" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#FFFFFF',
                      borderColor: '#E5E2DC',
                      borderRadius: 6,
                      fontSize: 12,
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="total"
                    stroke="#4A6741"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#colorTotal)"
                    name="Diagnoses"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-56 flex flex-col items-center justify-center text-center p-6 bg-[var(--color-bg-secondary)]/50 rounded-lg">
              <BarChart3 size={28} className="text-[var(--color-text-tertiary)] mb-2" />
              <p className="text-sm text-[var(--color-text-secondary)]">No diagnostic activity recorded yet</p>
              <p className="text-xs text-[var(--color-text-tertiary)] mt-1">Run an analysis to populate real-time activity trends.</p>
            </div>
          )}
        </div>

        {/* Plant & Disease Distribution */}
        <div className="surface p-5 flex flex-col justify-between">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <p className="label-technical text-[10px] text-[var(--color-botanical)]">Distribution Telemetry</p>
              <h2 className="font-semibold text-base text-[var(--color-text-primary)]">
                {distTab === 'crops' ? 'Crop Species Breakdown' : 'Disease Breakdown'}
              </h2>
            </div>
            <div className="flex bg-[var(--color-bg-secondary)] p-0.5 rounded text-[11px] font-medium">
              <button
                type="button"
                onClick={() => setDistTab('crops')}
                className={`px-2 py-0.5 rounded transition-all ${distTab === 'crops' ? 'bg-[var(--color-bg-surface)] text-[var(--color-botanical)] shadow-xs' : 'text-[var(--color-text-tertiary)]'}`}
              >
                Crops
              </button>
              <button
                type="button"
                onClick={() => setDistTab('diseases')}
                className={`px-2 py-0.5 rounded transition-all ${distTab === 'diseases' ? 'bg-[var(--color-bg-surface)] text-[var(--color-botanical)] shadow-xs' : 'text-[var(--color-text-tertiary)]'}`}
              >
                Diseases
              </button>
            </div>
          </div>

          {distTab === 'crops' ? (
            plantData.length > 0 ? (
              <div className="space-y-3 my-auto">
                {plantData.slice(0, 5).map(item => {
                  const max = Math.max(...plantData.map(p => p.count), 1);
                  const pct = Math.round((item.count / max) * 100);
                  return (
                    <div key={item.crop} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="font-medium text-[var(--color-text-primary)]">{item.crop}</span>
                        <span className="font-mono text-[var(--color-text-secondary)]">{item.count}</span>
                      </div>
                      <div className="w-full h-2 bg-[var(--color-bg-secondary)] rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[var(--color-botanical)] rounded-full transition-all duration-500"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="h-44 flex flex-col items-center justify-center text-center p-4 bg-[var(--color-bg-secondary)]/50 rounded-lg">
                <Leaf size={24} className="text-[var(--color-text-tertiary)] mb-2" />
                <p className="text-xs text-[var(--color-text-secondary)]">No crop species diagnosed yet</p>
              </div>
            )
          ) : (
            diseaseData.length > 0 ? (
              <div className="space-y-3 my-auto">
                {diseaseData.slice(0, 5).map(item => {
                  const max = Math.max(...diseaseData.map(d => d.count), 1);
                  const pct = Math.round((item.count / max) * 100);
                  return (
                    <div key={item.disease} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="font-medium text-[var(--color-text-primary)] truncate max-w-[180px]">{item.disease}</span>
                        <span className="font-mono text-[var(--color-text-secondary)]">{item.count}</span>
                      </div>
                      <div className="w-full h-2 bg-[var(--color-bg-secondary)] rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[var(--color-olive)] rounded-full transition-all duration-500"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="h-44 flex flex-col items-center justify-center text-center p-4 bg-[var(--color-bg-secondary)]/50 rounded-lg">
                <Activity size={24} className="text-[var(--color-text-tertiary)] mb-2" />
                <p className="text-xs text-[var(--color-text-secondary)]">No disease records logged yet</p>
              </div>
            )
          )}

          <div className="pt-3 border-t border-[var(--color-border)] mt-4 flex items-center justify-between text-[11px] text-[var(--color-text-tertiary)]">
            <span>Primary Focus: Solanaceae / Rosaceae</span>
            <Link to="/app/capabilities" className="hover:text-[var(--color-botanical)] underline">
              View scope
            </Link>
          </div>
        </div>
      </div>

      {/* ========================================================
          D. RECENT OBSERVATIONS GALLERY (WITH ACTUAL IMAGES)
          ======================================================== */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <div>
            <p className="label-technical text-[10px] text-[var(--color-botanical)]">Specimen Archive</p>
            <h2 className="font-semibold text-lg text-[var(--color-text-primary)]">Recent Specimen Observations</h2>
          </div>
          <Link to="/app/history" className="text-xs text-[var(--color-botanical)] hover:underline flex items-center gap-1 font-medium">
            <span>View Full Archive</span>
            <ArrowRight size={14} />
          </Link>
        </div>

        {stats?.recent_diagnoses && stats.recent_diagnoses.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {stats.recent_diagnoses.map((d: any) => (
              <Link
                key={d.id}
                to={`/app/diagnosis/${d.id}`}
                className="surface group overflow-hidden hover:border-[var(--color-botanical)] transition-all flex flex-col"
              >
                {/* Thumbnail Header */}
                <div className="h-40 bg-[var(--color-bg-secondary)] relative overflow-hidden flex items-center justify-center">
                  {d.thumbnail_url ? (
                    <img
                      src={d.thumbnail_url}
                      alt={d.crop_name || 'Specimen'}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                  ) : (
                    <Leaf size={32} className="text-[var(--color-text-tertiary)]" />
                  )}
                  <div className="absolute top-2.5 left-2.5">
                    <span className="font-mono text-[10px] bg-black/70 backdrop-blur-sm text-white px-2 py-0.5 rounded">
                      {formatDiagnosisId(d.diagnosis_number)}
                    </span>
                  </div>
                  <div className="absolute top-2.5 right-2.5">
                    <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-medium ${severityClass(d.severity_category)}`}>
                      {severityLabel(d.severity_category)}
                    </span>
                  </div>
                </div>

                {/* Details */}
                <div className="p-4 flex-1 flex flex-col justify-between">
                  <div>
                    <h3 className="font-semibold text-sm text-[var(--color-text-primary)] group-hover:text-[var(--color-botanical)] transition-colors">
                      {d.crop_name ? `${d.crop_name} — ` : ''}{d.disease_name || 'Unclassified Condition'}
                    </h3>
                    <p className="text-xs text-[var(--color-text-secondary)] mt-0.5">
                      {formatDate(d.created_at)}
                    </p>
                  </div>

                  <div className="pt-3 border-t border-[var(--color-border)] mt-3 flex items-center justify-between text-xs font-mono">
                    <span className="text-[var(--color-text-tertiary)]">
                      {d.confidence ? `Conf: ${formatConfidence(d.confidence)}` : 'Assistive AI'}
                    </span>
                    <span className="text-[var(--color-botanical)] flex items-center gap-1 font-sans text-[11px] group-hover:translate-x-0.5 transition-transform">
                      Inspect &rarr;
                    </span>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="surface p-10 text-center">
            <Leaf size={36} className="text-[var(--color-text-tertiary)] mx-auto mb-3" />
            <h3 className="font-semibold text-base text-[var(--color-text-primary)]">No Specimens Analyzed Yet</h3>
            <p className="text-sm text-[var(--color-text-secondary)] max-w-md mx-auto mt-1 mb-5">
              Upload high-resolution foliar photography to generate neural disease diagnosis, Grad-CAM attention heatmaps, and segmentation metrics.
            </p>
            <Link to="/app/diagnose" className="btn btn-botanical btn-sm inline-flex">
              <Plus size={15} />
              <span>Begin First Diagnostic Run</span>
            </Link>
          </div>
        )}
      </div>

      {/* ========================================================
          E & F. HEALTH MONITORING & QUICK ACTIONS
          ======================================================== */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Tracked Plant Profiles */}
        <div className="lg:col-span-2 surface p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <p className="label-technical text-[10px] text-[var(--color-botanical)]">Digital Specimen Tracking</p>
              <h2 className="font-semibold text-base text-[var(--color-text-primary)]">Tracked Plant Timelines</h2>
            </div>
            <Link to="/app/timeline" className="text-xs text-[var(--color-botanical)] hover:underline flex items-center gap-1">
              <span>Timeline View</span>
              <ArrowRight size={13} />
            </Link>
          </div>

          {stats?.recent_plants && stats.recent_plants.length > 0 ? (
            <div className="space-y-2.5">
              {stats.recent_plants.map(p => (
                <Link
                  key={p.id}
                  to={`/app/timeline`}
                  className="p-3.5 rounded-lg border border-[var(--color-border)] hover:border-[var(--color-botanical)] bg-[var(--color-bg-surface)] hover:bg-[var(--color-bg-secondary)]/30 transition-all flex items-center justify-between"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-md bg-[var(--color-botanical-light)] flex items-center justify-center text-[var(--color-botanical)]">
                      <Leaf size={18} />
                    </div>
                    <div>
                      <h4 className="font-semibold text-sm text-[var(--color-text-primary)]">{p.name}</h4>
                      <p className="text-xs text-[var(--color-text-secondary)]">
                        {p.crop_name || 'General Botanical'} &bull; {p.observation_count} observation{p.observation_count !== 1 ? 's' : ''}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    {p.latest_severity && (
                      <span className={`inline-block px-2 py-0.5 rounded text-[11px] font-medium ${severityClass(p.latest_severity)}`}>
                        {severityLabel(p.latest_severity)}
                      </span>
                    )}
                    <span className="font-mono text-xs text-[var(--color-text-tertiary)]">&rarr;</span>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <div className="p-8 text-center bg-[var(--color-bg-secondary)]/40 rounded-lg">
              <p className="text-sm text-[var(--color-text-secondary)]">No plants tracked longitudinally yet</p>
              <p className="text-xs text-[var(--color-text-tertiary)] mt-1">Create a plant profile to monitor disease progression across time.</p>
              <Link to="/app/timeline" className="btn btn-secondary btn-sm mt-3 inline-flex">
                <Plus size={14} /> Add Tracked Specimen
              </Link>
            </div>
          )}
        </div>

        {/* Quick Actions Panel */}
        <div className="surface p-5 flex flex-col justify-between">
          <div>
            <p className="label-technical text-[10px] text-[var(--color-botanical)] mb-1">Navigation Shortlinks</p>
            <h2 className="font-semibold text-base text-[var(--color-text-primary)] mb-4">Quick Command Suite</h2>

            <div className="space-y-2">
              <Link
                to="/app/diagnose"
                className="p-3 rounded-md bg-[var(--color-bg-secondary)] hover:bg-[var(--color-botanical-light)] hover:text-[var(--color-botanical)] transition-colors flex items-center gap-3 text-sm font-medium"
              >
                <Plus size={16} className="text-[var(--color-botanical)]" />
                <span>Upload Specimen for Diagnosis</span>
              </Link>

              <Link
                to="/app/timeline"
                className="p-3 rounded-md bg-[var(--color-bg-secondary)] hover:bg-[var(--color-botanical-light)] hover:text-[var(--color-botanical)] transition-colors flex items-center gap-3 text-sm font-medium"
              >
                <Activity size={16} className="text-[var(--color-olive)]" />
                <span>Compare Observations ("What Changed?")</span>
              </Link>

              <Link
                to="/app/history"
                className="p-3 rounded-md bg-[var(--color-bg-secondary)] hover:bg-[var(--color-botanical-light)] hover:text-[var(--color-botanical)] transition-colors flex items-center gap-3 text-sm font-medium"
              >
                <Clock size={16} className="text-[var(--color-clay)]" />
                <span>Explore Diagnosis Archive</span>
              </Link>

              <Link
                to="/app/knowledge"
                className="p-3 rounded-md bg-[var(--color-bg-secondary)] hover:bg-[var(--color-botanical-light)] hover:text-[var(--color-botanical)] transition-colors flex items-center gap-3 text-sm font-medium"
              >
                <BookOpen size={16} className="text-[var(--color-botanical)]" />
                <span>Pathology Knowledge Base</span>
              </Link>

              <Link
                to="/app/solutions"
                className="p-3 rounded-md bg-[var(--color-bg-secondary)] hover:bg-[var(--color-botanical-light)] hover:text-[var(--color-botanical)] transition-colors flex items-center gap-3 text-sm font-medium"
              >
                <Sparkles size={16} className="text-[var(--color-amber)]" />
                <span>Agricultural Solutions & Video Discovery</span>
              </Link>
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-[var(--color-border)] text-xs text-[var(--color-text-tertiary)] flex items-center justify-between">
            <span>PlantDoc Engine v2.1.0</span>
            <span className="font-mono">Ready</span>
          </div>
        </div>
      </div>
    </div>
  );
}
