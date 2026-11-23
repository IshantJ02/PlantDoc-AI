// PlantDoc AI — Digital Specimen & Plant Health Timeline
// Features longitudinal observation tracking, severity curves, and the "What Changed?" visual delta comparison engine.

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Plus, Activity, ArrowLeftRight, Leaf,
  Trash2, AlertTriangle, Sparkles, X, Image as ImageIcon
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from 'recharts';
import { timelineApi, cropsApi } from '../lib/api';
import {
  formatDate, severityLabel, severityClass, formatPercentage
} from '../lib/utils';
import type {
  PlantProfile, TimelineData, Crop,
  ObservationComparisonResponse
} from '../types';

export default function Timeline() {
  const [profiles, setProfiles] = useState<PlantProfile[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<TimelineData | null>(null);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [loading, setLoading] = useState(true);

  // Profile creation
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState('');
  const [newCropId, setNewCropId] = useState('');
  const [newLocation, setNewLocation] = useState('');
  const [newNotes, setNewNotes] = useState('');

  // Observation creation
  const [showAddObs, setShowAddObs] = useState(false);
  const [obsDate, setObsDate] = useState(new Date().toISOString().slice(0, 10));
  const [obsDisease, setObsDisease] = useState('');
  const [obsSeverity, setObsSeverity] = useState('mild');
  const [obsAffected, setObsAffected] = useState('10.0');
  const [obsNotes, setObsNotes] = useState('');

  // "What Changed?" comparison
  const [compareModalOpen, setCompareModalOpen] = useState(false);
  const [compareObs1Id, setCompareObs1Id] = useState<string>('');
  const [compareObs2Id, setCompareObs2Id] = useState<string>('');
  const [compareResult, setCompareResult] = useState<ObservationComparisonResponse | null>(null);
  const [compareLoading, setCompareLoading] = useState(false);
  const [compareError, setCompareError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([timelineApi.listProfiles(), cropsApi.list()])
      .then(([p, c]) => {
        setProfiles(p);
        setCrops(c);
        if (p.length > 0) {
          setSelectedId(p[0].id);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedId) {
      timelineApi.getTimeline(selectedId)
        .then(data => {
          setTimeline(data);
          // Set default pair for comparison if at least 2 observations exist
          if (data.observations.length >= 2) {
            setCompareObs1Id(data.observations[0].id);
            setCompareObs2Id(data.observations[data.observations.length - 1].id);
          }
        })
        .catch(() => {});
    }
  }, [selectedId]);

  const handleCreateProfile = async () => {
    if (!newName.trim()) return;
    try {
      const profile = await timelineApi.createProfile({
        name: newName.trim(),
        crop_id: newCropId || undefined,
        location: newLocation.trim() || undefined,
        notes: newNotes.trim() || undefined,
      });
      setProfiles(prev => [profile, ...prev]);
      setSelectedId(profile.id);
      setShowCreate(false);
      setNewName('');
      setNewCropId('');
      setNewLocation('');
      setNewNotes('');
    } catch {
      /* ignore */
    }
  };

  const handleDeleteProfile = async (profileId: string) => {
    if (!confirm('Are you sure you want to delete this plant profile and its observation history?')) return;
    try {
      await timelineApi.deleteProfile(profileId);
      const remaining = profiles.filter(p => p.id !== profileId);
      setProfiles(remaining);
      setSelectedId(remaining.length > 0 ? remaining[0].id : null);
      if (remaining.length === 0) setTimeline(null);
    } catch {
      /* ignore */
    }
  };

  const handleAddObservation = async () => {
    if (!selectedId) return;
    try {
      const affectedNum = parseFloat(obsAffected) || 5.0;
      let score = 0.25;
      if (obsSeverity === 'healthy_very_mild') score = 0.05;
      else if (obsSeverity === 'mild') score = 0.25;
      else if (obsSeverity === 'moderate') score = 0.55;
      else if (obsSeverity === 'severe') score = 0.85;

      const newObs = await timelineApi.addObservation(selectedId, {
        observed_at: new Date(obsDate).toISOString(),
        disease_name: obsDisease.trim() || 'Visual Inspection',
        severity_category: obsSeverity,
        severity_score: score,
        affected_area_percentage: affectedNum,
        notes: obsNotes.trim() || undefined,
      });

      if (timeline) {
        setTimeline({
          ...timeline,
          observations: [...timeline.observations, newObs].sort(
            (a, b) => new Date(a.observed_at).getTime() - new Date(b.observed_at).getTime()
          ),
        });
      }
      setShowAddObs(false);
      setObsDisease('');
      setObsNotes('');
    } catch {
      /* ignore */
    }
  };

  const handleDeleteObservation = async (obsId: string) => {
    if (!confirm('Delete this observation record?')) return;
    try {
      await timelineApi.deleteObservation(obsId);
      if (timeline) {
        setTimeline({
          ...timeline,
          observations: timeline.observations.filter(o => o.id !== obsId),
        });
      }
    } catch {
      /* ignore */
    }
  };

  const handleRunComparison = async (o1Id?: string, o2Id?: string) => {
    const id1 = o1Id || compareObs1Id;
    const id2 = o2Id || compareObs2Id;
    if (!id1 || !id2 || id1 === id2) {
      setCompareError('Please select two distinct observations to evaluate delta.');
      return;
    }
    setCompareLoading(true);
    setCompareError(null);
    try {
      const res = await timelineApi.compare(id1, id2);
      setCompareResult(res);
      setCompareModalOpen(true);
    } catch (err: any) {
      setCompareError(err.response?.data?.error?.message || 'Failed to compare observations.');
    } finally {
      setCompareLoading(false);
    }
  };

  const chartData = timeline?.observations.map(obs => ({
    date: formatDate(obs.observed_at),
    affected: obs.affected_area_percentage ?? 0,
    severity: (obs.severity_score ?? 0) * 100,
  })) ?? [];

  if (loading) {
    return (
      <div className="p-8 max-w-7xl mx-auto">
        <div className="flex items-center gap-3 text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">
          <Activity size={18} className="animate-spin text-[var(--color-botanical)]" />
          <span>Loading plant health records...</span>
        </div>
      </div>
    );
  }

  const selectedProfile = profiles.find(p => p.id === selectedId);

  return (
    <div className="p-6 md:p-8 max-w-7xl mx-auto space-y-8">
      {/* ========================================================
          HEADER
          ======================================================== */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[var(--color-border)] pb-6">
        <div>
          <div className="flex items-center gap-2 mb-1.5">
            <span className="label-technical text-[10px] text-[var(--color-botanical)]">
              Digital Specimen Tracking
            </span>
            <span className="inline-block w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)]" />
          </div>
          <h1 className="heading-editorial text-3xl md:text-4xl">Plant Health Timeline</h1>
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            Longitudinal foliar pathology observation management and "What Changed?" visual progression analysis.
          </p>
        </div>

        <button
          onClick={() => setShowCreate(!showCreate)}
          className="btn btn-botanical btn-sm self-start md:self-auto"
        >
          <Plus size={16} />
          <span>New Tracked Specimen</span>
        </button>
      </div>

      {/* ========================================================
          CREATE PLANT PROFILE FORM
          ======================================================== */}
      {showCreate && (
        <div className="surface p-6 space-y-4 border-[var(--color-botanical)] bg-[var(--color-botanical-light)]/20">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-base text-[var(--color-text-primary)]">
              Register New Botanical Specimen
            </h3>
            <button onClick={() => setShowCreate(false)} className="text-[var(--color-text-tertiary)] hover:text-black">
              <X size={18} />
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="label-technical text-[10px] block mb-1">Specimen Identifier / Name *</label>
              <input
                type="text"
                value={newName}
                onChange={e => setNewName(e.target.value)}
                placeholder="e.g. Solanum lycopersicum — Greenhouse Row 3"
                className="text-sm"
              />
            </div>

            <div>
              <label className="label-technical text-[10px] block mb-1">Crop Classification</label>
              <select
                value={newCropId}
                onChange={e => setNewCropId(e.target.value)}
                className="text-sm"
              >
                <option value="">Select Crop (Optional)</option>
                {crops.map(c => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="label-technical text-[10px] block mb-1">Location / Field Coordinates</label>
              <input
                type="text"
                value={newLocation}
                onChange={e => setNewLocation(e.target.value)}
                placeholder="e.g. Sector 4, Bench 12 or High Tunnel Alpha"
                className="text-sm"
              />
            </div>

            <div>
              <label className="label-technical text-[10px] block mb-1">Agronomic / Botanical Notes</label>
              <input
                type="text"
                value={newNotes}
                onChange={e => setNewNotes(e.target.value)}
                placeholder="e.g. Heirloom seed strain, indeterminate growth, monitored for foliar blights"
                className="text-sm"
              />
            </div>
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button onClick={handleCreateProfile} className="btn btn-botanical btn-sm">
              Save Specimen Record
            </button>
            <button onClick={() => setShowCreate(false)} className="btn btn-secondary btn-sm">
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* ========================================================
          SPECIMEN SELECTOR & MAIN TIMELINE
          ======================================================== */}
      {profiles.length === 0 ? (
        <div className="surface p-12 text-center max-w-xl mx-auto">
          <Leaf size={40} className="text-[var(--color-text-tertiary)] mx-auto mb-3" />
          <h2 className="heading-editorial text-2xl text-[var(--color-text-primary)]">No Botanical Specimens Tracked</h2>
          <p className="text-sm text-[var(--color-text-secondary)] mt-2 mb-6">
            Plant health monitoring tracks persistent botanical specimens across multiple observation dates.
            Add a specimen to monitor foliar severity curves and compute photographic visual differences.
          </p>
          <button onClick={() => setShowCreate(true)} className="btn btn-botanical btn-sm inline-flex">
            <Plus size={16} /> Register First Specimen
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* LEFT: Specimen List */}
          <div className="space-y-3">
            <p className="label-technical text-[10px] text-[var(--color-botanical)]">Tracked Specimens ({profiles.length})</p>
            <div className="space-y-2">
              {profiles.map(p => {
                const isSelected = p.id === selectedId;
                return (
                  <button
                    key={p.id}
                    onClick={() => setSelectedId(p.id)}
                    className={`w-full text-left p-3.5 rounded-lg border transition-all flex flex-col justify-between ${
                      isSelected
                        ? 'border-[var(--color-botanical)] bg-[var(--color-botanical-light)]/40 shadow-sm'
                        : 'border-[var(--color-border)] hover:border-[var(--color-border-strong)] bg-[var(--color-bg-surface)]'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-semibold text-sm text-[var(--color-text-primary)] leading-tight">
                        {p.name}
                      </span>
                      {p.latest_severity && (
                        <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-medium ${severityClass(p.latest_severity)}`}>
                          {severityLabel(p.latest_severity)}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-between text-xs text-[var(--color-text-secondary)] mt-1">
                      <span>{p.crop_name || 'Specimen'}</span>
                      <span className="font-mono text-[11px]">{p.observation_count} obs</span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* RIGHT: Detailed Specimen Timeline */}
          <div className="lg:col-span-3 space-y-6">
            {selectedProfile && (
              <div className="surface p-6 space-y-6">
                {/* Specimen Header & Toolbar */}
                <div className="flex flex-col md:flex-row md:items-start justify-between gap-4 border-b border-[var(--color-border)] pb-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="label-technical text-[10px]">{selectedProfile.crop_name || 'Botanical Entity'}</span>
                      <span className="text-[var(--color-text-tertiary)]">&bull;</span>
                      <span className="text-xs text-[var(--color-text-tertiary)] font-mono">
                        ID: {selectedProfile.id.slice(0, 8)}
                      </span>
                    </div>
                    <h2 className="heading-editorial text-2xl text-[var(--color-text-primary)] mt-0.5">
                      {selectedProfile.name}
                    </h2>
                    {selectedProfile.location && (
                      <p className="text-xs text-[var(--color-text-secondary)] mt-1">
                        <b>Location:</b> {selectedProfile.location}
                      </p>
                    )}
                    {selectedProfile.notes && (
                      <p className="text-xs text-[var(--color-text-secondary)] mt-0.5">
                        <b>Notes:</b> {selectedProfile.notes}
                      </p>
                    )}
                  </div>

                  <div className="flex items-center gap-2 self-start md:self-auto">
                    {/* "What Changed?" Trigger */}
                    {timeline && timeline.observations.length >= 2 && (
                      <button
                        onClick={() => handleRunComparison()}
                        className="btn btn-secondary btn-sm flex items-center gap-1.5"
                        title="Compare visual differences between two observations"
                      >
                        <ArrowLeftRight size={14} className="text-[var(--color-botanical)]" />
                        <span>What Changed?</span>
                      </button>
                    )}

                    <button
                      onClick={() => setShowAddObs(true)}
                      className="btn btn-botanical btn-sm flex items-center gap-1.5"
                    >
                      <Plus size={14} />
                      <span>Add Observation</span>
                    </button>

                    <button
                      onClick={() => handleDeleteProfile(selectedProfile.id)}
                      className="p-2 text-[var(--color-text-tertiary)] hover:text-red-600 rounded"
                      title="Delete specimen profile"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>

                {/* Severity Progression Chart */}
                {chartData.length > 0 && (
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <p className="label-technical text-[10px]">Severity & Affected Area Trajectory</p>
                      <span className="text-[11px] text-[var(--color-text-tertiary)] font-mono">
                        {chartData.length} Data Points
                      </span>
                    </div>

                    <div className="h-48 w-full bg-[var(--color-bg-secondary)]/30 p-2 rounded-lg border border-[var(--color-border)]">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E5E2DC" />
                          <XAxis dataKey="date" stroke="#9A9A9A" fontSize={11} tickLine={false} />
                          <YAxis stroke="#9A9A9A" fontSize={11} tickLine={false} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: '#FFFFFF',
                              borderColor: '#E5E2DC',
                              borderRadius: 6,
                              fontSize: 12,
                            }}
                          />
                          <Legend wrapperStyle={{ fontSize: 11 }} />
                          <Line
                            type="monotone"
                            dataKey="affected"
                            name="Estimated Affected Area (%)"
                            stroke="#A0522D"
                            strokeWidth={2}
                            dot={{ r: 4 }}
                          />
                          <Line
                            type="monotone"
                            dataKey="severity"
                            name="Severity Score (0-100)"
                            stroke="#4A6741"
                            strokeWidth={2}
                            strokeDasharray="4 4"
                            dot={{ r: 4 }}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                {/* Observation Cards Timeline */}
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold text-base text-[var(--color-text-primary)]">
                      Observation History
                    </h3>
                    {timeline && timeline.observations.length >= 2 && (
                      <span className="text-xs text-[var(--color-text-tertiary)]">
                        Select two observations below to inspect photographic differences
                      </span>
                    )}
                  </div>

                  {timeline?.observations && timeline.observations.length > 0 ? (
                    <div className="space-y-3 relative before:absolute before:inset-0 before:left-4 before:w-0.5 before:bg-[var(--color-border)]">
                      {timeline.observations.map(obs => (
                        <div
                          key={obs.id}
                          className="relative pl-10 group"
                        >
                          {/* Dot marker */}
                          <div className="absolute left-2.5 top-4 w-3.5 h-3.5 rounded-full border-2 border-white bg-[var(--color-botanical)] -translate-x-1/2 shadow-sm" />

                          <div className="surface p-4 hover:border-[var(--color-border-strong)] transition-all flex flex-col md:flex-row md:items-center justify-between gap-4">
                            <div className="flex items-start gap-4">
                              {/* Thumbnail */}
                              <div className="w-16 h-16 rounded-md bg-[var(--color-bg-secondary)] overflow-hidden shrink-0 border border-[var(--color-border)] flex items-center justify-center">
                                {obs.thumbnail_url ? (
                                  <img
                                    src={obs.thumbnail_url}
                                    alt="Specimen"
                                    className="w-full h-full object-cover"
                                  />
                                ) : (
                                  <ImageIcon size={20} className="text-[var(--color-text-tertiary)]" />
                                )}
                              </div>

                              <div className="space-y-1">
                                <div className="flex items-center gap-2">
                                  <span className="font-semibold text-sm text-[var(--color-text-primary)]">
                                    {obs.disease_name || 'Observation Checkpoint'}
                                  </span>
                                  {obs.severity_category && (
                                    <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-medium ${severityClass(obs.severity_category)}`}>
                                      {severityLabel(obs.severity_category)}
                                    </span>
                                  )}
                                </div>

                                <p className="text-xs text-[var(--color-text-secondary)] font-mono">
                                  {formatDate(obs.observed_at)} &bull; Affected: {formatPercentage(obs.affected_area_percentage)}
                                </p>

                                {obs.notes && (
                                  <p className="text-xs text-[var(--color-text-secondary)] italic mt-1">
                                    "{obs.notes}"
                                  </p>
                                )}
                              </div>
                            </div>

                            <div className="flex items-center gap-2 self-end md:self-auto shrink-0">
                              {obs.diagnosis_id && (
                                <Link
                                  to={`/app/diagnosis/${obs.diagnosis_id}`}
                                  className="text-xs text-[var(--color-botanical)] hover:underline font-mono"
                                >
                                  Diagnosis View &rarr;
                                </Link>
                              )}
                              <button
                                onClick={() => handleDeleteObservation(obs.id)}
                                className="p-1.5 text-[var(--color-text-tertiary)] hover:text-red-600 rounded"
                                title="Remove observation"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-6 text-center bg-[var(--color-bg-secondary)]/30 rounded-lg">
                      <p className="text-sm text-[var(--color-text-secondary)]">No observations recorded for this specimen yet.</p>
                      <button onClick={() => setShowAddObs(true)} className="btn btn-secondary btn-sm mt-3 inline-flex">
                        <Plus size={14} /> Add First Observation
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ========================================================
          ADD OBSERVATION MODAL
          ======================================================== */}
      {showAddObs && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="surface p-6 max-w-md w-full space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-3">
              <h3 className="font-semibold text-base text-[var(--color-text-primary)]">
                Record Specimen Observation
              </h3>
              <button onClick={() => setShowAddObs(false)} className="text-[var(--color-text-tertiary)] hover:text-black">
                <X size={18} />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="label-technical text-[10px] block mb-1">Observation Date *</label>
                <input
                  type="date"
                  value={obsDate}
                  onChange={e => setObsDate(e.target.value)}
                  className="text-sm"
                />
              </div>

              <div>
                <label className="label-technical text-[10px] block mb-1">Observed Disease / Condition</label>
                <input
                  type="text"
                  value={obsDisease}
                  onChange={e => setObsDisease(e.target.value)}
                  placeholder="e.g. Septoria Leaf Spot or Healthy Foliage"
                  className="text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-technical text-[10px] block mb-1">Severity Category</label>
                  <select
                    value={obsSeverity}
                    onChange={e => setObsSeverity(e.target.value)}
                    className="text-sm"
                  >
                    <option value="healthy_very_mild">Healthy / Very Mild</option>
                    <option value="mild">Mild</option>
                    <option value="moderate">Moderate</option>
                    <option value="severe">Severe</option>
                  </select>
                </div>

                <div>
                  <label className="label-technical text-[10px] block mb-1">Estimated Affected (%)</label>
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    max="100"
                    value={obsAffected}
                    onChange={e => setObsAffected(e.target.value)}
                    className="text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="label-technical text-[10px] block mb-1">Observation Notes</label>
                <textarea
                  value={obsNotes}
                  onChange={e => setObsNotes(e.target.value)}
                  placeholder="Field notes: lesion appearance, canopy tier, humidity conditions..."
                  rows={3}
                  className="text-sm"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-[var(--color-border)]">
              <button onClick={() => setShowAddObs(false)} className="btn btn-secondary btn-sm">
                Cancel
              </button>
              <button onClick={handleAddObservation} className="btn btn-botanical btn-sm">
                Save Observation
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ========================================================
          "WHAT CHANGED?" COMPARISON MODAL
          ======================================================== */}
      {compareModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 overflow-y-auto">
          <div className="surface p-6 md:p-8 max-w-4xl w-full space-y-6 shadow-2xl my-8">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <ArrowLeftRight size={18} className="text-[var(--color-botanical)]" />
                  <h3 className="heading-editorial text-2xl text-[var(--color-text-primary)]">
                    What Changed? &mdash; Visual Delta Analysis
                  </h3>
                </div>
                <p className="text-xs text-[var(--color-text-secondary)] mt-0.5">
                  Computer-vision comparison between two verified specimen observations.
                </p>
              </div>

              <button
                onClick={() => setCompareModalOpen(false)}
                className="text-[var(--color-text-tertiary)] hover:text-black p-1"
              >
                <X size={20} />
              </button>
            </div>

            {/* Observation Selector Bar */}
            {timeline && timeline.observations.length >= 2 && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 bg-[var(--color-bg-secondary)] rounded-lg">
                <div>
                  <label className="label-technical text-[10px] block mb-1">Observation A (Baseline)</label>
                  <select
                    value={compareObs1Id}
                    onChange={e => {
                      setCompareObs1Id(e.target.value);
                      handleRunComparison(e.target.value, compareObs2Id);
                    }}
                    className="text-xs"
                  >
                    {timeline.observations.map(o => (
                      <option key={o.id} value={o.id}>
                        {formatDate(o.observed_at)} &mdash; {o.disease_name || 'Observation'} ({o.severity_category})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="label-technical text-[10px] block mb-1">Observation B (Comparison)</label>
                  <select
                    value={compareObs2Id}
                    onChange={e => {
                      setCompareObs2Id(e.target.value);
                      handleRunComparison(compareObs1Id, e.target.value);
                    }}
                    className="text-xs"
                  >
                    {timeline.observations.map(o => (
                      <option key={o.id} value={o.id}>
                        {formatDate(o.observed_at)} &mdash; {o.disease_name || 'Observation'} ({o.severity_category})
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            )}

            {compareLoading ? (
              <div className="py-12 flex flex-col items-center justify-center text-sm text-[var(--color-text-tertiary)]">
                <Activity size={24} className="animate-spin text-[var(--color-botanical)] mb-2" />
                <span>Computing color histogram correlation and foliar delta...</span>
              </div>
            ) : compareError ? (
              <div className="p-4 bg-[var(--color-amber-light)] text-[var(--color-amber)] rounded-md text-sm">
                <AlertTriangle size={16} className="inline mr-2" />
                {compareError}
              </div>
            ) : compareResult ? (
              <div className="space-y-6">
                {/* Metric Summary Cards */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div className="surface p-4">
                    <p className="label-technical text-[9px] mb-1">Duration Elapsed</p>
                    <p className="font-mono text-xl font-semibold text-[var(--color-text-primary)]">
                      {compareResult.days_elapsed} days
                    </p>
                  </div>

                  <div className="surface p-4">
                    <p className="label-technical text-[9px] mb-1">Lesion Area Delta</p>
                    <p className={`font-mono text-xl font-semibold ${
                      compareResult.severity_delta_percentage_points > 0 ? 'text-[var(--color-rust)]' : 'text-[var(--color-botanical)]'
                    }`}>
                      {compareResult.severity_delta_percentage_points > 0 ? '+' : ''}
                      {compareResult.severity_delta_percentage_points.toFixed(1)} pp
                    </p>
                  </div>

                  <div className="surface p-4">
                    <p className="label-technical text-[9px] mb-1">Color Correlation</p>
                    <p className="font-mono text-xl font-semibold text-[var(--color-botanical)]">
                      {(compareResult.color_histogram_similarity * 100).toFixed(0)}%
                    </p>
                  </div>

                  <div className="surface p-4">
                    <p className="label-technical text-[9px] mb-1">Visual Status</p>
                    <p className="font-semibold text-xs text-[var(--color-text-primary)] mt-1 capitalize">
                      {compareResult.visual_status.replace(/_/g, ' ')}
                    </p>
                  </div>
                </div>

                {/* Paired Images Side-by-Side */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Observation 1 */}
                  <div className="surface overflow-hidden">
                    <div className="p-3 bg-[var(--color-bg-secondary)] border-b border-[var(--color-border)] flex items-center justify-between">
                      <span className="font-semibold text-xs text-[var(--color-text-primary)]">
                        Observation A &bull; {formatDate(compareResult.obs1.observed_at)}
                      </span>
                      <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-medium ${severityClass(compareResult.obs1.severity_category)}`}>
                        {severityLabel(compareResult.obs1.severity_category)}
                      </span>
                    </div>

                    <div className="h-60 bg-black/5 relative flex items-center justify-center overflow-hidden">
                      {compareResult.obs1.thumbnail_url ? (
                        <img
                          src={compareResult.obs1.thumbnail_url}
                          alt="Observation A"
                          className="w-full h-full object-contain"
                        />
                      ) : (
                        <ImageIcon size={32} className="text-[var(--color-text-tertiary)]" />
                      )}
                    </div>

                    <div className="p-3 text-xs space-y-1">
                      <div className="flex justify-between font-mono">
                        <span className="text-[var(--color-text-secondary)]">Condition:</span>
                        <span className="font-semibold">{compareResult.obs1.disease_name || '—'}</span>
                      </div>
                      <div className="flex justify-between font-mono">
                        <span className="text-[var(--color-text-secondary)]">Affected Area:</span>
                        <span>{formatPercentage(compareResult.obs1.affected_area_percentage)}</span>
                      </div>
                    </div>
                  </div>

                  {/* Observation 2 */}
                  <div className="surface overflow-hidden">
                    <div className="p-3 bg-[var(--color-bg-secondary)] border-b border-[var(--color-border)] flex items-center justify-between">
                      <span className="font-semibold text-xs text-[var(--color-text-primary)]">
                        Observation B &bull; {formatDate(compareResult.obs2.observed_at)}
                      </span>
                      <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-medium ${severityClass(compareResult.obs2.severity_category)}`}>
                        {severityLabel(compareResult.obs2.severity_category)}
                      </span>
                    </div>

                    <div className="h-60 bg-black/5 relative flex items-center justify-center overflow-hidden">
                      {compareResult.obs2.thumbnail_url ? (
                        <img
                          src={compareResult.obs2.thumbnail_url}
                          alt="Observation B"
                          className="w-full h-full object-contain"
                        />
                      ) : (
                        <ImageIcon size={32} className="text-[var(--color-text-tertiary)]" />
                      )}
                    </div>

                    <div className="p-3 text-xs space-y-1">
                      <div className="flex justify-between font-mono">
                        <span className="text-[var(--color-text-secondary)]">Condition:</span>
                        <span className="font-semibold">{compareResult.obs2.disease_name || '—'}</span>
                      </div>
                      <div className="flex justify-between font-mono">
                        <span className="text-[var(--color-text-secondary)]">Affected Area:</span>
                        <span>{formatPercentage(compareResult.obs2.affected_area_percentage)}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Analytical Narrative & Disclaimer */}
                <div className="surface p-4 bg-[var(--color-bg-secondary)]/40 space-y-2">
                  <div className="flex items-center gap-2">
                    <Sparkles size={16} className="text-[var(--color-botanical)]" />
                    <h4 className="font-semibold text-xs text-[var(--color-text-primary)]">
                      Synthesized Visual Progression Findings
                    </h4>
                  </div>
                  <p className="text-xs text-[var(--color-text-primary)] leading-relaxed">
                    {compareResult.summary}
                  </p>
                  <p className="text-[11px] text-[var(--color-text-tertiary)] italic pt-1 border-t border-[var(--color-border)]">
                    {compareResult.disclaimer}
                  </p>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
