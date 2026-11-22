// PlantDoc AI — Model & Architecture Observatory

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Cpu, Layers, Database, ShieldAlert, Activity, CheckCircle2,
  Clock, BarChart2, RefreshCw
} from 'lucide-react';
import { adminApi } from '../../lib/api';
import type { ModelObservatoryResponse, PipelineComponentInfo } from '../../types';

export default function ModelObservatory() {
  const [data, setData] = useState<ModelObservatoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchObservatory = async () => {
    try {
      const res = await adminApi.modelObservatory();
      setData(res);
    } catch {
      // fallback
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchObservatory();
  }, []);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchObservatory();
  };

  if (loading) {
    return (
      <div className="p-8">
        <div className="animate-pulse-subtle text-sm text-[var(--color-text-tertiary)]">
          Loading Model Observatory telemetry...
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="p-8">
        <h1 className="heading-editorial text-2xl mb-2">Observatory Unavailable</h1>
        <p className="text-sm text-[var(--color-text-secondary)] mb-4">
          Unable to query model telemetry from the active provider.
        </p>
        <button onClick={handleRefresh} className="btn btn-secondary btn-sm">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <p className="label-technical mb-1">Architecture & Diagnostics</p>
          <div className="flex items-center gap-3">
            <h1 className="heading-editorial text-3xl">Model Observatory</h1>
            <span className={`px-2 py-0.5 text-[10px] font-mono rounded border ${
              data.is_production
                ? 'bg-[var(--color-botanical)]/10 text-[var(--color-botanical)] border-[var(--color-botanical)]/20'
                : 'bg-[var(--color-amber-light)] text-[var(--color-amber)] border-[var(--color-amber)]/20'
            }`}>
              {data.is_production ? 'PRODUCTION MODEL' : 'DEVELOPMENT RUNTIME'}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="btn btn-secondary btn-sm flex items-center gap-1.5"
          >
            <RefreshCw size={13} className={refreshing ? 'animate-spin' : ''} />
            Refresh
          </button>
          <Link to="/app/admin" className="btn btn-secondary btn-sm">
            Admin Overview
          </Link>
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* Top Metrics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <div className="flex items-center justify-between text-[var(--color-text-tertiary)] mb-2">
            <span className="label-technical text-[10px]">Active Provider</span>
            <Cpu size={15} />
          </div>
          <p className="font-semibold text-base truncate">{data.active_provider}</p>
          <p className="text-xs font-mono text-[var(--color-text-tertiary)] mt-1">v{data.provider_version}</p>
        </div>

        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <div className="flex items-center justify-between text-[var(--color-text-tertiary)] mb-2">
            <span className="label-technical text-[10px]">Average Latency</span>
            <Clock size={15} />
          </div>
          <p className="font-semibold text-2xl font-mono">{data.avg_inference_duration_ms} <span className="text-sm font-sans font-normal text-[var(--color-text-secondary)]">ms</span></p>
          <p className="text-xs text-[var(--color-text-tertiary)] mt-1">End-to-end inference</p>
        </div>

        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <div className="flex items-center justify-between text-[var(--color-text-tertiary)] mb-2">
            <span className="label-technical text-[10px]">Supported Matrix</span>
            <Layers size={15} />
          </div>
          <p className="font-semibold text-2xl font-mono">{data.crop_capabilities_count} <span className="text-sm font-sans font-normal text-[var(--color-text-secondary)]">crops</span></p>
          <p className="text-xs text-[var(--color-text-tertiary)] mt-1">{data.total_disease_classes} disease classes</p>
        </div>

        <div className="surface p-5 border border-[var(--color-border)] rounded-lg">
          <div className="flex items-center justify-between text-[var(--color-text-tertiary)] mb-2">
            <span className="label-technical text-[10px]">Input Tensor</span>
            <Activity size={15} />
          </div>
          <p className="font-semibold text-base font-mono">{data.input_resolution}</p>
          <p className="text-xs text-[var(--color-text-tertiary)] mt-1">Normalized RGB Channels</p>
        </div>
      </div>

      {/* Pipeline Architecture Grid */}
      <div className="mb-10">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="heading-editorial text-xl">Inspection Pipeline</h2>
            <p className="text-xs text-[var(--color-text-secondary)]">Operational state of vision sub-engines and inference gates</p>
          </div>
        </div>

        <div className="space-y-3">
          {data.pipeline_components.map((comp: PipelineComponentInfo, idx: number) => (
            <div
              key={comp.name}
              className="surface p-4 border border-[var(--color-border)] rounded-lg flex flex-col md:flex-row md:items-center justify-between gap-4 hover:border-[var(--color-border-strong)] transition-colors"
            >
              <div className="flex items-start gap-3">
                <span className="font-mono text-xs text-[var(--color-text-tertiary)] mt-0.5 w-6">
                  {(idx + 1).toString().padStart(2, '0')}
                </span>
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold text-sm">{comp.name}</h3>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-[var(--color-bg-secondary)] border border-[var(--color-border)] text-[var(--color-text-secondary)] font-mono">
                      {comp.type}
                    </span>
                  </div>
                  <p className="text-xs text-[var(--color-text-secondary)] mt-1 max-w-2xl leading-relaxed">
                    {comp.description}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-6 self-end md:self-center">
                <div className="text-right">
                  <p className="text-[10px] label-technical mb-0.5">Latency</p>
                  <p className="text-xs font-mono text-[var(--color-text-secondary)]">{comp.latency_estimate_ms}</p>
                </div>
                <div className="flex items-center gap-1.5 text-xs text-[var(--color-botanical)] font-medium">
                  <CheckCircle2 size={14} />
                  <span>{comp.status}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <hr className="divider mb-8" />

      {/* Dataset Disclosures */}
      <div className="mb-10">
        <div className="flex items-center gap-2 mb-4">
          <Database size={18} className="text-[var(--color-botanical)]" />
          <h2 className="heading-editorial text-xl">Dataset & Benchmark Disclosures</h2>
        </div>

        <div className="surface p-6 border border-[var(--color-border)] rounded-lg space-y-5">
          <div>
            <h3 className="font-semibold text-base mb-1">{data.dataset_info.name}</h3>
            <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed">
              {data.dataset_info.description}
            </p>
          </div>

          <div className="grid grid-cols-3 gap-4 border-y border-[var(--color-border)] py-4">
            <div>
              <p className="label-technical text-[10px] mb-0.5">Total Benchmark Images</p>
              <p className="font-mono text-lg font-semibold">{data.dataset_info.total_images.toLocaleString()}</p>
            </div>
            <div>
              <p className="label-technical text-[10px] mb-0.5">Annotated Classes</p>
              <p className="font-mono text-lg font-semibold">{data.dataset_info.total_classes}</p>
            </div>
            <div>
              <p className="label-technical text-[10px] mb-0.5">Botanical Species</p>
              <p className="font-mono text-lg font-semibold">{data.dataset_info.total_species}</p>
            </div>
          </div>

          <div>
            <p className="label-technical text-[10px] mb-1">Collection Environment</p>
            <p className="text-xs text-[var(--color-text-secondary)] leading-relaxed">
              {data.dataset_info.collection_environment}
            </p>
          </div>

          <div>
            <p className="label-technical text-[10px] mb-2 text-[var(--color-rust)] flex items-center gap-1">
              <ShieldAlert size={12} />
              Documented Limitations & Scope Bounds
            </p>
            <ul className="space-y-1.5 pl-4 list-disc text-xs text-[var(--color-text-secondary)]">
              {data.dataset_info.limitations.map((lim: string, i: number) => (
                <li key={i}>{lim}</li>
              ))}
            </ul>
          </div>

          <div className="pt-2">
            <p className="label-technical text-[10px] mb-1">Scientific Citation</p>
            <p className="text-[11px] font-mono text-[var(--color-text-tertiary)] bg-[var(--color-bg-secondary)] p-3 rounded border border-[var(--color-border)]">
              {data.dataset_info.citation}
            </p>
          </div>
        </div>
      </div>

      {/* Telemetry Status Distribution */}
      <div className="surface p-6 border border-[var(--color-border)] rounded-lg">
        <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
          <BarChart2 size={16} />
          Diagnosis Status Distribution (All Time)
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {Object.entries(data.status_distribution).map(([status, count]) => (
            <div key={status} className="p-3 bg-[var(--color-bg-secondary)] rounded border border-[var(--color-border)]">
              <p className="text-[10px] label-technical uppercase mb-1">{status.replace('_', ' ')}</p>
              <p className="text-xl font-semibold font-mono">{String(count)}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
