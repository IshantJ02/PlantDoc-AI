// PlantDoc AI — Knowledge Base Page

import { useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import { cropsApi, diseasesApi } from '../lib/api';
import type { Crop, Disease } from '../types';

export default function KnowledgeBase() {
  const [crops, setCrops] = useState<Crop[]>([]);
  const [diseases, setDiseases] = useState<Disease[]>([]);
  const [selectedCrop, setSelectedCrop] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<Disease[] | null>(null);
  const [selectedDisease, setSelectedDisease] = useState<Disease | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    cropsApi.list().then(setCrops).catch(() => {}).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedCrop) {
      diseasesApi.list(selectedCrop).then(setDiseases).catch(() => {});
    } else {
      diseasesApi.list().then(setDiseases).catch(() => {});
    }
    setSelectedDisease(null);
  }, [selectedCrop]);

  useEffect(() => {
    const timeout = setTimeout(() => {
      if (searchQuery.length >= 2) {
        diseasesApi.search(searchQuery).then(setSearchResults).catch(() => {});
      } else {
        setSearchResults(null);
      }
    }, 300);
    return () => clearTimeout(timeout);
  }, [searchQuery]);

  const displayDiseases = searchResults ?? diseases;

  return (
    <div className="p-8 max-w-5xl">
      <p className="label-technical mb-2">Knowledge Base</p>
      <h1 className="heading-editorial text-3xl mb-6">Disease reference</h1>

      {/* Search and filter */}
      <div className="flex flex-wrap gap-3 mb-6">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-tertiary)]" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search diseases, symptoms, crops..."
            className="!pl-9 text-sm"
          />
        </div>
        <select value={selectedCrop} onChange={(e) => setSelectedCrop(e.target.value)} className="!w-40 text-sm">
          <option value="">All crops</option>
          {crops.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Disease list */}
        <div className="space-y-1 max-h-[70vh] overflow-auto">
          {loading ? (
            <p className="text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">Loading...</p>
          ) : displayDiseases.length === 0 ? (
            <p className="text-sm text-[var(--color-text-tertiary)]">No diseases found.</p>
          ) : (
            displayDiseases.map(d => (
              <button
                key={d.id}
                onClick={() => setSelectedDisease(d)}
                className={`w-full text-left px-4 py-3 rounded-md transition-colors text-sm ${
                  selectedDisease?.id === d.id
                    ? 'bg-[var(--color-bg-secondary)] font-medium'
                    : 'hover:bg-[var(--color-bg-secondary)]/50'
                }`}
              >
                <p className="text-[var(--color-text-primary)]">{d.name}</p>
                <p className="text-xs text-[var(--color-text-tertiary)]">{d.crop_name}</p>
              </button>
            ))
          )}
        </div>

        {/* Disease detail */}
        <div className="lg:col-span-2">
          {!selectedDisease ? (
            <div className="surface p-8 text-center text-sm text-[var(--color-text-tertiary)]">
              Select a disease to view its profile
            </div>
          ) : (
            <div className="surface p-6 space-y-6 animate-fade-in">
              <div>
                <p className="text-xs text-[var(--color-text-tertiary)] mb-1">{selectedDisease.crop_name}</p>
                <h2 className="heading-editorial text-2xl mb-1">{selectedDisease.name}</h2>
                {selectedDisease.scientific_name && (
                  <p className="text-sm italic text-[var(--color-text-secondary)]">{selectedDisease.scientific_name}</p>
                )}
              </div>

              {selectedDisease.description && (
                <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{selectedDisease.description}</p>
              )}

              <hr className="divider" />

              {[
                { label: 'Symptoms', content: selectedDisease.symptoms },
                { label: 'Visual Symptoms', content: selectedDisease.visual_symptoms },
                { label: 'Causes', content: selectedDisease.causes },
                { label: 'Environmental Factors', content: selectedDisease.environmental_factors },
                { label: 'Prevention', content: selectedDisease.prevention },
                { label: 'Management', content: selectedDisease.management },
                { label: 'Treatment Information', content: selectedDisease.treatment_info },
              ].map(({ label, content }) => content ? (
                <div key={label}>
                  <h3 className="text-sm font-semibold mb-1.5">{label}</h3>
                  <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">{content}</p>
                </div>
              ) : null)}

              {selectedDisease.references && (
                <div className="pt-2 border-t border-[var(--color-border)]">
                  <p className="label-technical text-[10px] mb-1">References</p>
                  <p className="text-xs text-[var(--color-text-tertiary)]">{selectedDisease.references}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
