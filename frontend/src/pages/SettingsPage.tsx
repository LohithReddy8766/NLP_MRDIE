import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Cpu,
  Database,
  Download,
  Info,
  Loader2,
  RefreshCw,
  RotateCcw,
  Server,
} from "lucide-react";
import { api, getSessionId } from "../services/api";

const PRESET_QUERIES = [
  "diabetes cardiovascular complications microvascular",
  "glioblastoma immunotherapy checkpoint resistance",
  "alzheimer biomarkers amyloid tau fluid",
  "non-small cell lung cancer targeted therapy EGFR",
  "computed tomography pulmonary nodules deep learning",
];

export default function SettingsPage() {
  const [health, setHealth] = useState<any>(null);
  const [ingestQuery, setIngestQuery] = useState("diabetes cardiovascular complications");
  const [maxPapers, setMaxPapers] = useState(25);
  const [source, setSource] = useState<"pubmed" | "europe_pmc" | "all">("all");
  const [ingestStatus, setIngestStatus] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [rebuilding, setRebuilding] = useState(false);
  const [rebuildStatus, setRebuildStatus] = useState<any>(null);

  const checkHealth = () => {
    api.health()
      .then(setHealth)
      .catch(() => setHealth({ status: "offline", error: "Backend service unreachable" }));
  };

  useEffect(() => {
    checkHealth();
  }, []);

  const runIngest = async (query = ingestQuery) => {
    setLoading(true);
    setIngestStatus(null);
    try {
      const res = await api.ingest(query, maxPapers, source);
      setIngestStatus({
        type: "success",
        data: res,
        message: `Successfully ingested literature! Added ${res.ingest.added} new papers, updated ${res.ingest.updated}, and updated indexes (${res.index.papers_indexed} papers).`,
      });
      checkHealth();
    } catch (e: any) {
      setIngestStatus({
        type: "error",
        message: e.message || "Literature ingestion failed.",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleRebuild = async () => {
    setRebuilding(true);
    setRebuildStatus(null);
    try {
      const res = await api.rebuildIndex();
      setRebuildStatus({
        type: "success",
        message: `Indices rebuilt: ${res.index.papers_indexed} papers, ${res.index.chunks_indexed} chunks indexed in FAISS & BM25; ${res.knowledge_graph?.entities || 0} entities and ${res.knowledge_graph?.edges || 0} co-occurrence edges.`,
      });
    } catch (e: any) {
      setRebuildStatus({
        type: "error",
        message: e.message || "Failed to rebuild indices",
      });
    } finally {
      setRebuilding(false);
    }
  };

  const resetSession = () => {
    const newId = "session_" + Math.random().toString(36).substring(2, 12);
    localStorage.setItem("mdre_session_id", newId);
    window.location.reload();
  };

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <h2 className="page-title">System Settings & Data Ingestion</h2>
          <span className="badge badge-teal">Configuration</span>
        </div>
        <p className="page-subtitle">
          Manage literature corpus ingestion from NCBI PubMed, rebuild FAISS and BM25 search indices, and view backend environment status.
        </p>
      </div>

      {/* Backend & Environment Status Card */}
      <div className="card p-5 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Server style={{ width: "1.125rem", height: "1.125rem", color: "var(--teal)" }} />
            <h3 className="font-semibold text-slate-900 text-sm">System Diagnostics & Health</h3>
          </div>
          <button
            onClick={checkHealth}
            className="btn-secondary py-1 px-2.5 text-xs"
            title="Refresh Health"
          >
            <RefreshCw style={{ width: "0.75rem", height: "0.75rem" }} />
            Check Now
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
          <div className="p-3 rounded-lg border border-slate-200/80 bg-slate-50/60">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              API Status
            </div>
            <div className="flex items-center gap-1.5 mt-1">
              <span
                style={{
                  width: "0.5rem",
                  height: "0.5rem",
                  borderRadius: "50%",
                  background: health?.status === "ok" ? "#16a34a" : "#dc2626",
                }}
              />
              <span className="text-sm font-bold text-slate-800 uppercase">
                {health?.status || "Checking..."}
              </span>
            </div>
          </div>

          <div className="p-3 rounded-lg border border-slate-200/80 bg-slate-50/60">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Active Session
            </div>
            <div className="text-xs font-mono font-medium text-slate-800 truncate mt-1">
              {getSessionId()}
            </div>
          </div>

          <div className="p-3 rounded-lg border border-slate-200/80 bg-slate-50/60">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Storage Engine
            </div>
            <div className="flex items-center gap-1.5 mt-1 text-xs font-medium text-slate-800">
              <Database style={{ width: "0.875rem", height: "0.875rem", color: "#6366f1" }} />
              SQLite + FAISS Vector
            </div>
          </div>

          <div className="p-3 rounded-lg border border-slate-200/80 bg-slate-50/60">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Vision & NLP
            </div>
            <div className="flex items-center gap-1.5 mt-1 text-xs font-medium text-slate-800">
              <Cpu style={{ width: "0.875rem", height: "0.875rem", color: "#0d9488" }} />
              CLIP + MiniLM
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between pt-2 text-xs text-slate-500">
          <span>Session-isolated history and bookmarks are linked to your current session ID.</span>
          <button
            onClick={resetSession}
            className="text-slate-600 hover:text-rose-600 underline transition flex items-center gap-1"
          >
            <RotateCcw style={{ width: "0.75rem", height: "0.75rem" }} />
            Generate New Session ID
          </button>
        </div>
      </div>

      {/* Literature Ingestion Card */}
      <div className="card p-5 space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Download style={{ width: "1.125rem", height: "1.125rem", color: "#6366f1" }} />
          <div>
            <h3 className="font-semibold text-slate-900 text-sm">
              Live PubMed Literature Ingestion (E-Utilities)
            </h3>
            <p className="text-xs text-slate-500">
              Download real scientific articles from PubMed, parse structured abstracts, chunk text, and compute embeddings.
            </p>
          </div>
        </div>

        <div className="space-y-3">
          <div>
            <label
              htmlFor="ingest-query-input"
              className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
            >
              PubMed Search Query
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                id="ingest-query-input"
                className="input flex-1"
                placeholder="e.g. glioblastoma temozolomide resistance"
                value={ingestQuery}
                onChange={(e) => setIngestQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && runIngest()}
              />
              <div className="flex items-center gap-2">
                <select
                  aria-label="Select literature data source"
                  className="input w-44 py-1.5 text-sm"
                  value={source}
                  onChange={(e) => setSource(e.target.value as any)}
                >
                  <option value="all">PubMed + Europe PMC</option>
                  <option value="pubmed">NCBI PubMed</option>
                  <option value="europe_pmc">Europe PMC</option>
                </select>
                <select
                  aria-label="Select maximum papers to ingest"
                  className="input w-32 py-1.5 text-sm"
                  value={maxPapers}
                  onChange={(e) => setMaxPapers(Number(e.target.value))}
                >
                  <option value={10}>10 Papers</option>
                  <option value={25}>25 Papers</option>
                  <option value={50}>50 Papers</option>
                  <option value={100}>100 Papers</option>
                </select>
                <button
                  className="btn-primary py-2 px-4 text-xs shrink-0"
                  disabled={loading || !ingestQuery.trim()}
                  onClick={() => runIngest()}
                >
                  {loading ? (
                    <>
                      <Loader2 className="animate-spin" style={{ width: "0.875rem", height: "0.875rem" }} />
                      Ingesting...
                    </>
                  ) : (
                    <>
                      <Download style={{ width: "0.875rem", height: "0.875rem" }} />
                      Fetch & Index
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>

          {/* Preset Ingestion Queries */}
          <div>
            <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
              Preset Medical Domains:
            </div>
            <div className="flex flex-wrap gap-1.5">
              {PRESET_QUERIES.map((pq) => (
                <button
                  key={pq}
                  onClick={() => {
                    setIngestQuery(pq);
                    runIngest(pq);
                  }}
                  className="chip text-xs hover:border-teal-500 transition cursor-pointer"
                >
                  {pq}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Ingestion Status Banner */}
        {ingestStatus && (
          <div
            className={`p-3.5 rounded-lg border text-xs animate-in flex items-start gap-2.5 ${
              ingestStatus.type === "success"
                ? "bg-teal-50/70 border-teal-200 text-teal-800"
                : "bg-rose-50 border-rose-200 text-rose-800"
            }`}
          >
            {ingestStatus.type === "success" ? (
              <CheckCircle2 style={{ width: "1rem", height: "1rem", color: "#0d9488", flexShrink: 0, marginTop: "0.125rem" }} />
            ) : (
              <AlertCircle style={{ width: "1rem", height: "1rem", color: "#e11d48", flexShrink: 0, marginTop: "0.125rem" }} />
            )}
            <div>
              <div className="font-semibold">{ingestStatus.message}</div>
              {ingestStatus.data?.ingest?.duplicates > 0 && (
                <div className="mt-1 text-teal-700">
                  {ingestStatus.data.ingest.duplicates} duplicate articles were skipped via title and DOI deduplication.
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Index & Knowledge Graph Maintenance */}
      <div className="card p-5 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <RefreshCw style={{ width: "1.125rem", height: "1.125rem", color: "var(--teal)" }} />
            <div>
              <h3 className="font-semibold text-slate-900 text-sm">
                Index & Knowledge Graph Maintenance
              </h3>
              <p className="text-xs text-slate-500">
                Recompute dense FAISS embeddings, BM25 inverted indices, and entity co-occurrence edges from stored papers.
              </p>
            </div>
          </div>
          <button
            onClick={handleRebuild}
            disabled={rebuilding}
            className="btn-secondary py-1.5 px-3 text-xs"
          >
            {rebuilding ? (
              <>
                <Loader2 className="animate-spin" style={{ width: "0.75rem", height: "0.75rem" }} />
                Rebuilding...
              </>
            ) : (
              <>
                <RefreshCw style={{ width: "0.75rem", height: "0.75rem" }} />
                Rebuild Indices
              </>
            )}
          </button>
        </div>

        {rebuildStatus && (
          <div
            className={`p-3 rounded-lg border text-xs animate-in ${
              rebuildStatus.type === "success"
                ? "bg-slate-50 border-slate-200 text-slate-800"
                : "bg-rose-50 border-rose-200 text-rose-800"
            }`}
          >
            {rebuildStatus.message}
          </div>
        )}

        <div className="text-xs text-slate-500 space-y-1">
          <div>• <strong>BM25 + TF-IDF:</strong> Inverted vocabulary indices for exact terminology retrieval.</div>
          <div>• <strong>FAISS Index:</strong> L2-normalized inner product indexing for dense semantic vectors.</div>
          <div>• <strong>Graph Builder:</strong> Co-occurrence edges between named biomedical entities.</div>
        </div>
      </div>

      {/* Disclaimer */}
      <div
        className="card p-4 text-xs text-slate-600 flex items-start gap-3"
        style={{ background: "#f8fafc" }}
      >
        <Info style={{ width: "1.125rem", height: "1.125rem", color: "#64748b", flexShrink: 0, marginTop: "0.125rem" }} />
        <div>
          <strong>Academic & Educational Notice:</strong> This platform is designed solely for scientific literature exploration,
          computational research, and educational analysis. It does not provide medical diagnoses, treatment recommendations,
          or clinical decision-making support.
        </div>
      </div>
    </div>
  );
}
