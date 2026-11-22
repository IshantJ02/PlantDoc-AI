// PlantDoc AI — New Diagnosis Page

import { useState, useCallback, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, X, Camera, Check, Loader2, AlertCircle, ChevronDown } from 'lucide-react';
import { diagnosisApi, cropsApi } from '../lib/api';
import type { Crop } from '../types';

const ANALYSIS_STAGES = [
  'Checking image quality',
  'Detecting plant subject',
  'Extracting plant region',
  'Identifying plant species',
  'Checking disease support',
  'Classifying condition',
  'Analyzing severity',
  'Generating visual evidence',
  'Assessing confidence',
  'Preparing diagnosis',
];

export default function NewDiagnosis() {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [cropHint, setCropHint] = useState('');
  const [crops, setCrops] = useState<Crop[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [currentStage, setCurrentStage] = useState(0);
  const [error, setError] = useState('');

  useEffect(() => {
    cropsApi.list().then(setCrops).catch(() => {});
  }, []);

  const handleFile = useCallback((f: File) => {
    setFile(f);
    setError('');
    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target?.result as string);
    reader.readAsDataURL(f);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f && f.type.startsWith('image/')) handleFile(f);
  }, [handleFile]);

  const handleDragOver = (e: React.DragEvent) => e.preventDefault();

  const removeFile = () => {
    setFile(null);
    setPreview(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleAnalyze = async () => {
    if (!file) return;
    setAnalyzing(true);
    setError('');
    setCurrentStage(0);

    // Advance stages on a timer to show pipeline progress
    const interval = setInterval(() => {
      setCurrentStage(prev => Math.min(prev + 1, ANALYSIS_STAGES.length - 1));
    }, 350);

    try {
      const result = await diagnosisApi.analyze(file, cropHint || undefined);
      clearInterval(interval);
      setCurrentStage(ANALYSIS_STAGES.length);
      // Brief pause to show completion
      setTimeout(() => navigate(`/app/diagnosis/${result.id}`), 400);
    } catch (err: unknown) {
      clearInterval(interval);
      setAnalyzing(false);
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Analysis failed. Please try again.');
    }
  };

  return (
    <div className="p-8 max-w-5xl">
      <p className="label-technical mb-2">New Diagnosis</p>
      <h1 className="heading-editorial text-3xl mb-8">Diagnostic workspace</h1>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">
        {/* Left: Image Upload */}
        <div className="lg:col-span-3">
          {!preview ? (
            <div
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onClick={() => fileInputRef.current?.click()}
              className="border border-dashed border-[var(--color-border-strong)] rounded-lg p-12 text-center cursor-pointer hover:border-[var(--color-botanical)] hover:bg-[var(--color-botanical-light)]/30 transition-colors"
            >
              <Upload size={32} strokeWidth={1} className="mx-auto mb-4 text-[var(--color-text-tertiary)]" />
              <p className="text-sm font-medium text-[var(--color-text-primary)] mb-1">
                Drop a plant image here or click to browse
              </p>
              <p className="text-xs text-[var(--color-text-tertiary)]">
                Supports JPEG, PNG, WebP — up to 10MB
              </p>
              <div className="mt-4 flex items-center justify-center gap-4 text-xs text-[var(--color-text-tertiary)]">
                <span className="flex items-center gap-1"><Upload size={12} /> File</span>
                <span className="flex items-center gap-1"><Camera size={12} /> Camera</span>
              </div>
            </div>
          ) : (
            <div className="relative">
              <img
                src={preview}
                alt="Uploaded leaf"
                className="w-full rounded-lg border border-[var(--color-border)] object-contain max-h-[500px] bg-[var(--color-bg-secondary)]"
              />
              {!analyzing && (
                <button
                  onClick={removeFile}
                  className="absolute top-3 right-3 p-1.5 rounded-md bg-[var(--color-bg-surface)] border border-[var(--color-border)] hover:bg-[var(--color-bg-secondary)]"
                  aria-label="Remove image"
                >
                  <X size={16} />
                </button>
              )}
            </div>
          )}

          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
            className="hidden"
          />

          {error && (
            <div className="mt-4 p-3 flex items-start gap-2 text-sm text-[var(--color-rust)] bg-[var(--color-rust-light)] border border-[var(--color-rust)]/20 rounded-md">
              <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
              {error}
            </div>
          )}
        </div>

        {/* Right: Analysis controls */}
        <div className="lg:col-span-2">
          <div className="surface p-5 space-y-5">
            <div>
              <label className="block text-sm font-medium text-[var(--color-text-primary)] mb-1.5">
                Crop (optional)
              </label>
              <div className="relative">
                <select
                  value={cropHint}
                  onChange={(e) => setCropHint(e.target.value)}
                  disabled={analyzing}
                >
                  <option value="">Auto-detect</option>
                  {crops.map(c => (
                    <option key={c.id} value={c.name}>{c.name}</option>
                  ))}
                </select>
                <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--color-text-tertiary)] pointer-events-none" />
              </div>
              <p className="text-xs text-[var(--color-text-tertiary)] mt-1.5">
                Select if you know the crop species. Otherwise the model will identify it.
              </p>
            </div>

            <hr className="divider" />

            <button
              onClick={handleAnalyze}
              disabled={!file || analyzing}
              className="btn btn-botanical w-full"
            >
              {analyzing ? (
                <>
                  <Loader2 size={16} className="animate-spin" />
                  Analyzing...
                </>
              ) : (
                'Start Analysis'
              )}
            </button>

            {/* Analysis progress */}
            {analyzing && (
              <div className="space-y-2 pt-2">
                {ANALYSIS_STAGES.map((stage, i) => (
                  <div key={stage} className="flex items-center gap-3 text-sm">
                    {i < currentStage ? (
                      <Check size={14} className="text-[var(--color-botanical)]" />
                    ) : i === currentStage ? (
                      <Loader2 size={14} className="text-[var(--color-botanical)] animate-spin" />
                    ) : (
                      <div className="w-3.5 h-3.5 rounded-full border border-[var(--color-border)]" />
                    )}
                    <span className={i <= currentStage ? 'text-[var(--color-text-primary)]' : 'text-[var(--color-text-tertiary)]'}>
                      {stage}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {!analyzing && !file && (
              <div className="text-center py-4">
                <p className="text-xs text-[var(--color-text-tertiary)]">
                  Upload a clear image of a plant leaf for the best diagnostic results.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
