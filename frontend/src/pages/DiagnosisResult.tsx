// PlantDoc AI — Diagnosis Result Page (flagship screen)
// Handles all result states: completed, no_plant, unsupported_plant

import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Download, MessageSquare, Check, AlertTriangle, Info,
  Leaf, Search, Activity, Clock, HelpCircle,
  ChevronDown, ChevronUp, Send, Layers,
} from 'lucide-react';
import { diagnosisApi, feedbackApi, reportsApi, assistantApi } from '../lib/api';
import {
  formatDiagnosisId, formatConfidence, formatPercentage, formatSeparationMargin,
  formatDateTime, severityLabel, severityClass, getArtifactUrl,
} from '../lib/utils';
import type {
  DiagnosisResponse, FeedbackRequest, QualityDimension,
  TraceEvent, AssistantResponse,
} from '../types';
import { CONFIDENCE_LABELS } from '../types';

type ViewMode = 'original' | 'segmentation' | 'gradcam' | 'gradcam_heatmap' | 'plant_region' | 'split_comparison';

export default function DiagnosisResult() {
  const { id } = useParams<{ id: string }>();
  const [diagnosis, setDiagnosis] = useState<DiagnosisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<ViewMode>('original');
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [feedbackRating, setFeedbackRating] = useState<'correct' | 'incorrect' | 'unsure' | ''>('');
  const [feedbackComment, setFeedbackComment] = useState('');
  const [feedbackSent, setFeedbackSent] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);
  const [qualityOpen, setQualityOpen] = useState(false);
  // Assistant
  const [askOpen, setAskOpen] = useState(false);
  const [askQuestion, setAskQuestion] = useState('');
  const [askLoading, setAskLoading] = useState(false);
  const [askResponse, setAskResponse] = useState<AssistantResponse | null>(null);
  const [suggestions, setSuggestions] = useState<string[]>([]);

  useEffect(() => {
    if (!id) return;
    diagnosisApi.get(id)
      .then((d) => {
        setDiagnosis(d);
        setFeedbackSent(d.has_feedback);
      })
      .catch(() => {})
      .finally(() => setLoading(false));

    // Load suggestions
    assistantApi.suggestions(id)
      .then(setSuggestions)
      .catch(() => {});
  }, [id]);

  const getArtifact = (type: string) =>
    diagnosis?.artifacts.find(a => a.artifact_type === type);

  const currentImage = getArtifact(viewMode) || getArtifact('original');

  const submitFeedback = async () => {
    if (!id || !feedbackRating) return;
    try {
      const data: FeedbackRequest = {
        diagnosis_id: id,
        rating: feedbackRating,
        comments: feedbackComment || undefined,
      };
      await feedbackApi.submit(data);
      setFeedbackSent(true);
      setFeedbackOpen(false);
    } catch { /* ignore */ }
  };

  const askPlantDoc = async (question: string) => {
    if (!question.trim() || !id) return;
    setAskLoading(true);
    setAskResponse(null);
    try {
      const res = await assistantApi.ask(question, id);
      setAskResponse(res);
    } catch {
      setAskResponse({
        answer: 'Unable to process your question. Please try again.',
        sections: [],
        source: 'error',
        context_used: [],
      });
    } finally {
      setAskLoading(false);
    }
  };

  // Parse quality dimensions
  const qualityDimensions: QualityDimension[] = diagnosis?.image_quality_details
    ? (() => { try { return JSON.parse(diagnosis.image_quality_details); } catch { return []; } })()
    : [];

  // Parse diagnostic trace
  const traceEvents: TraceEvent[] = diagnosis?.diagnostic_trace
    ? (() => { try { return JSON.parse(diagnosis.diagnostic_trace); } catch { return []; } })()
    : [];

  if (loading) {
    return (
      <div className="p-8">
        <div className="animate-pulse-subtle text-sm text-[var(--color-text-tertiary)]">Loading diagnosis...</div>
      </div>
    );
  }

  if (!diagnosis) {
    return (
      <div className="p-8">
        <h1 className="heading-editorial text-2xl mb-2">Diagnosis not found</h1>
        <Link to="/app/history" className="text-sm text-[var(--color-botanical)] hover:underline">Return to history</Link>
      </div>
    );
  }

  const isDevModel = diagnosis.model_provider?.toLowerCase().includes('development');
  const statusKey = diagnosis.status?.toLowerCase();

  // ============================================
  // NON_PLANT (NO PLANT DETECTED)
  // ============================================
  if (statusKey === 'no_plant' || statusKey === 'non_plant') {
    return (
      <div className="p-8 max-w-3xl animate-fade-in">
        <div className="mb-8">
          <p className="label-technical mb-1">Plant Vision Validation</p>
          <h1 className="heading-editorial text-3xl mb-2">{formatDiagnosisId(diagnosis.diagnosis_number)}</h1>
          <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{formatDateTime(diagnosis.created_at)}</p>
        </div>

        <hr className="divider mb-8" />

        <div className="surface p-6 mb-6 border-l-4 border-l-[var(--color-rust)]">
          <div className="flex items-start gap-4 mb-4">
            <div className="w-12 h-12 rounded-xl bg-[var(--color-rust)]/10 flex items-center justify-center shrink-0">
              <Search size={24} className="text-[var(--color-rust)]" />
            </div>
            <div>
              <div className="inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase tracking-wider bg-[var(--color-rust)]/15 text-[var(--color-rust)] mb-2">
                Validation Gate: Rejected
              </div>
              <h2 className="text-xl font-semibold mb-1">Non-Plant Image Detected</h2>
              <p className="text-sm text-[var(--color-text-secondary)]">
                PlantDoc could not identify a plant leaf in this image. Please upload a clear image of a plant leaf for diagnosis.
              </p>
            </div>
          </div>

          <div className="mt-4 pt-4 border-t border-[var(--color-border)] space-y-2.5 pl-2">
            <div className="text-xs text-[var(--color-text-tertiary)]">
              <span className="font-semibold text-[var(--color-text-secondary)]">Pipeline Stage:</span> Analysis terminated at Plant Vision Gate. Crop identification and disease classification were safely skipped.
            </div>
            {diagnosis.error_message && (
              <div className="text-xs text-[var(--color-text-tertiary)]">
                <span className="font-semibold text-[var(--color-text-secondary)]">Detection Feedback:</span> {diagnosis.error_message}
              </div>
            )}
            {diagnosis.plant_detection_confidence != null && (
              <div className="text-xs text-[var(--color-text-tertiary)] font-mono">
                <span className="font-semibold text-[var(--color-text-secondary)] font-sans">Plant Detection Confidence:</span> {(diagnosis.plant_detection_confidence * 100).toFixed(1)}% (Threshold: 45.0%)
              </div>
            )}
          </div>
        </div>

        {getArtifact('original') && (
          <div className="mb-6">
            <p className="text-xs font-semibold text-[var(--color-text-secondary)] uppercase tracking-wider mb-2">Uploaded Specimen</p>
            <div className="border border-[var(--color-border)] rounded-lg overflow-hidden bg-[var(--color-bg-secondary)]">
              <img
                src={getArtifactUrl(getArtifact('original')!.file_url)}
                alt="Uploaded non-plant specimen"
                className="w-full object-contain max-h-[400px]"
              />
            </div>
          </div>
        )}

        <div className="flex gap-4">
          <Link to="/app/diagnose" className="btn btn-primary">Upload a Plant Leaf</Link>
          <Link to="/app/dashboard" className="btn btn-secondary">Return to Dashboard</Link>
        </div>
      </div>
    );
  }

  // ============================================
  // UNKNOWN_PLANT / UNSUPPORTED PLANT
  // ============================================
  if (statusKey === 'unsupported_plant' || statusKey === 'unknown_plant' || statusKey === 'unknown') {
    return (
      <div className="p-8 max-w-3xl animate-fade-in">
        <div className="mb-8">
          <p className="label-technical mb-1">Plant Identification</p>
          <h1 className="heading-editorial text-3xl mb-2">{formatDiagnosisId(diagnosis.diagnosis_number)}</h1>
          <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{formatDateTime(diagnosis.created_at)}</p>
        </div>

        <hr className="divider mb-8" />

        {/* Plant identification */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full bg-[var(--color-botanical)]/10 flex items-center justify-center">
              <Leaf size={20} className="text-[var(--color-botanical)]" />
            </div>
            <div>
              <h2 className="text-2xl font-semibold">{diagnosis.plant_common_name || 'Unknown Plant'}</h2>
              {diagnosis.plant_scientific_name && (
                <p className="text-sm italic text-[var(--color-text-secondary)]">{diagnosis.plant_scientific_name}</p>
              )}
            </div>
          </div>
          <div className="flex flex-wrap gap-4 ml-[52px]">
            {diagnosis.plant_family && (
              <div>
                <p className="label-technical text-[10px] mb-0.5">Family</p>
                <p className="text-sm">{diagnosis.plant_family}</p>
              </div>
            )}
            {diagnosis.plant_id_confidence != null && (
              <div>
                <p className="label-technical text-[10px] mb-0.5">Confidence</p>
                <p className="text-sm font-mono">{formatConfidence(diagnosis.plant_id_confidence)}</p>
              </div>
            )}
            {diagnosis.subject_type && (
              <div>
                <p className="label-technical text-[10px] mb-0.5">Subject</p>
                <p className="text-sm capitalize">{diagnosis.subject_type}</p>
              </div>
            )}
          </div>
        </div>

        <div className="surface p-4 mb-8">
          <div className="flex items-start gap-2">
            <Info size={16} className="mt-0.5 flex-shrink-0 text-[var(--color-amber)]" />
            <p className="text-sm text-[var(--color-text-secondary)]">
              Disease diagnosis is not available for this plant species.
              The system supports disease analysis for specific crops only.
              This result shows general plant identification.
            </p>
          </div>
        </div>

        {getArtifact('original') && (
          <div className="border border-[var(--color-border)] rounded-lg overflow-hidden bg-[var(--color-bg-secondary)] mb-8">
            <img
              src={getArtifactUrl(getArtifact('original')!.file_url)}
              alt="Plant image"
              className="w-full object-contain max-h-[500px]"
            />
          </div>
        )}

        <div className="flex flex-wrap gap-3">
          <Link to={`/app/solutions/${diagnosis.id}`} className="btn btn-primary">
            Find Plant Care & Solutions →
          </Link>
          <Link to="/app/diagnose" className="btn btn-secondary">Analyze another image</Link>
          <Link to="/app/knowledge" className="btn btn-secondary">Knowledge Base</Link>
        </div>
      </div>
    );
  }

  // ============================================
  // INVALID_IMAGE (Quality check failure)
  // ============================================
  if (statusKey === 'invalid_image') {
    return (
      <div className="p-8 max-w-3xl animate-fade-in">
        <div className="mb-8">
          <p className="label-technical mb-1">Image Quality Issue</p>
          <h1 className="heading-editorial text-3xl mb-2">{formatDiagnosisId(diagnosis.diagnosis_number)}</h1>
          <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{formatDateTime(diagnosis.created_at)}</p>
        </div>
        <hr className="divider mb-8" />
        <div className="surface p-6 mb-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full bg-[var(--color-amber)]/10 flex items-center justify-center">
              <AlertTriangle size={20} className="text-[var(--color-amber)]" />
            </div>
            <div>
              <h2 className="text-lg font-semibold">Image Quality Unacceptable</h2>
              <p className="text-sm text-[var(--color-text-secondary)]">
                The image is too blurry, dark, or low-resolution for reliable automated botanical diagnosis.
              </p>
            </div>
          </div>
          {diagnosis.error_message && (
            <p className="text-sm text-[var(--color-text-secondary)] mt-3 pl-[52px]">{diagnosis.error_message}</p>
          )}
          <div className="mt-4 pl-[52px] text-xs text-[var(--color-text-secondary)] space-y-1">
            <p className="font-semibold text-[var(--color-text-primary)]">Tips for better diagnostic photos:</p>
            <p>&bull; Hold camera steady and tap to focus directly on the leaf lesion</p>
            <p>&bull; Photograph in bright, diffuse daylight (avoid harsh direct flash or deep shadows)</p>
            <p>&bull; Fill the frame with the leaf specimen, displaying clear vein and texture details</p>
          </div>
        </div>
        {getArtifact('original') && (
          <div className="border border-[var(--color-border)] rounded-lg overflow-hidden bg-[var(--color-bg-secondary)] mb-6">
            <img
              src={getArtifactUrl(getArtifact('original')!.file_url)}
              alt="Uploaded specimen"
              className="w-full object-contain max-h-[400px]"
            />
          </div>
        )}
        <Link to="/app/diagnose" className="btn btn-primary">Try another photo</Link>
      </div>
    );
  }

  // ============================================
  // MODEL_ERROR
  // ============================================
  if (statusKey === 'error' || statusKey === 'failed' || statusKey === 'model_error') {
    return (
      <div className="p-8 max-w-3xl animate-fade-in">
        <div className="mb-8">
          <p className="label-technical mb-1">Analysis Error</p>
          <h1 className="heading-editorial text-3xl mb-2">{formatDiagnosisId(diagnosis.diagnosis_number)}</h1>
          <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{formatDateTime(diagnosis.created_at)}</p>
        </div>
        <hr className="divider mb-8" />
        <div className="surface p-6 mb-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full bg-[var(--color-rust)]/10 flex items-center justify-center">
              <AlertTriangle size={20} className="text-[var(--color-rust)]" />
            </div>
            <div>
              <h2 className="text-lg font-semibold">Analysis Processing Error</h2>
              <p className="text-sm text-[var(--color-text-secondary)]">
                The computer-vision analysis engine encountered an error while processing this image.
              </p>
            </div>
          </div>
          {diagnosis.error_message && (
            <p className="text-sm text-[var(--color-rust)] mt-3 pl-[52px]">{diagnosis.error_message}</p>
          )}
        </div>
        <Link to="/app/diagnose" className="btn btn-primary">Try another image</Link>
      </div>
    );
  }

  // ============================================
  // UNCERTAIN / UNCONFIRMED DIAGNOSIS
  // ============================================
  if (statusKey === 'uncertain') {
    return (
      <div className="p-8 max-w-4xl animate-fade-in">
        <div className="mb-8">
          <p className="label-technical mb-1">Diagnostic Assessment</p>
          <div className="flex items-center gap-4 mb-3">
            <h1 className="heading-editorial text-3xl">
              {formatDiagnosisId(diagnosis.diagnosis_number)}
            </h1>
            <span className="px-2.5 py-0.5 text-[10px] font-mono bg-[var(--color-rust)]/10 text-[var(--color-rust)] rounded border border-[var(--color-rust)]/20 font-semibold">
              UNCONFIRMED
            </span>
            <span className="px-2 py-0.5 text-[10px] font-mono bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] rounded border border-[var(--color-botanical)]/20">
              {diagnosis.model_provider || 'OpenCV Vision Engine'}
            </span>
          </div>
          <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{formatDateTime(diagnosis.created_at)}</p>
        </div>

        <hr className="divider mb-8" />

        {/* Plant identification */}
        <div className="mb-6 surface p-4 rounded-lg border border-[var(--color-border)]">
          <p className="label-technical mb-2">Plant Subject</p>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-[var(--color-botanical)]/10 flex items-center justify-center">
                <Leaf size={18} className="text-[var(--color-botanical)]" />
              </div>
              <div>
                <p className="font-semibold text-lg">{diagnosis.plant_common_name || diagnosis.crop_name || 'Plant Detected'}</p>
                {diagnosis.plant_scientific_name && (
                  <p className="text-xs italic text-[var(--color-text-secondary)]">{diagnosis.plant_scientific_name}</p>
                )}
              </div>
            </div>
            {diagnosis.plant_id_confidence != null && (
              <div className="text-right">
                <span className="text-xs text-[var(--color-text-secondary)]">Plant Confidence: </span>
                <span className="font-mono text-sm font-semibold">{formatConfidence(diagnosis.plant_id_confidence)}</span>
              </div>
            )}
          </div>
        </div>

        {/* Prominent Warning Box */}
        <div className="surface p-6 mb-8 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg-secondary)]">
          <div className="flex items-start gap-3 mb-3">
            <AlertTriangle size={22} className="text-[var(--color-amber)] flex-shrink-0 mt-0.5" />
            <div>
              <h2 className="text-lg font-semibold text-[var(--color-text-primary)]">Diagnosis Unconfirmed</h2>
              <p className="text-sm text-[var(--color-text-secondary)] mt-1">
                PlantDoc detected a plant, but the computer-vision analysis could not identify a sufficiently distinctive disease pattern.
              </p>
            </div>
          </div>

          {/* Diagnostic Observations breakdown */}
          <div className="mt-4 p-4 rounded bg-[var(--color-bg-surface)] border border-[var(--color-border)] text-xs space-y-2">
            <p className="font-semibold text-sm text-[var(--color-text-primary)] mb-1">Diagnostic Observations</p>
            <div className="flex justify-between text-[var(--color-text-secondary)] py-1 border-b border-[var(--color-border)]/50">
              <span>Top Visual Analysis Result:</span>
              <span className="font-mono font-medium text-[var(--color-text-primary)]">{diagnosis.disease_name} ({formatConfidence(diagnosis.disease_confidence)})</span>
            </div>
            {diagnosis.second_prediction && (
              <div className="flex justify-between text-[var(--color-text-secondary)] py-1 border-b border-[var(--color-border)]/50">
                <span>Alternative Visual Match:</span>
                <span className="font-mono">{diagnosis.second_prediction} ({formatConfidence(diagnosis.second_confidence)})</span>
              </div>
            )}
            <div className="flex justify-between text-[var(--color-text-secondary)] py-1 border-b border-[var(--color-border)]/50">
              <span>Separation Margin:</span>
              <span className="font-mono font-medium text-[var(--color-text-primary)]">
                {formatSeparationMargin(diagnosis.confidence_gap, diagnosis.disease_confidence, diagnosis.second_confidence)}
              </span>
            </div>
            <div className="flex justify-between text-[var(--color-text-secondary)] pt-1">
              <span>Analysis Status:</span>
              <span className="font-semibold text-[var(--color-amber)]">Unconfirmed</span>
            </div>
          </div>

          {/* Why is this unconfirmed? */}
          <div className="mt-4 p-4 rounded bg-[var(--color-bg-surface)] border border-[var(--color-border)] text-xs">
            <p className="font-semibold text-sm text-[var(--color-text-primary)] mb-1.5">Why is this unconfirmed?</p>
            <p className="text-[var(--color-text-secondary)] leading-relaxed">
              {diagnosis.disease_name && diagnosis.second_prediction ? (
                <>The image contains visual characteristics associated with <strong>{diagnosis.disease_name}</strong>, but similar visual characteristics can also occur in <strong>{diagnosis.second_prediction}</strong> and other leaf conditions. The available computer-vision evidence is therefore insufficient for a reliable disease diagnosis.</>
              ) : (
                <>The visual characteristics of the leaf do not provide sufficient evidence to distinguish the leading disease patterns reliably. Because the evidence is not sufficiently distinctive, PlantDoc has marked the diagnosis as unconfirmed.</>
              )}
            </p>
          </div>

          {/* Treatment Safety Guidance */}
          <div className="mt-4 p-4 rounded bg-[var(--color-amber-light)]/20 border border-[var(--color-amber)]/30 text-xs flex items-start gap-2.5 text-[var(--color-text-primary)]">
            <AlertTriangle size={16} className="text-[var(--color-amber)] flex-shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong>Treatment Caution:</strong> Because this diagnosis is unconfirmed, verify the condition through physical inspection or an agricultural extension specialist before applying chemical treatment.
            </p>
          </div>
        </div>

        {/* Evidence Lab preview */}
        <div className="mb-8">
          <p className="label-technical mb-3">Visual Evidence & Heatmap</p>
          <div className="flex gap-2 mb-4 flex-wrap">
            {(['original', 'gradcam', 'gradcam_heatmap'] as ViewMode[]).map(mode => {
              const artifact = getArtifact(mode);
              if (!artifact && mode !== 'original') return null;
              const labels: Record<string, string> = {
                original: 'Original Specimen',
                gradcam: 'Visual Evidence Overlay',
                gradcam_heatmap: 'Evidence Heatmap',
              };
              return (
                <button
                  key={mode}
                  onClick={() => setViewMode(mode)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-md border transition-colors ${
                    viewMode === mode
                      ? 'bg-[var(--color-text-primary)] text-[var(--color-text-inverse)] border-[var(--color-text-primary)]'
                      : 'bg-[var(--color-bg-surface)] text-[var(--color-text-secondary)] border-[var(--color-border)] hover:border-[var(--color-border-strong)]'
                  }`}
                >
                  {labels[mode]}
                </button>
              );
            })}
          </div>

          {currentImage && (
            <div className="border border-[var(--color-border)] rounded-lg overflow-hidden bg-[var(--color-bg-secondary)]">
              <img
                src={getArtifactUrl(currentImage.file_url)}
                alt={`${viewMode} view`}
                className="w-full object-contain max-h-[480px]"
              />
            </div>
          )}

          <p className="mt-3 text-xs text-[var(--color-text-secondary)] flex items-center gap-1.5">
            <Info size={13} className="flex-shrink-0" />
            Highlighted regions represent areas with stronger color anomalies, edge gradients, and lesion-like visual characteristics identified by the computer-vision analysis.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <Link to="/app/diagnose" className="btn btn-primary">Try another image</Link>
          <Link to={`/app/solutions/${diagnosis.id}`} className="btn btn-secondary">
            Explore General Plant Care →
          </Link>
          <Link to="/app/knowledge" className="btn btn-secondary">Botanical Knowledge Base</Link>
        </div>
      </div>
    );
  }

  // ============================================
  // COMPLETED DIAGNOSIS (full pipeline)
  // ============================================
  return (
    <div className="p-8 max-w-4xl animate-fade-in">
      {/* Header */}
      <div className="mb-8">
        <p className="label-technical mb-1">Diagnosis</p>
        <div className="flex items-center gap-4 mb-3">
          <h1 className="heading-editorial text-3xl">
            {formatDiagnosisId(diagnosis.diagnosis_number)}
          </h1>
          {isDevModel ? (
            <span className="px-2 py-0.5 text-[10px] font-mono bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] rounded border border-[var(--color-botanical)]/20">
              OpenCV Vision Engine
            </span>
          ) : (
            <span className="px-2 py-0.5 text-[10px] font-mono bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] rounded border border-[var(--color-botanical)]/20">
              {diagnosis.model_provider || 'OpenCV Vision Engine'}
            </span>
          )}
          {diagnosis.confidence_level && (
            <span className={`px-2 py-0.5 text-[10px] font-mono rounded border ${
              diagnosis.confidence_level === 'HIGH'
                ? 'bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] border-[var(--color-botanical)]/20'
                : diagnosis.confidence_level === 'MEDIUM'
                ? 'bg-[var(--color-amber-light)] text-[var(--color-amber)] border-[var(--color-amber)]/20'
                : 'bg-[var(--color-rust)]/10 text-[var(--color-rust)] border-[var(--color-rust)]/20'
            }`}>
              {CONFIDENCE_LABELS[diagnosis.confidence_level] || diagnosis.confidence_level}
            </span>
          )}
        </div>
        <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{formatDateTime(diagnosis.created_at)}</p>
      </div>

      <hr className="divider mb-8" />

      {/* Plant Identification */}
      {diagnosis.plant_common_name && (
        <div className="mb-8">
          <p className="label-technical mb-3">Plant Subject</p>
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 rounded-full bg-[var(--color-botanical)]/10 flex items-center justify-center">
              <Leaf size={16} className="text-[var(--color-botanical)]" />
            </div>
            <div>
              <p className="font-semibold text-lg">{diagnosis.plant_common_name}</p>
              {diagnosis.plant_scientific_name && (
                <p className="text-xs italic text-[var(--color-text-secondary)]">{diagnosis.plant_scientific_name}</p>
              )}
            </div>
            {diagnosis.plant_id_confidence != null && (
              <span className="ml-auto text-xs font-mono text-[var(--color-text-tertiary)]">
                {formatConfidence(diagnosis.plant_id_confidence)}
              </span>
            )}
          </div>
          {(diagnosis.plant_family || diagnosis.subject_type) && (
            <div className="flex gap-4 ml-11 text-xs text-[var(--color-text-secondary)]">
              {diagnosis.plant_family && <span>Family: {diagnosis.plant_family}</span>}
              {diagnosis.subject_type && <span className="capitalize">Subject: {diagnosis.subject_type}</span>}
            </div>
          )}
        </div>
      )}

      <hr className="divider mb-8" />

      {/* Main finding */}
      <div className="mb-8">
        <p className="text-lg text-[var(--color-text-secondary)] mb-1">{diagnosis.crop_name}</p>
        <h2 className="heading-editorial text-4xl mb-4">{diagnosis.disease_name || 'Unknown'}</h2>
        <div className="flex flex-wrap gap-6">
          <div>
            <p className="label-technical text-[10px] mb-1">Analysis Confidence</p>
            <p className="font-mono text-xl font-semibold">{formatConfidence(diagnosis.disease_confidence)}</p>
          </div>
          <div>
            <p className="label-technical text-[10px] mb-1">Severity</p>
            <span className={`inline-block px-3 py-1 rounded text-sm font-medium ${severityClass(diagnosis.severity_category)}`}>
              {severityLabel(diagnosis.severity_category)}
            </span>
          </div>
          <div>
            <p className="label-technical text-[10px] mb-1">Affected Area</p>
            <p className="font-mono text-xl font-semibold">{formatPercentage(diagnosis.affected_area_percentage)}</p>
          </div>
          <div>
            <p className="label-technical text-[10px] mb-1">Inference</p>
            <p className="font-mono text-sm text-[var(--color-text-secondary)]">{diagnosis.inference_duration_ms}ms</p>
          </div>
        </div>
        {diagnosis.confidence_message && (
          <p className="mt-3 text-sm text-[var(--color-text-secondary)]">{diagnosis.confidence_message}</p>
        )}
      </div>

      {/* Diagnostic Observations */}
      <div className="surface p-4 mb-8 border border-[var(--color-border)] rounded-lg">
        <p className="label-technical text-[10px] mb-2 font-semibold">Diagnostic Observations</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs text-[var(--color-text-secondary)]">
          <div className="flex items-center gap-2">
            <div className="w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)]" />
            <span>Foliar visual characteristics detected for {diagnosis.crop_name || diagnosis.plant_common_name}</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)]" />
            <span>Affected visual area estimated at {formatPercentage(diagnosis.affected_area_percentage)}</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)]" />
            <span>Color space anomalies and hue variations analyzed</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)]" />
            <span>Canny edge borders and foliar texture patterns verified</span>
          </div>
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* Visual Evidence Lab */}
      <div className="mb-10">
        <div className="flex items-center justify-between mb-3">
          <p className="label-technical">Evidence Lab & Visual Layers</p>
          <span className="text-[11px] text-[var(--color-text-tertiary)] font-mono">
            Target Layer: backbone.features[18]
          </span>
        </div>

        <div className="flex gap-2 mb-4 flex-wrap">
          {(['original', 'segmentation', 'gradcam', 'gradcam_heatmap', 'plant_region', 'split_comparison'] as ViewMode[]).map(mode => {
            if (mode !== 'original' && mode !== 'split_comparison' && !getArtifact(mode)) return null;
            const labels: Record<string, string> = {
              original: 'Original Specimen',
              segmentation: 'Affected Region (Segmentation)',
              gradcam: 'Grad-CAM Attention Overlay',
              gradcam_heatmap: 'Attention Heatmap',
              plant_region: 'Plant Mask',
              split_comparison: 'Side-by-Side Dual View',
            };
            return (
              <button
                key={mode}
                onClick={() => setViewMode(mode)}
                className={`px-3 py-1.5 text-xs font-medium rounded-md border transition-colors ${
                  viewMode === mode
                    ? 'bg-[var(--color-text-primary)] text-[var(--color-text-inverse)] border-[var(--color-text-primary)]'
                    : 'bg-[var(--color-bg-surface)] text-[var(--color-text-secondary)] border-[var(--color-border)] hover:border-[var(--color-border-strong)]'
                }`}
              >
                {labels[mode]}
              </button>
            );
          })}
        </div>

        {viewMode === 'split_comparison' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 border border-[var(--color-border)] rounded-lg p-4 bg-[var(--color-bg-secondary)]/30">
            <div className="surface overflow-hidden">
              <div className="p-2.5 bg-[var(--color-bg-secondary)] border-b border-[var(--color-border)] flex items-center justify-between">
                <span className="font-semibold text-xs text-[var(--color-text-primary)]">Original Photographic Specimen</span>
                <span className="font-mono text-[10px] text-[var(--color-text-tertiary)]">Input Sensor</span>
              </div>
              <div className="h-72 bg-black/5 flex items-center justify-center overflow-hidden">
                {getArtifact('original') ? (
                  <img
                    src={getArtifactUrl(getArtifact('original')!.file_url)}
                    alt="Original Specimen"
                    className="w-full h-full object-contain"
                  />
                ) : (
                  <span className="text-xs text-[var(--color-text-tertiary)]">Original unavailable</span>
                )}
              </div>
            </div>

            <div className="surface overflow-hidden">
              <div className="p-2.5 bg-[var(--color-bg-secondary)] border-b border-[var(--color-border)] flex items-center justify-between">
                <span className="font-semibold text-xs text-[var(--color-text-primary)]">
                  {getArtifact('gradcam') ? 'Grad-CAM Attention Overlay' : 'Segmentation Mask'}
                </span>
                <span className="font-mono text-[10px] text-[var(--color-botanical)]">Attribution Map</span>
              </div>
              <div className="h-72 bg-black/5 flex items-center justify-center overflow-hidden">
                {getArtifact('gradcam') ? (
                  <img
                    src={getArtifactUrl(getArtifact('gradcam')!.file_url)}
                    alt="Grad-CAM Overlay"
                    className="w-full h-full object-contain"
                  />
                ) : getArtifact('segmentation') ? (
                  <img
                    src={getArtifactUrl(getArtifact('segmentation')!.file_url)}
                    alt="Segmentation"
                    className="w-full h-full object-contain"
                  />
                ) : (
                  <span className="text-xs text-[var(--color-text-tertiary)]">Artifact unavailable</span>
                )}
              </div>
            </div>
          </div>
        ) : (
          currentImage && (
            <div className="border border-[var(--color-border)] rounded-lg overflow-hidden bg-[var(--color-bg-secondary)]">
              <img
                src={getArtifactUrl(currentImage.file_url)}
                alt={`${viewMode} view`}
                className="w-full object-contain max-h-[500px]"
              />
            </div>
          )
        )}

        {viewMode === 'gradcam' && (
          <div className="mt-3 flex items-start gap-2 text-xs text-[var(--color-text-secondary)]">
            <Info size={14} className="mt-0.5 flex-shrink-0 text-[var(--color-botanical)]" />
            <p>Grad-CAM Attention Overlay: Computes rectified gradients from the final convolutional stage <code className="font-mono text-[11px]">backbone.features[18]</code>. Highlights convolutional receptive fields that weighted most heavily toward predicting <strong>{diagnosis.disease_name}</strong>.</p>
          </div>
        )}
        {viewMode === 'gradcam_heatmap' && (
          <div className="mt-3 flex items-start gap-2 text-xs text-[var(--color-text-secondary)]">
            <Info size={14} className="mt-0.5 flex-shrink-0 text-[var(--color-botanical)]" />
            <p>Attention Heatmap: Normalized grayscale activation spectrum representing convolutional gradient concentration. Red/warmer contours signify peak neural network discriminative focus.</p>
          </div>
        )}
        {viewMode === 'segmentation' && (
          <div className="mt-3 flex items-start gap-2 text-xs text-[var(--color-text-secondary)]">
            <Info size={14} className="mt-0.5 flex-shrink-0 text-[var(--color-botanical)]" />
            <p>Dual-Color Morphological Segmentation: Green overlay marks healthy foliar lamina; Red highlights necrotic/chlorotic lesion contours based on automated HSV color thresholding.</p>
          </div>
        )}

        {/* Scientific Distinction Callout */}
        <div className="surface p-4 mt-4 bg-[var(--color-bg-secondary)]/40 border border-[var(--color-border)] rounded-lg text-xs space-y-1.5">
          <div className="flex items-center gap-2 font-semibold text-[var(--color-text-primary)]">
            <Layers size={15} className="text-[var(--color-botanical)]" />
            <span>Scientific Distinction: Segmentation vs. Explainable AI (Grad-CAM)</span>
          </div>
          <p className="text-[var(--color-text-secondary)] leading-relaxed">
            <strong>Dual-Color Segmentation</strong> isolates biological leaf tissue from necrotic/chlorotic lesion contours using automated HSV color-space thresholding. Severity area percentage is derived strictly from this segmented lesion ratio.
          </p>
          <p className="text-[var(--color-text-secondary)] leading-relaxed">
            <strong>Grad-CAM (Gradient-Weighted Class Activation Mapping)</strong> extracts gradients from convolutional layer <code className="font-mono text-[11px] bg-black/5 px-1 py-0.5 rounded">backbone.features[18]</code> to visualize model spatial attention. Grad-CAM visualizes features that influenced the classification decision and is <em>never</em> used as a quantitative tissue lesion mask.
          </p>
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* Image Quality */}
      {qualityDimensions.length > 0 && (
        <>
          <div className="mb-8">
            <button
              onClick={() => setQualityOpen(!qualityOpen)}
              className="flex items-center gap-2 label-technical mb-3 cursor-pointer hover:text-[var(--color-text-primary)] transition-colors"
            >
              <Activity size={14} />
              Image Quality
              <span className="font-mono text-sm ml-2">
                {diagnosis.image_quality_score != null ? `${(diagnosis.image_quality_score * 100).toFixed(0)}%` : '—'}
              </span>
              {qualityOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            </button>

            {qualityOpen && (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 animate-fade-in">
                {qualityDimensions.map((dim) => (
                  <div key={dim.name} className="surface p-3">
                    <p className="text-xs text-[var(--color-text-tertiary)] mb-1">{dim.name}</p>
                    <div className="flex items-center gap-2">
                      <div className="flex-1 h-1.5 bg-[var(--color-bg-secondary)] rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all"
                          style={{
                            width: `${dim.score * 100}%`,
                            backgroundColor: dim.score >= 0.6
                              ? 'var(--color-botanical)'
                              : dim.score >= 0.4
                              ? 'var(--color-amber)'
                              : 'var(--color-rust)',
                          }}
                        />
                      </div>
                      <span className="text-xs font-mono w-8 text-right">{dim.label}</span>
                    </div>
                    {dim.detail && (
                      <p className="text-[10px] text-[var(--color-text-tertiary)] mt-1 font-mono">{dim.detail}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <hr className="divider mb-8" />
        </>
      )}

      {/* Knowledge Base */}
      {diagnosis.disease_info && (
        <>
          <div className="mb-10">
            <p className="label-technical mb-4">About the Condition</p>
            <div className="space-y-6">
              {diagnosis.disease_info.scientific_name && (
                <p className="text-sm italic text-[var(--color-text-secondary)]">{diagnosis.disease_info.scientific_name}</p>
              )}
              {diagnosis.disease_info.symptoms && (
                <div>
                  <h3 className="text-sm font-semibold mb-1.5">Symptoms</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{diagnosis.disease_info.symptoms}</p>
                </div>
              )}
              {diagnosis.disease_info.causes && (
                <div>
                  <h3 className="text-sm font-semibold mb-1.5">Causes</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{diagnosis.disease_info.causes}</p>
                </div>
              )}
              {diagnosis.disease_info.environmental_factors && (
                <div>
                  <h3 className="text-sm font-semibold mb-1.5">Environmental Factors</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{diagnosis.disease_info.environmental_factors}</p>
                </div>
              )}
            </div>
          </div>

          <hr className="divider mb-8" />

          <div className="mb-10">
            <p className="label-technical mb-4">Recommendations</p>
            <div className="space-y-6">
              {diagnosis.disease_info.prevention && (
                <div>
                  <h3 className="text-sm font-semibold mb-1.5">Prevention</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{diagnosis.disease_info.prevention}</p>
                </div>
              )}
              {diagnosis.disease_info.management && (
                <div>
                  <h3 className="text-sm font-semibold mb-1.5">Management</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{diagnosis.disease_info.management}</p>
                </div>
              )}
              {diagnosis.disease_info.treatment_info && (
                <div>
                  <h3 className="text-sm font-semibold mb-1.5">Treatment Information</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{diagnosis.disease_info.treatment_info}</p>
                </div>
              )}
              {diagnosis.disease_info.references && (
                <div className="pt-2">
                  <p className="label-technical text-[10px] mb-1">References</p>
                  <p className="text-xs text-[var(--color-text-tertiary)]">{diagnosis.disease_info.references}</p>
                </div>
              )}
            </div>
          </div>

          <hr className="divider mb-8" />
        </>
      )}

      {/* Ask PlantDoc */}
      <div className="mb-10">
        <button
          onClick={() => setAskOpen(!askOpen)}
          className="flex items-center gap-2 label-technical mb-4 cursor-pointer hover:text-[var(--color-text-primary)] transition-colors"
        >
          <HelpCircle size={14} />
          Ask PlantDoc
          {askOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </button>

        {askOpen && (
          <div className="animate-fade-in">
            {/* Suggestion chips */}
            {suggestions.length > 0 && !askResponse && (
              <div className="flex flex-wrap gap-2 mb-4">
                {suggestions.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => { setAskQuestion(s); askPlantDoc(s); }}
                    className="px-3 py-1.5 text-xs bg-[var(--color-bg-surface)] border border-[var(--color-border)] rounded-full hover:border-[var(--color-border-strong)] transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}

            {/* Input */}
            <div className="flex gap-2 mb-4">
              <input
                type="text"
                value={askQuestion}
                onChange={(e) => setAskQuestion(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') askPlantDoc(askQuestion); }}
                placeholder="Ask a question about this diagnosis..."
                className="flex-1"
              />
              <button
                onClick={() => askPlantDoc(askQuestion)}
                disabled={askLoading || !askQuestion.trim()}
                className="btn btn-primary btn-sm"
              >
                {askLoading ? '...' : <Send size={14} />}
              </button>
            </div>

            {/* Response */}
            {askResponse && (
              <div className="surface p-4">
                <div className="prose-sm text-sm text-[var(--color-text-secondary)] leading-relaxed whitespace-pre-wrap">
                  {askResponse.answer}
                </div>
                <p className="text-[10px] text-[var(--color-text-tertiary)] mt-3 font-mono">
                  Source: {askResponse.source}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      <hr className="divider mb-8" />

      {/* Diagnostic Trace */}
      {traceEvents.length > 0 && (
        <div className="mb-8">
          <button
            onClick={() => setTraceOpen(!traceOpen)}
            className="flex items-center gap-2 label-technical mb-3 cursor-pointer hover:text-[var(--color-text-primary)] transition-colors"
          >
            <Clock size={14} />
            Diagnostic Trace
            <span className="text-xs font-mono ml-2">{traceEvents.length} steps</span>
            {traceOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>

          {traceOpen && (
            <div className="space-y-1 animate-fade-in">
              {traceEvents.map((event, i) => (
                <div key={i} className="flex items-center gap-3 text-xs font-mono py-1">
                  <span className="text-[var(--color-text-tertiary)] w-16 text-right">{event.elapsed_ms}ms</span>
                  <div className="w-1.5 h-1.5 rounded-full bg-[var(--color-botanical)]" />
                  <span className="text-[var(--color-text-secondary)]">{event.event}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Solutions Discovery Section */}
      <div className="surface p-6 border border-[var(--color-botanical)]/40 rounded-lg bg-[var(--color-bg-surface)] mb-10">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="label-technical text-[10px] text-[var(--color-botanical)] font-bold">
              PLANTDOC SOLUTIONS
            </span>
            <h3 className="text-lg font-semibold mt-1">
              Find Instructional Videos & Extension Guides
            </h3>
            <p className="text-xs text-[var(--color-text-secondary)] mt-1 max-w-xl leading-relaxed">
              Automatically discover peer-reviewed university extension guides, video tutorials, and agronomic management practices matched specifically to {diagnosis.crop_name || diagnosis.plant_common_name} {diagnosis.disease_name ? `(${diagnosis.disease_name})` : ''}.
            </p>
          </div>
          <Link
            to={`/app/solutions/${diagnosis.id}`}
            className="btn btn-botanical btn-md flex items-center gap-2 whitespace-nowrap self-start sm:self-auto shadow-sm"
          >
            Help Me Find Solutions →
          </Link>
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* Actions */}
      <div className="flex flex-wrap items-center gap-3 mb-8">
        <Link to={`/app/solutions/${diagnosis.id}`} className="btn btn-primary btn-sm flex items-center gap-1.5">
          View Solutions & Videos
        </Link>
        <button onClick={() => reportsApi.download(diagnosis.id)} className="btn btn-secondary btn-sm">
          <Download size={14} />
          Download Report
        </button>
        {!feedbackSent && (
          <button onClick={() => setFeedbackOpen(!feedbackOpen)} className="btn btn-secondary btn-sm">
            <MessageSquare size={14} />
            Give Feedback
          </button>
        )}
        {feedbackSent && (
          <span className="flex items-center gap-1.5 text-xs text-[var(--color-botanical)]">
            <Check size={14} />
            Feedback submitted
          </span>
        )}
      </div>

      {/* Feedback form */}
      {feedbackOpen && (
        <div className="surface p-5 mb-8">
          <p className="text-sm font-medium mb-3">Was this diagnosis useful?</p>
          <div className="flex gap-2 mb-4">
            {(['correct', 'incorrect', 'unsure'] as const).map(r => (
              <button
                key={r}
                onClick={() => setFeedbackRating(r)}
                className={`px-4 py-2 text-sm rounded-md border transition-colors ${
                  feedbackRating === r
                    ? 'bg-[var(--color-text-primary)] text-[var(--color-text-inverse)] border-[var(--color-text-primary)]'
                    : 'bg-[var(--color-bg-surface)] border-[var(--color-border)] hover:border-[var(--color-border-strong)]'
                }`}
              >
                {r.charAt(0).toUpperCase() + r.slice(1)}
              </button>
            ))}
          </div>
          <textarea
            value={feedbackComment}
            onChange={(e) => setFeedbackComment(e.target.value)}
            placeholder="Optional comments..."
            rows={3}
            className="mb-3"
          />
          <button onClick={submitFeedback} disabled={!feedbackRating} className="btn btn-primary btn-sm">
            Submit feedback
          </button>
        </div>
      )}

      {/* Disclaimer */}
      <div className="flex items-start gap-2 text-xs text-[var(--color-text-tertiary)] mt-4 mb-8">
        <AlertTriangle size={14} className="mt-0.5 flex-shrink-0" />
        <p>
          This result is generated using computer-vision analysis and should be treated as preliminary guidance. It is not a substitute for professional agricultural diagnosis. Severity categories are project-defined thresholds and do not represent universal agricultural standards.
        </p>
      </div>

      {/* Engine info */}
      <div className="border-t border-[var(--color-border)] pt-4">
        <div className="flex flex-wrap gap-6 text-xs text-[var(--color-text-tertiary)]">
          <span>Engine: <span className="font-mono">{diagnosis.model_provider || 'OpenCV Computer Vision Engine'}</span></span>
          <span>Version: <span className="font-mono">{diagnosis.model_version || 'cv-1.2.0'}</span></span>
          {diagnosis.image_quality_score != null && (
            <span>Image quality: <span className="font-mono">{(diagnosis.image_quality_score * 100).toFixed(0)}%</span></span>
          )}
          {diagnosis.plant_id_method && (
            <span>ID method: <span className="font-mono">{diagnosis.plant_id_method}</span></span>
          )}
        </div>
      </div>
    </div>
  );
}
