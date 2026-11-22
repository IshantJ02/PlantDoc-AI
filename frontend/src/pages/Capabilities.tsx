// PlantDoc AI — System Capabilities & Scope

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2, XCircle, Info,
  ChevronDown, ChevronUp, Search, ArrowRight,
} from 'lucide-react';
import { capabilitiesApi } from '../lib/api';
import type { SystemCapabilities } from '../types';

export default function Capabilities() {
  const [capabilities, setCapabilities] = useState<SystemCapabilities | null>(null);
  const [loading, setLoading] = useState(true);
  const [expandedCrop, setExpandedCrop] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    capabilitiesApi.get()
      .then(setCapabilities)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8">
        <div className="animate-pulse-subtle text-sm text-[var(--color-text-tertiary)]">
          Loading system capabilities...
        </div>
      </div>
    );
  }

  if (!capabilities) {
    return (
      <div className="p-8">
        <h1 className="heading-editorial text-2xl mb-2">Capabilities Unavailable</h1>
        <p className="text-sm text-[var(--color-text-secondary)]">Unable to load capabilities matrix.</p>
      </div>
    );
  }

  const filteredCrops = capabilities.supported_crops.filter(c =>
    c.crop_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.diseases.some(d => d.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  return (
    <div className="p-8 max-w-5xl animate-fade-in">
      {/* Header */}
      <div className="mb-8">
        <p className="label-technical mb-1">Diagnostic Boundaries</p>
        <h1 className="heading-editorial text-3xl mb-2">System Capabilities</h1>
        <p className="text-sm text-[var(--color-text-secondary)] max-w-2xl leading-relaxed">
          PlantDoc AI operates with strict boundaries. Below is a complete disclosure of supported species, pathological scope, and automated vision safeguards.
        </p>
      </div>

      <hr className="divider mb-8" />

      {/* Scope Matrix Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <p className="label-technical text-[10px] mb-1">Active Diagnostic Crops</p>
          <p className="text-2xl font-bold font-mono text-[var(--color-text-primary)]">
            {capabilities.total_supported_crops}
          </p>
          <p className="text-xs text-[var(--color-text-tertiary)] mt-1">Full pathology & severity</p>
        </div>

        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <p className="label-technical text-[10px] mb-1">Classifiable Pathologies</p>
          <p className="text-2xl font-bold font-mono text-[var(--color-text-primary)]">
            {capabilities.total_diseases}
          </p>
          <p className="text-xs text-[var(--color-text-tertiary)] mt-1">Across 7 supported crops</p>
        </div>

        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <p className="label-technical text-[10px] mb-1">General Plant Taxonomy</p>
          <p className="text-2xl font-bold font-mono text-[var(--color-botanical)]">
            Active
          </p>
          <p className="text-xs text-[var(--color-text-tertiary)] mt-1">20+ extended flora profiles</p>
        </div>
      </div>

      {/* Tiers of Support Disclosure */}
      <div className="mb-10">
        <h2 className="heading-editorial text-xl mb-4">Input Handling Policy</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-surface)]">
            <div className="flex items-center gap-2 mb-2 text-[var(--color-rust)]">
              <XCircle size={16} />
              <h3 className="font-semibold text-sm">Non-Plant Images</h3>
            </div>
            <p className="text-xs text-[var(--color-text-secondary)] leading-relaxed">
              Filtered by <strong>PlantVisionGate</strong>. The pipeline halts immediately with a clear rejection reason. No disease classification is attempted.
            </p>
          </div>

          <div className="p-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-surface)]">
            <div className="flex items-center gap-2 mb-2 text-[var(--color-amber)]">
              <Info size={16} />
              <h3 className="font-semibold text-sm">Unsupported Plants</h3>
            </div>
            <p className="text-xs text-[var(--color-text-secondary)] leading-relaxed">
              Identified by botanical taxonomy. The system presents species/family metadata and explicitly notes that disease models are unavailable.
            </p>
          </div>

          <div className="p-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-surface)]">
            <div className="flex items-center gap-2 mb-2 text-[var(--color-botanical)]">
              <CheckCircle2 size={16} />
              <h3 className="font-semibold text-sm">Supported Crops</h3>
            </div>
            <p className="text-xs text-[var(--color-text-secondary)] leading-relaxed">
              Full diagnostic run: disease classification, severity scoring, segmentation mask, Grad-CAM heatmap, and grounded management recommendations.
            </p>
          </div>
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* Supported Crops & Diseases Directory */}
      <div className="mb-10">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="heading-editorial text-xl">Supported Crop Matrix</h2>
            <p className="text-xs text-[var(--color-text-secondary)]">Search and inspect available disease classifications</p>
          </div>
          <div className="relative w-full sm:w-64">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-tertiary)]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search crop or disease..."
              className="w-full pl-9 text-xs"
            />
          </div>
        </div>

        <div className="space-y-3">
          {filteredCrops.map((crop) => {
            const isExpanded = expandedCrop === crop.crop_name;
            return (
              <div
                key={crop.crop_name}
                className="surface border border-[var(--color-border)] rounded-lg overflow-hidden transition-colors"
              >
                <button
                  onClick={() => setExpandedCrop(isExpanded ? null : crop.crop_name)}
                  className="w-full p-4 flex items-center justify-between hover:bg-[var(--color-bg-secondary)] text-left transition-colors cursor-pointer"
                >
                  <div className="flex items-center gap-3">
                    <span className="w-2.5 h-2.5 rounded-full bg-[var(--color-botanical)]" />
                    <div>
                      <h3 className="font-semibold text-sm">{crop.crop_name}</h3>
                      <p className="text-xs text-[var(--color-text-tertiary)] font-mono">{crop.disease_count} conditions supported</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-[var(--color-text-secondary)]">
                    <span>{isExpanded ? 'Hide classes' : 'View classes'}</span>
                    {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                  </div>
                </button>

                {isExpanded && (
                  <div className="px-4 pb-4 pt-2 border-t border-[var(--color-border)] bg-[var(--color-bg-secondary)]/50 animate-fade-in">
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
                      {crop.diseases.map((d) => (
                        <div
                          key={d}
                          className="px-3 py-2 text-xs bg-[var(--color-bg-surface)] border border-[var(--color-border)] rounded text-[var(--color-text-primary)] flex items-center gap-2"
                        >
                          <span className={`w-1.5 h-1.5 rounded-full ${d.toLowerCase().includes('healthy') ? 'bg-[var(--color-botanical)]' : 'bg-[var(--color-amber)]'}`} />
                          <span className="truncate">{d}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* CTA */}
      <div className="surface p-6 border border-[var(--color-border)] rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="font-semibold text-base mb-1">Ready to run a diagnosis?</h3>
          <p className="text-xs text-[var(--color-text-secondary)]">Upload a leaf image or photo from your garden or field.</p>
        </div>
        <Link to="/app/diagnose" className="btn btn-primary btn-sm flex items-center gap-1.5 self-start sm:self-auto">
          Open Diagnostic Workspace
          <ArrowRight size={14} />
        </Link>
      </div>
    </div>
  );
}
