// PlantDoc AI — Timeline Page

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus } from 'lucide-react';
import { timelineApi, cropsApi } from '../lib/api';
import { formatDate, severityLabel, severityClass, formatPercentage } from '../lib/utils';
import type { PlantProfile, TimelineData, Crop } from '../types';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export default function Timeline() {
  const [profiles, setProfiles] = useState<PlantProfile[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<TimelineData | null>(null);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState('');
  const [newCropId, setNewCropId] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([timelineApi.listProfiles(), cropsApi.list()])
      .then(([p, c]) => { setProfiles(p); setCrops(c); })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedId) {
      timelineApi.getTimeline(selectedId).then(setTimeline).catch(() => {});
    }
  }, [selectedId]);

  const createProfile = async () => {
    if (!newName.trim()) return;
    const profile = await timelineApi.createProfile({
      name: newName,
      crop_id: newCropId || undefined,
    });
    setProfiles(prev => [profile, ...prev]);
    setShowCreate(false);
    setNewName('');
    setNewCropId('');
    setSelectedId(profile.id);
  };

  const chartData = timeline?.observations.map(obs => ({
    date: formatDate(obs.observed_at),
    severity: obs.severity_score ?? 0,
    affected: obs.affected_area_percentage ?? 0,
  })) ?? [];

  if (loading) {
    return <div className="p-8 text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">Loading...</div>;
  }

  return (
    <div className="p-8 max-w-5xl">
      <div className="flex items-center justify-between mb-6">
        <div>
          <p className="label-technical mb-2">Timeline</p>
          <h1 className="heading-editorial text-3xl">Plant health timeline</h1>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn btn-secondary btn-sm">
          <Plus size={14} /> New Plant
        </button>
      </div>

      {showCreate && (
        <div className="surface p-5 mb-6 space-y-3">
          <input type="text" value={newName} onChange={e => setNewName(e.target.value)} placeholder="Plant name (e.g., Garden Tomato #1)" />
          <select value={newCropId} onChange={e => setNewCropId(e.target.value)}>
            <option value="">Select crop (optional)</option>
            {crops.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <div className="flex gap-2">
            <button onClick={createProfile} className="btn btn-primary btn-sm">Create</button>
            <button onClick={() => setShowCreate(false)} className="btn btn-secondary btn-sm">Cancel</button>
          </div>
        </div>
      )}

      {profiles.length === 0 ? (
        <div className="surface p-12 text-center">
          <p className="text-sm text-[var(--color-text-secondary)] mb-1">No plant profiles yet</p>
          <p className="text-xs text-[var(--color-text-tertiary)]">Add observations over time to build a plant health timeline.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Profile list */}
          <div className="space-y-2">
            {profiles.map(p => (
              <button
                key={p.id}
                onClick={() => setSelectedId(p.id)}
                className={`w-full text-left p-4 rounded-lg border transition-colors ${
                  selectedId === p.id
                    ? 'border-[var(--color-botanical)] bg-[var(--color-botanical-light)]/30'
                    : 'border-[var(--color-border)] hover:border-[var(--color-border-strong)]'
                }`}
              >
                <p className="text-sm font-medium">{p.name}</p>
                <p className="text-xs text-[var(--color-text-secondary)]">{p.crop_name || 'Unknown crop'}</p>
                <div className="flex items-center gap-3 mt-2 text-xs text-[var(--color-text-tertiary)]">
                  <span>{p.observation_count} observations</span>
                  {p.latest_severity && (
                    <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${severityClass(p.latest_severity)}`}>
                      {severityLabel(p.latest_severity)}
                    </span>
                  )}
                </div>
              </button>
            ))}
          </div>

          {/* Timeline detail */}
          <div className="lg:col-span-2">
            {!selectedId ? (
              <div className="surface p-8 text-center text-sm text-[var(--color-text-tertiary)]">
                Select a plant to view its timeline
              </div>
            ) : timeline ? (
              <div className="space-y-6">
                <div className="surface p-5">
                  <p className="label-technical text-[10px] mb-3">Severity Over Time</p>
                  {chartData.length > 1 ? (
                    <ResponsiveContainer width="100%" height={200}>
                      <LineChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
                        <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="var(--color-text-tertiary)" />
                        <YAxis tick={{ fontSize: 10 }} stroke="var(--color-text-tertiary)" domain={[0, 1]} />
                        <Tooltip />
                        <Line type="monotone" dataKey="severity" stroke="var(--color-rust)" strokeWidth={2} dot={{ r: 3 }} name="Severity" />
                        <Line type="monotone" dataKey="affected" stroke="var(--color-amber)" strokeWidth={2} dot={{ r: 3 }} name="Affected %" />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : (
                    <p className="text-xs text-[var(--color-text-tertiary)] text-center py-8">
                      At least two observations are needed to display a chart.
                    </p>
                  )}
                </div>

                {/* Observation list */}
                <div>
                  <p className="label-technical text-[10px] mb-3">Observations</p>
                  {timeline.observations.length === 0 ? (
                    <p className="text-sm text-[var(--color-text-tertiary)]">No observations yet. Link a diagnosis to add one.</p>
                  ) : (
                    <div className="space-y-3">
                      {timeline.observations.map(obs => (
                        <div key={obs.id} className="surface p-4 flex items-center justify-between">
                          <div>
                            <p className="text-sm font-medium">{obs.disease_name || 'Observation'}</p>
                            <p className="text-xs text-[var(--color-text-tertiary)]">{formatDate(obs.observed_at)}</p>
                          </div>
                          <div className="flex items-center gap-4 text-sm">
                            <span className={`px-2 py-0.5 rounded text-xs font-medium ${severityClass(obs.severity_category)}`}>
                              {severityLabel(obs.severity_category)}
                            </span>
                            <span className="font-mono text-xs">{formatPercentage(obs.affected_area_percentage)}</span>
                            {obs.diagnosis_id && (
                              <Link to={`/app/diagnosis/${obs.diagnosis_id}`} className="text-xs text-[var(--color-botanical)] hover:underline">
                                View
                              </Link>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="animate-pulse-subtle text-sm text-[var(--color-text-tertiary)]">Loading timeline...</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
