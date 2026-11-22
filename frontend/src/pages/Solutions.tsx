// PlantDoc AI — Solutions & Resource Discovery Workspace

import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  BookOpen, Bookmark, BookmarkCheck, ExternalLink,
  HelpCircle, CheckCircle2, ChevronRight, RefreshCw, AlertTriangle,
  Play, Info, ShieldCheck, ArrowLeft, Send, Sparkles,
  Columns, ThumbsUp, ThumbsDown
} from 'lucide-react';
import { solutionsApi, diagnosisApi } from '../lib/api';
import type {
  SolutionResource, SolutionDiscoveryResponse, UserIntent,
  SolutionCategory, DiagnosisSummary
} from '../types';

export default function Solutions() {
  const { diagnosisId } = useParams<{ diagnosisId: string }>();

  const [activeDiagnosisId, setActiveDiagnosisId] = useState<string | null>(diagnosisId || null);
  const [recentDiagnoses, setRecentDiagnoses] = useState<DiagnosisSummary[]>([]);
  const [discovery, setDiscovery] = useState<SolutionDiscoveryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<SolutionCategory>('all');
  const [selectedIntent, setSelectedIntent] = useState<UserIntent>('manage');

  // Detail Modal
  const [activeResource, setActiveResource] = useState<SolutionResource | null>(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);

  // Ask about resource
  const [askInput, setAskInput] = useState('');
  const [askLoading, setAskLoading] = useState(false);
  const [askAnswer, setAskAnswer] = useState<{ answer: string; sections: { title: string; content: string }[] } | null>(null);

  // Comparison mode
  const [compareList, setCompareList] = useState<SolutionResource[]>([]);
  const [compareModalOpen, setCompareModalOpen] = useState(false);

  // Load recent diagnoses if no diagnosisId is given
  useEffect(() => {
    if (!diagnosisId) {
      diagnosisApi.history({ per_page: 5 }).then(res => {
        setRecentDiagnoses(res.items);
        if (res.items.length > 0 && !activeDiagnosisId) {
          setActiveDiagnosisId(res.items[0].id);
        }
      }).catch(() => {});
    } else {
      setActiveDiagnosisId(diagnosisId);
    }
  }, [diagnosisId]);

  // Load solutions when activeDiagnosisId or selectedIntent changes
  useEffect(() => {
    if (activeDiagnosisId) {
      fetchDiscovery(activeDiagnosisId, selectedIntent, false);
    }
  }, [activeDiagnosisId, selectedIntent]);

  const fetchDiscovery = async (diagId: string, intent: UserIntent, forceRefresh: boolean = false) => {
    setLoading(true);
    if (forceRefresh) setRefreshing(true);
    try {
      const res = await solutionsApi.discover(diagId, intent, forceRefresh);
      setDiscovery(res);
    } catch {
      // ignore
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleToggleSave = async (resource: SolutionResource, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    try {
      const res = await solutionsApi.toggleSave(resource.id);
      resource.is_saved = res.is_saved;
      if (discovery) {
        setDiscovery({
          ...discovery,
          resources: discovery.resources.map(r => r.id === resource.id ? { ...r, is_saved: res.is_saved } : r)
        });
      }
    } catch {
      // ignore
    }
  };

  const handleFeedback = async (resourceId: string, rating: 'useful' | 'not_useful') => {
    try {
      await solutionsApi.submitFeedback(resourceId, rating);
      if (activeResource && activeResource.id === resourceId) {
        setActiveResource({ ...activeResource, user_rating: rating });
      }
      if (discovery) {
        setDiscovery({
          ...discovery,
          resources: discovery.resources.map(r => r.id === resourceId ? { ...r, user_rating: rating } : r)
        });
      }
    } catch {
      // ignore
    }
  };

  const handleAskResource = async () => {
    if (!activeResource || !askInput.trim()) return;
    setAskLoading(true);
    setAskAnswer(null);
    try {
      const res = await solutionsApi.askResource(activeResource.id, askInput.trim());
      setAskAnswer(res);
    } catch {
      setAskAnswer({
        answer: "Unable to process question for this resource.",
        sections: []
      });
    } finally {
      setAskLoading(false);
    }
  };

  const toggleCompare = (resource: SolutionResource, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    if (compareList.some(r => r.id === resource.id)) {
      setCompareList(compareList.filter(r => r.id !== resource.id));
    } else {
      if (compareList.length >= 2) {
        setCompareList([compareList[1], resource]);
      } else {
        setCompareList([...compareList, resource]);
      }
    }
  };

  const openDetail = (resource: SolutionResource) => {
    setActiveResource(resource);
    setAskAnswer(null);
    setAskInput('');
    setDetailModalOpen(true);
  };

  const intents: { key: UserIntent; label: string }[] = [
    { key: 'manage', label: 'Management' },
    { key: 'identify', label: 'Identification' },
    { key: 'prevent', label: 'Prevention' },
    { key: 'understand', label: 'Pathology & Causes' },
    { key: 'care', label: 'Plant Care' },
    { key: 'recovery', label: 'Crop Recovery' },
  ];

  const categories: { key: SolutionCategory; label: string }[] = [
    { key: 'all', label: 'All Resources' },
    { key: 'manage', label: 'Management' },
    { key: 'identify', label: 'Identify' },
    { key: 'prevent', label: 'Prevention' },
    { key: 'understand', label: 'Understand' },
    { key: 'care', label: 'Care' },
    { key: 'saved', label: 'Saved' },
  ];

  const filteredResources = (discovery?.resources || []).filter(r => {
    if (selectedCategory === 'all') return true;
    if (selectedCategory === 'saved') return r.is_saved;
    return r.category === selectedCategory;
  });

  return (
    <div className="p-8 max-w-6xl animate-fade-in">
      {/* Header & Diagnosis Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <p className="label-technical mb-1">Intelligent Solutions</p>
          <h1 className="heading-editorial text-3xl">PlantDoc Solutions</h1>
          <p className="text-xs text-[var(--color-text-secondary)] mt-1">
            Dynamic educational resources, video guides, and university extension agronomy matched to your plant analysis.
          </p>
        </div>

        {recentDiagnoses.length > 0 && !diagnosisId && (
          <div className="flex items-center gap-2">
            <span className="text-xs text-[var(--color-text-tertiary)]">Diagnosis:</span>
            <select
              value={activeDiagnosisId || ''}
              onChange={(e) => setActiveDiagnosisId(e.target.value)}
              className="text-xs py-1.5 px-3 rounded border border-[var(--color-border)] bg-[var(--color-bg-surface)]"
            >
              {recentDiagnoses.map(d => (
                <option key={d.id} value={d.id}>
                  PD-{d.diagnosis_number}: {d.crop_name || d.plant_common_name} ({d.disease_name || 'Care'})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      <hr className="divider mb-8" />

      {/* Current Diagnosis Context Banner */}
      {discovery && (
        <div className="surface p-6 border border-[var(--color-border)] rounded-lg mb-8 bg-[var(--color-bg-surface)]">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
            <div>
              <span className="label-technical text-[10px] text-[var(--color-botanical)] font-bold">
                ACTIVE DIAGNOSTIC CONTEXT
              </span>
              <h2 className="text-2xl font-semibold mt-1">
                {discovery.plant_name} — {discovery.disease_name || (discovery.is_unsupported_plant ? 'Botanical Care' : 'General Care')}
              </h2>
            </div>

            <div className="flex items-center gap-3">
              {discovery.diagnosis_id && (
                <Link
                  to={`/app/diagnosis/${discovery.diagnosis_id}`}
                  className="btn btn-secondary btn-sm flex items-center gap-1.5"
                >
                  <ArrowLeft size={13} />
                  Back to Evidence Lab
                </Link>
              )}
              <button
                onClick={() => activeDiagnosisId && fetchDiscovery(activeDiagnosisId, selectedIntent, true)}
                disabled={refreshing}
                className="btn btn-secondary btn-sm flex items-center gap-1.5"
              >
                <RefreshCw size={13} className={refreshing ? 'animate-spin' : ''} />
                Refresh
              </button>
            </div>
          </div>

          {/* Search Transparency */}
          <div className="pt-3 border-t border-[var(--color-border)] flex flex-wrap items-center gap-2 text-xs">
            <span className="text-[var(--color-text-tertiary)] font-mono">Query Context:</span>
            {discovery.search_context.map((ctx, idx) => (
              <span
                key={idx}
                className="px-2 py-0.5 rounded bg-[var(--color-bg-secondary)] border border-[var(--color-border)] text-[var(--color-text-secondary)] font-mono text-[11px]"
              >
                {ctx}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* User Intent Selector */}
      <div className="mb-6">
        <p className="label-technical text-[10px] mb-2.5">What is your primary goal?</p>
        <div className="flex flex-wrap gap-2">
          {intents.map(int => (
            <button
              key={int.key}
              onClick={() => setSelectedIntent(int.key)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                selectedIntent === int.key
                  ? 'bg-[var(--color-botanical)] text-white border-[var(--color-botanical)]'
                  : 'bg-[var(--color-bg-surface)] text-[var(--color-text-secondary)] border-[var(--color-border)] hover:border-[var(--color-border-strong)]'
              }`}
            >
              {int.label}
            </button>
          ))}
        </div>
      </div>

      {/* Category Filter Tabs */}
      <div className="flex border-b border-[var(--color-border)] mb-8 overflow-x-auto">
        {categories.map(cat => {
          const count = discovery?.categories_count[cat.key] ?? 0;
          return (
            <button
              key={cat.key}
              onClick={() => setSelectedCategory(cat.key)}
              className={`px-4 py-2.5 text-xs font-medium border-b-2 whitespace-nowrap transition-colors flex items-center gap-1.5 ${
                selectedCategory === cat.key
                  ? 'border-[var(--color-botanical)] text-[var(--color-botanical)] font-semibold'
                  : 'border-transparent text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)]'
              }`}
            >
              {cat.label}
              <span className="text-[10px] font-mono px-1.5 py-0.2 rounded-full bg-[var(--color-bg-secondary)] text-[var(--color-text-tertiary)]">
                {count}
              </span>
            </button>
          );
        })}
      </div>

      {loading ? (
        <div className="py-16 text-center">
          <div className="animate-pulse-subtle text-sm text-[var(--color-text-tertiary)] mb-2">
            Searching peer-reviewed extension guides and instructional media...
          </div>
          <p className="text-xs text-[var(--color-text-tertiary)] font-mono">
            Evaluating multi-factor relevance against {discovery?.plant_name || 'plant'}
          </p>
        </div>
      ) : filteredResources.length === 0 ? (
        /* Zero Results Fallback */
        <div className="surface p-8 border border-[var(--color-border)] rounded-lg text-center my-8">
          <Info size={28} className="mx-auto mb-3 text-[var(--color-amber)]" />
          <h3 className="font-semibold text-base mb-1">No Resources Found for this Category</h3>
          <p className="text-xs text-[var(--color-text-secondary)] max-w-md mx-auto mb-6">
            PlantDoc could not find sufficiently relevant verified video resources matching this specific filter.
          </p>
          <div className="flex justify-center gap-3">
            <Link to="/app/knowledge" className="btn btn-secondary btn-sm">
              Explore Knowledge Base
            </Link>
            <button onClick={() => setSelectedCategory('all')} className="btn btn-primary btn-sm">
              Show All Categories
            </button>
          </div>
        </div>
      ) : (
        <>
          {/* Top Recommendation Spotlight (if viewing 'all' and top item exists) */}
          {selectedCategory === 'all' && discovery?.top_recommendation && (
            <div className="mb-8">
              <p className="label-technical text-[10px] text-[var(--color-botanical)] mb-2 font-bold flex items-center gap-1">
                <Sparkles size={12} />
                TOP RECOMMENDED SOLUTION
              </p>
              <div
                onClick={() => openDetail(discovery.top_recommendation!)}
                className="surface p-6 border-2 border-[var(--color-botanical)]/40 rounded-lg hover:border-[var(--color-botanical)] transition-all cursor-pointer bg-[var(--color-bg-surface)]"
              >
                <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
                  {discovery.top_recommendation.thumbnail_url && (
                    <div className="md:col-span-4 relative rounded-md overflow-hidden bg-[var(--color-bg-secondary)] aspect-video border border-[var(--color-border)]">
                      <img
                        src={discovery.top_recommendation.thumbnail_url}
                        alt={discovery.top_recommendation.title}
                        className="w-full h-full object-cover"
                      />
                      <div className="absolute inset-0 bg-black/20 flex items-center justify-center">
                        <div className="w-10 h-10 rounded-full bg-white/90 text-[var(--color-text-primary)] flex items-center justify-center shadow">
                          <Play size={18} className="ml-0.5" />
                        </div>
                      </div>
                      {discovery.top_recommendation.duration_seconds && (
                        <span className="absolute bottom-2 right-2 px-1.5 py-0.5 rounded bg-black/80 text-[10px] text-white font-mono">
                          {Math.floor(discovery.top_recommendation.duration_seconds / 60)}:
                          {(discovery.top_recommendation.duration_seconds % 60).toString().padStart(2, '0')}
                        </span>
                      )}
                    </div>
                  )}

                  <div className={discovery.top_recommendation.thumbnail_url ? "md:col-span-8 flex flex-col justify-between" : "md:col-span-12"}>
                    <div>
                      <div className="flex items-center gap-2 mb-2">
                        <span className="px-2 py-0.5 text-[10px] uppercase font-mono font-bold rounded bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] border border-[var(--color-botanical)]/20">
                          {discovery.top_recommendation.category}
                        </span>
                        <span className="text-xs text-[var(--color-text-tertiary)] font-mono">
                          {discovery.top_recommendation.source_name}
                        </span>
                        <span className="ml-auto text-xs font-mono font-bold text-[var(--color-botanical)]">
                          {Math.round(discovery.top_recommendation.relevance_score * 100)}% Match
                        </span>
                      </div>

                      <h3 className="text-lg font-semibold mb-2 hover:text-[var(--color-botanical)] transition-colors">
                        {discovery.top_recommendation.title}
                      </h3>

                      <p className="text-xs text-[var(--color-text-secondary)] line-clamp-2 leading-relaxed mb-4">
                        {discovery.top_recommendation.description}
                      </p>

                      {discovery.top_recommendation.relevance_reasons.length > 0 && (
                        <div className="space-y-1 mb-4">
                          {discovery.top_recommendation.relevance_reasons.slice(0, 3).map((r, i) => (
                            <div key={i} className="flex items-center gap-1.5 text-xs text-[var(--color-text-secondary)]">
                              <CheckCircle2 size={12} className="text-[var(--color-botanical)] flex-shrink-0" />
                              <span>{r}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-3 pt-2 border-t border-[var(--color-border)]">
                      <button
                        onClick={(e) => { e.stopPropagation(); openDetail(discovery.top_recommendation!); }}
                        className="btn btn-primary btn-sm"
                      >
                        Inspect Details & Transcript
                      </button>
                      <a
                        href={discovery.top_recommendation.url}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="btn btn-secondary btn-sm flex items-center gap-1.5"
                      >
                        Open Source <ExternalLink size={12} />
                      </a>
                      <button
                        onClick={(e) => handleToggleSave(discovery.top_recommendation!, e)}
                        className="ml-auto p-2 text-[var(--color-text-secondary)] hover:text-[var(--color-botanical)] transition-colors"
                      >
                        {discovery.top_recommendation.is_saved ? <BookmarkCheck size={18} className="text-[var(--color-botanical)]" /> : <Bookmark size={18} />}
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Editorial Resource Rows */}
          <div className="space-y-3 mb-10">
            <div className="flex items-center justify-between mb-2">
              <p className="label-technical text-[10px]">Recommended Library</p>
              {compareList.length > 0 && (
                <button
                  onClick={() => setCompareModalOpen(true)}
                  className="text-xs text-[var(--color-botanical)] hover:underline flex items-center gap-1"
                >
                  <Columns size={13} />
                  Compare Selected ({compareList.length})
                </button>
              )}
            </div>

            {filteredResources.map((res) => (
              <div
                key={res.id}
                onClick={() => openDetail(res)}
                className="surface p-4 border border-[var(--color-border)] rounded-lg hover:border-[var(--color-border-strong)] transition-all cursor-pointer flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
              >
                <div className="flex items-start gap-4 flex-1 min-w-0">
                  {res.thumbnail_url ? (
                    <div className="w-24 h-16 rounded overflow-hidden bg-[var(--color-bg-secondary)] flex-shrink-0 relative border border-[var(--color-border)]">
                      <img src={res.thumbnail_url} alt="" className="w-full h-full object-cover" />
                      <div className="absolute inset-0 bg-black/10 flex items-center justify-center">
                        <Play size={14} className="text-white" />
                      </div>
                    </div>
                  ) : (
                    <div className="w-12 h-12 rounded bg-[var(--color-bg-secondary)] flex items-center justify-center flex-shrink-0 text-[var(--color-botanical)]">
                      <BookOpen size={20} />
                    </div>
                  )}

                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[10px] uppercase font-mono px-1.5 py-0.5 rounded bg-[var(--color-bg-secondary)] border border-[var(--color-border)] text-[var(--color-text-secondary)]">
                        {res.category}
                      </span>
                      <span className="text-xs text-[var(--color-text-tertiary)] truncate">
                        {res.source_name} {res.channel_or_author && `· ${res.channel_or_author}`}
                      </span>
                      {res.has_transcript && (
                        <span className="text-[9px] px-1.5 py-0.2 rounded bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] border border-[var(--color-botanical)]/20 font-mono">
                          TRANSCRIPT
                        </span>
                      )}
                    </div>

                    <h4 className="text-sm font-semibold truncate hover:text-[var(--color-botanical)] transition-colors">
                      {res.title}
                    </h4>

                    <p className="text-xs text-[var(--color-text-secondary)] line-clamp-1 mt-0.5">
                      {res.description}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-4 self-end sm:self-center">
                  <div className="text-right">
                    <p className="text-[10px] label-technical mb-0.5">Match</p>
                    <p className="font-mono text-xs font-bold text-[var(--color-botanical)]">
                      {Math.round(res.relevance_score * 100)}%
                    </p>
                  </div>

                  <button
                    onClick={(e) => toggleCompare(res, e)}
                    className={`p-1.5 rounded border text-xs ${
                      compareList.some(r => r.id === res.id)
                        ? 'border-[var(--color-botanical)] text-[var(--color-botanical)] bg-[var(--color-botanical)]/10'
                        : 'border-[var(--color-border)] text-[var(--color-text-tertiary)] hover:border-[var(--color-border-strong)]'
                    }`}
                    title="Select to compare"
                  >
                    <Columns size={14} />
                  </button>

                  <button
                    onClick={(e) => handleToggleSave(res, e)}
                    className="p-1.5 text-[var(--color-text-secondary)] hover:text-[var(--color-botanical)] transition-colors"
                    title={res.is_saved ? "Remove bookmark" : "Save resource"}
                  >
                    {res.is_saved ? <BookmarkCheck size={18} className="text-[var(--color-botanical)]" /> : <Bookmark size={18} />}
                  </button>

                  <ChevronRight size={16} className="text-[var(--color-text-tertiary)]" />
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {/* Resource Safety Disclaimer */}
      <div className="flex items-start gap-2.5 p-4 surface border border-[var(--color-border)] rounded-lg text-xs text-[var(--color-text-secondary)] mb-8">
        <AlertTriangle size={16} className="mt-0.5 flex-shrink-0 text-[var(--color-amber)]" />
        <p className="leading-relaxed">
          <strong>External Resource Disclaimer:</strong> PlantDoc recommends external educational media based on algorithmic relevance factors. External content has not necessarily been independently verified by PlantDoc. Always consult certified agricultural extension personnel before applying chemical treatments or altering field management schedules.
        </p>
      </div>

      {/* ============================================ */}
      {/* VIDEO / RESOURCE DETAIL MODAL */}
      {/* ============================================ */}
      {detailModalOpen && activeResource && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[var(--color-bg-surface)] border border-[var(--color-border)] rounded-lg max-w-3xl w-full max-h-[90vh] overflow-y-auto p-6 animate-fade-in shadow-2xl">
            {/* Header */}
            <div className="flex items-start justify-between gap-4 mb-4">
              <div>
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="text-[10px] uppercase font-mono px-2 py-0.5 rounded bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] border border-[var(--color-botanical)]/20 font-bold">
                    {activeResource.category}
                  </span>
                  <span className="text-xs text-[var(--color-text-tertiary)] font-mono">
                    {activeResource.source_name}
                  </span>
                  <span className="text-xs font-mono font-bold text-[var(--color-botanical)]">
                    {Math.round(activeResource.relevance_score * 100)}% Match
                  </span>
                </div>
                <h2 className="text-xl font-bold leading-snug">{activeResource.title}</h2>
              </div>
              <button
                onClick={() => setDetailModalOpen(false)}
                className="text-[var(--color-text-tertiary)] hover:text-[var(--color-text-primary)] text-sm p-1"
              >
                ✕
              </button>
            </div>

            <hr className="divider mb-6" />

            {/* Why Recommended Rationale Box */}
            <div className="p-4 rounded-md bg-[var(--color-bg-secondary)] border border-[var(--color-border)] mb-6">
              <p className="label-technical text-[10px] mb-2 font-bold text-[var(--color-botanical)] flex items-center gap-1.5">
                <ShieldCheck size={13} />
                WHY PLANTDOC RECOMMENDED THIS
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {activeResource.relevance_reasons.map((reason, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-[var(--color-text-secondary)]">
                    <CheckCircle2 size={13} className="text-[var(--color-botanical)] flex-shrink-0" />
                    <span>{reason}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Description */}
            {activeResource.description && (
              <div className="mb-6">
                <p className="label-technical text-[10px] mb-1.5">Description</p>
                <p className="text-xs text-[var(--color-text-secondary)] leading-relaxed">
                  {activeResource.description}
                </p>
              </div>
            )}

            {/* Transcript Summary */}
            <div className="mb-6">
              <p className="label-technical text-[10px] mb-2 font-bold">Content & Key Topics</p>
              {activeResource.has_transcript && activeResource.transcript_summary ? (
                <div className="space-y-3">
                  <div className="p-3 bg-[var(--color-bg-secondary)] rounded text-xs whitespace-pre-line text-[var(--color-text-secondary)] leading-relaxed">
                    {activeResource.transcript_summary}
                  </div>
                  {activeResource.key_topics.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {activeResource.key_topics.map((t, idx) => (
                        <span key={idx} className="px-2 py-0.5 text-[11px] rounded bg-[var(--color-bg-surface)] border border-[var(--color-border)] text-[var(--color-text-secondary)]">
                          • {t}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-xs italic text-[var(--color-text-tertiary)]">
                  Video summary unavailable for this resource.
                </p>
              )}
            </div>

            {/* Timestamps */}
            {activeResource.timestamps.length > 0 && (
              <div className="mb-6">
                <p className="label-technical text-[10px] mb-2">Key Timestamps</p>
                <div className="space-y-1.5">
                  {activeResource.timestamps.map((ts, idx) => (
                    <a
                      key={idx}
                      href={`${activeResource.url}&t=${ts.seconds}s`}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-3 p-2 rounded hover:bg-[var(--color-bg-secondary)] text-xs transition-colors border border-transparent hover:border-[var(--color-border)]"
                    >
                      <span className="font-mono text-[var(--color-botanical)] font-bold">{ts.time_str}</span>
                      <span className="text-[var(--color-text-secondary)]">{ts.label}</span>
                      <ExternalLink size={11} className="ml-auto text-[var(--color-text-tertiary)]" />
                    </a>
                  ))}
                </div>
              </div>
            )}

            {/* Ask PlantDoc about this video */}
            <div className="p-4 border border-[var(--color-border)] rounded-md mb-6 bg-[var(--color-bg-surface)]">
              <p className="label-technical text-[10px] mb-2 flex items-center gap-1">
                <HelpCircle size={12} />
                ASK PLANTDOC ABOUT THIS RESOURCE
              </p>
              <div className="flex gap-2 mb-2">
                <input
                  type="text"
                  value={askInput}
                  onChange={(e) => setAskInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleAskResource()}
                  placeholder="e.g. What management steps does this video cover?"
                  className="flex-1 text-xs"
                />
                <button
                  onClick={handleAskResource}
                  disabled={askLoading || !askInput.trim()}
                  className="btn btn-primary btn-sm"
                >
                  {askLoading ? '...' : <Send size={13} />}
                </button>
              </div>

              {askAnswer && (
                <div className="mt-3 p-3 bg-[var(--color-bg-secondary)] rounded text-xs whitespace-pre-wrap text-[var(--color-text-secondary)] leading-relaxed">
                  {askAnswer.answer}
                </div>
              )}
            </div>

            {/* Utility Feedback */}
            <div className="flex items-center justify-between pt-4 border-t border-[var(--color-border)] text-xs">
              <div className="flex items-center gap-2">
                <span className="text-[var(--color-text-tertiary)]">Was this resource useful?</span>
                <button
                  onClick={() => handleFeedback(activeResource.id, 'useful')}
                  className={`p-1.5 rounded border ${
                    activeResource.user_rating === 'useful'
                      ? 'bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] border-[var(--color-botanical)]'
                      : 'border-[var(--color-border)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]'
                  }`}
                >
                  <ThumbsUp size={13} />
                </button>
                <button
                  onClick={() => handleFeedback(activeResource.id, 'not_useful')}
                  className={`p-1.5 rounded border ${
                    activeResource.user_rating === 'not_useful'
                      ? 'bg-[var(--color-rust)]/10 text-[var(--color-rust)] border-[var(--color-rust)]'
                      : 'border-[var(--color-border)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]'
                  }`}
                >
                  <ThumbsDown size={13} />
                </button>
              </div>

              <div className="flex items-center gap-3">
                <button
                  onClick={() => handleToggleSave(activeResource)}
                  className="btn btn-secondary btn-sm flex items-center gap-1.5"
                >
                  {activeResource.is_saved ? <BookmarkCheck size={14} className="text-[var(--color-botanical)]" /> : <Bookmark size={14} />}
                  {activeResource.is_saved ? 'Saved' : 'Save'}
                </button>
                <a
                  href={activeResource.url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn btn-primary btn-sm flex items-center gap-1.5"
                >
                  Open External Source <ExternalLink size={13} />
                </a>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ============================================ */}
      {/* SIDE-BY-SIDE RESOURCE COMPARISON MODAL */}
      {/* ============================================ */}
      {compareModalOpen && compareList.length >= 2 && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[var(--color-bg-surface)] border border-[var(--color-border)] rounded-lg max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6 animate-fade-in shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold flex items-center gap-2">
                <Columns size={18} />
                Resource Comparison
              </h2>
              <button onClick={() => setCompareModalOpen(false)} className="text-sm p-1">✕</button>
            </div>
            <hr className="divider mb-6" />

            <div className="grid grid-cols-2 gap-6">
              {compareList.slice(0, 2).map((res, i) => (
                <div key={res.id} className="surface p-5 border border-[var(--color-border)] rounded-lg space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] label-technical">Resource {i + 1}</span>
                    <span className="font-mono text-xs font-bold text-[var(--color-botanical)]">
                      {Math.round(res.relevance_score * 100)}% Match
                    </span>
                  </div>
                  <h3 className="font-semibold text-base leading-snug">{res.title}</h3>
                  <div className="space-y-2 text-xs border-y border-[var(--color-border)] py-3">
                    <p><strong className="text-[var(--color-text-tertiary)]">Category:</strong> <span className="capitalize">{res.category}</span></p>
                    <p><strong className="text-[var(--color-text-tertiary)]">Source:</strong> {res.source_name}</p>
                    <p><strong className="text-[var(--color-text-tertiary)]">Quality Tier:</strong> <span className="capitalize">{res.source_quality_tier.replace('_', ' ')}</span></p>
                    <p><strong className="text-[var(--color-text-tertiary)]">Transcript:</strong> {res.has_transcript ? 'Verified Available' : 'Unavailable'}</p>
                  </div>
                  <a
                    href={res.url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-secondary btn-sm w-full flex items-center justify-center gap-1.5"
                  >
                    Open Resource <ExternalLink size={12} />
                  </a>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
