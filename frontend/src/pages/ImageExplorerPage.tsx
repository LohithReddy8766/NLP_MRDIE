import { useState, useRef } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Cpu,
  ExternalLink,
  FlaskConical,
  ImageIcon,
  Info,
  Loader2,
  Microscope,
  Plus,
  Search,
  Sparkles,
  Upload,
  X,
  Zap,
} from "lucide-react";
import { api } from "../services/api";

const MODALITIES = [
  {
    value: "chest_xray",
    label: "Chest X-ray",
    desc: "Zero-shot visual concept ranking over radiograph findings",
    badge: "clinical-cxr",
  },
  {
    value: "histopathology",
    label: "Histopathology",
    desc: "Feature similarity over histology cellular patterns",
    badge: "histology",
  },
  {
    value: "general_biomedical",
    label: "General Biomedical",
    desc: "Cross-modal similarity for CT, MRI, and microscopic images",
    badge: "general",
  },
];

const PRESET_MANUAL_CONCEPTS = [
  { label: "Pneumonia Opacity", query: "chest radiograph showing pulmonary opacity pneumonia" },
  { label: "Diabetic Cardiomyopathy", query: "diabetic cardiomyopathy cardiovascular heart complications" },
  { label: "Histology Tumor Infiltrate", query: "histopathology cellular pleomorphism tumor infiltrate" },
  { label: "Pulmonary Nodule", query: "computed tomography pulmonary nodule mass" },
  { label: "Microscopy Infiltration", query: "biomedical microscopy macrophage cellular structures" },
];

export default function ImageExplorerPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [modality, setModality] = useState("chest_xray");
  const [question, setQuestion] = useState("");
  const [analysis, setAnalysis] = useState<any>(null);
  const [concepts, setConcepts] = useState<string[]>([]);
  const [newConceptInput, setNewConceptInput] = useState("");
  const [searchMode, setSearchMode] = useState<"hybrid" | "semantic" | "bm25" | "tfidf" | "keyword">("hybrid");
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const onFile = (f: File | null) => {
    setFile(f);
    setAnalysis(null);
    setResults(null);
    setError(null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(f ? URL.createObjectURL(f) : null);
  };

  const runAnalyze = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeImage(file, modality, question || undefined);
      setAnalysis(res);
      const extracted = (res.candidate_concepts || [])
        .map((c: any) => c.concept)
        .filter(Boolean)
        .slice(0, 5);
      setConcepts(extracted);
    } catch (e: any) {
      setError(e.message || "Image analysis failed");
    } finally {
      setLoading(false);
    }
  };

  const runSearch = async (activeConcepts = concepts, mode = searchMode) => {
    const valid = activeConcepts.filter((c) => c.trim().length > 0);
    if (!valid.length) {
      setError("Please add at least one concept to search.");
      return;
    }
    setSearching(true);
    setError(null);
    try {
      const live = await api.literatureSearch({
        q: valid.join(" "),
        page: 1,
        page_size: 12,
        sort: "relevance",
      });
      if (live?.results?.length) {
        setResults(live);
      } else {
        const res = await api.imageSearch(valid, mode);
        setResults(res);
      }
    } catch (e: any) {
      setError(e.message || "Literature search failed");
    } finally {
      setSearching(false);
    }
  };

  const addConcept = (c: string) => {
    const trimmed = c.trim();
    if (!trimmed) return;
    if (!concepts.includes(trimmed)) {
      setConcepts([...concepts, trimmed]);
    }
    setNewConceptInput("");
  };

  const removeConcept = (index: number) => {
    const next = concepts.filter((_, i) => i !== index);
    setConcepts(next);
  };

  const applyPreset = (query: string) => {
    if (!concepts.includes(query)) {
      const next = [query, ...concepts];
      setConcepts(next);
      runSearch(next);
    } else {
      runSearch();
    }
  };

  const selectedModality = MODALITIES.find((m) => m.value === modality)!;

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <h2 className="page-title">Image-Based Research Explorer</h2>
          <span className="badge badge-teal">Multimodal Vision</span>
        </div>
        <p className="page-subtitle">
          Extract visual features from biomedical images, analyze cross-modal concept similarities, and retrieve literature via the hybrid search pipeline.
        </p>
      </div>

      {/* Research & Education Notice */}
      <div
        style={{
          background: "var(--surface)",
          border: "1px solid var(--border)",
          borderRadius: 10,
          padding: "0.75rem 1rem",
          display: "flex",
          alignItems: "flex-start",
          gap: "0.75rem",
          fontSize: "0.82rem",
          color: "var(--text-2)",
        }}
      >
        <Info size={17} style={{ flexShrink: 0, marginTop: 1, color: "var(--teal)" }} />
        <div>
          <strong>Exploratory Research &amp; Education:</strong> Output similarity scores reflect pretrained vision-language feature alignment for scientific discovery and multimodal literature retrieval.
        </div>
      </div>

      <div className="grid gap-6" style={{ gridTemplateColumns: "1fr 1.15fr" }}>
        {/* Left Column: Image Upload & Parameters */}
        <div className="card p-5 space-y-4">
          <h3 style={{ fontWeight: 700, fontSize: "0.95rem", color: "var(--navy)" }}>
            <span className="flex items-center gap-2">
              <Upload size={16} style={{ color: "var(--teal)" }} />
              Biomedical Image Input
            </span>
          </h3>

          {/* Drop zone */}
          <div
            style={{
              minHeight: 220,
              border: `2px dashed ${dragOver ? "var(--teal)" : preview ? "var(--border)" : "var(--border)"}`,
              borderRadius: 12,
              background: dragOver ? "var(--teal-pale)" : "var(--surface-2)",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              cursor: "pointer",
              transition: "all 0.2s",
              overflow: "hidden",
              position: "relative",
            }}
            onClick={() => !file && fileInputRef.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              onFile(e.dataTransfer.files?.[0] || null);
            }}
          >
            {preview ? (
              <>
                <img
                  src={preview}
                  alt="Upload preview"
                  style={{ maxHeight: 260, maxWidth: "100%", objectFit: "contain", padding: "0.5rem" }}
                />
                <button
                  onClick={(e) => { e.stopPropagation(); onFile(null); }}
                  style={{
                    position: "absolute",
                    top: 10,
                    right: 10,
                    background: "rgba(15, 23, 42, 0.75)",
                    color: "white",
                    border: "none",
                    borderRadius: "50%",
                    width: 28,
                    height: 28,
                    cursor: "pointer",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                  title="Remove image"
                >
                  <X size={14} />
                </button>
              </>
            ) : (
              <div style={{ textAlign: "center", padding: "1.5rem" }}>
                <ImageIcon size={38} style={{ color: "var(--text-3)", marginBottom: "0.625rem" }} />
                <div style={{ fontWeight: 600, color: "var(--text-2)", fontSize: "0.9rem" }}>
                  Drag &amp; drop scan or click to browse
                </div>
                <div style={{ fontSize: "0.78rem", color: "var(--text-3)", marginTop: "0.25rem" }}>
                  PNG, JPEG, WEBP · max 10 MB · min 16×16 px
                </div>
              </div>
            )}
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            style={{ display: "none" }}
            onChange={(e) => onFile(e.target.files?.[0] || null)}
          />
          {file && (
            <div style={{ fontSize: "0.8rem", color: "var(--text-2)", background: "var(--surface-2)", borderRadius: 6, padding: "0.5rem 0.75rem", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <span>📎 {file.name}</span>
              <span style={{ color: "var(--text-3)" }}>{(file.size / 1024 / 1024).toFixed(2)} MB</span>
            </div>
          )}

          {/* Modality selector */}
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", display: "block", marginBottom: "0.375rem" }}>
              Clinical Modality
            </label>
            <select
              className="input"
              value={modality}
              onChange={(e) => setModality(e.target.value)}
            >
              {MODALITIES.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
            {selectedModality && (
              <div style={{ fontSize: "0.75rem", color: "var(--text-3)", marginTop: "0.35rem" }}>
                {selectedModality.desc}
              </div>
            )}
          </div>

          {/* Research question */}
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", display: "block", marginBottom: "0.375rem" }}>
              Specific Clinical Focus / Question (optional)
            </label>
            <input
              className="input"
              placeholder="e.g. signs of viral pneumonia, cardiomegaly, microvascular damage"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && file && runAnalyze()}
            />
          </div>

          <button
            className="btn-primary"
            disabled={!file || loading}
            onClick={runAnalyze}
            style={{ width: "100%", justifyContent: "center", padding: "0.625rem" }}
          >
            {loading ? <Loader2 size={15} className="animate-spin" /> : <Zap size={15} />}
            {loading ? "Extracting Visual Features…" : "Analyze Image & Extract Concepts"}
          </button>
        </div>

        {/* Right Column: Concept Management & Manual Fallback */}
        <div className="space-y-4">
          {/* Concept Editor Card */}
          <div className="card p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Microscope size={16} style={{ color: "var(--teal)" }} />
                <h3 style={{ fontWeight: 700, fontSize: "0.95rem", color: "var(--navy)" }}>
                  Search Concepts &amp; Refinement
                </h3>
              </div>
              <span style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>
                {concepts.length} active {concepts.length === 1 ? "concept" : "concepts"}
              </span>
            </div>

            {/* Interactive Concept Chips */}
            <div>
              <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.5rem" }}>
                Active Concepts (editable before search):
              </div>
              {concepts.length === 0 ? (
                <div style={{ fontSize: "0.82rem", color: "var(--text-3)", fontStyle: "italic", padding: "0.75rem", background: "var(--surface-2)", borderRadius: 8 }}>
                  No concepts added yet. Analyze an image above or use the manual fallback below.
                </div>
              ) : (
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem" }}>
                  {concepts.map((c, i) => (
                    <span
                      key={i}
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 6,
                        background: "var(--surface-2)",
                        border: "1px solid var(--border)",
                        borderRadius: 6,
                        padding: "0.25rem 0.625rem",
                        fontSize: "0.8rem",
                        color: "var(--text-1)",
                      }}
                    >
                      <span>{c}</span>
                      <button
                        onClick={() => removeConcept(i)}
                        style={{ border: "none", background: "transparent", cursor: "pointer", padding: 0, color: "var(--text-3)", display: "flex" }}
                        title="Remove concept"
                      >
                        <X size={13} />
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Add Custom Concept Input */}
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <input
                className="input"
                style={{ flex: 1, fontSize: "0.85rem" }}
                placeholder="Add custom concept or keyword..."
                value={newConceptInput}
                onChange={(e) => setNewConceptInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && addConcept(newConceptInput)}
              />
              <button
                className="btn-secondary"
                disabled={!newConceptInput.trim()}
                onClick={() => addConcept(newConceptInput)}
                style={{ padding: "0.4rem 0.75rem", fontSize: "0.8rem", flexShrink: 0 }}
              >
                <Plus size={14} /> Add
              </button>
            </div>

            {/* Manual Concept Fallback Presets */}
            <div style={{ borderTop: "1px solid var(--border)", paddingTop: "0.75rem" }}>
              <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.375rem", display: "flex", alignItems: "center", gap: 5 }}>
                <Sparkles size={12} style={{ color: "var(--teal)" }} />
                Manual Concept Fallback (search without image):
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem" }}>
                {PRESET_MANUAL_CONCEPTS.map((p, idx) => (
                  <button
                    key={idx}
                    className="btn-ghost"
                    onClick={() => applyPreset(p.query)}
                    style={{ fontSize: "0.75rem", padding: "0.2rem 0.5rem", borderRadius: 9999, border: "1px solid var(--border)", background: "var(--surface-2)" }}
                  >
                    + {p.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Retrieval Mode Selector Row & Search Button */}
            <div style={{ borderTop: "1px solid var(--border)", paddingTop: "0.75rem" }} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                  Retrieval Pipeline:
                </span>
                <div
                  style={{
                    display: "flex",
                    background: "var(--surface-2)",
                    borderRadius: 6,
                    padding: "2px",
                    border: "1px solid var(--border)",
                  }}
                >
                  {(["hybrid", "semantic", "bm25", "tfidf", "keyword"] as const).map((m) => (
                    <button
                      key={m}
                      onClick={() => setSearchMode(m)}
                      style={{
                        padding: "0.2rem 0.5rem",
                        borderRadius: 4,
                        fontSize: "0.75rem",
                        fontWeight: 600,
                        border: "none",
                        cursor: "pointer",
                        background: searchMode === m ? "var(--teal)" : "transparent",
                        color: searchMode === m ? "white" : "var(--text-2)",
                        transition: "all 0.15s",
                        textTransform: "capitalize",
                      }}
                    >
                      {m}
                    </button>
                  ))}
                </div>
              </div>

              <button
                className="btn-primary"
                disabled={!concepts.length || searching}
                onClick={() => runSearch()}
                style={{ width: "100%", justifyContent: "center", padding: "0.625rem" }}
              >
                {searching ? <Loader2 size={15} className="animate-spin" /> : <Search size={15} />}
                {searching ? "Searching Related Literature…" : "Search Literature with Concepts"}
              </button>
            </div>
          </div>

          {/* Actual Model Output & Limitations Card */}
          {analysis && (
            <div className="card p-5 space-y-3 animate-in" style={{ fontSize: "0.82rem" }}>
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.88rem" }} className="flex items-center gap-1.5">
                  <Cpu size={14} style={{ color: "var(--teal)" }} />
                  Actual Model Outputs &amp; Embeddings
                </div>
                <span className="badge badge-teal">{analysis.model_status || "Vision Feature Extractor"}</span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                <div className="p-2 rounded border border-slate-200/80 bg-slate-50">
                  <span className="text-slate-400 block text-[10px] uppercase font-semibold">Embedding Dim</span>
                  <strong className="text-slate-800">{analysis.embedding_dim}D (Normalized)</strong>
                </div>
                <div className="p-2 rounded border border-slate-200/80 bg-slate-50">
                  <span className="text-slate-400 block text-[10px] uppercase font-semibold">Resolution</span>
                  <strong className="text-slate-800">
                    {analysis.preprocessing_stats?.width} × {analysis.preprocessing_stats?.height}
                  </strong>
                </div>
                <div className="p-2 rounded border border-slate-200/80 bg-slate-50">
                  <span className="text-slate-400 block text-[10px] uppercase font-semibold">Mean Intensity</span>
                  <strong className="text-slate-800">{analysis.preprocessing_stats?.mean_intensity}</strong>
                </div>
                <div className="p-2 rounded border border-slate-200/80 bg-slate-50">
                  <span className="text-slate-400 block text-[10px] uppercase font-semibold">Aspect Ratio</span>
                  <strong className="text-slate-800">{analysis.preprocessing_stats?.aspect_ratio}:1</strong>
                </div>
              </div>

              {/* Ranked Candidate Concepts with Similarity Bars */}
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.75rem", color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.375rem" }}>
                  Model-Ranked Prompt Similarities:
                </div>
                <div className="space-y-1.5">
                  {(analysis.candidate_concepts || []).map((c: any, i: number) => {
                    const pct = Math.round((c.similarity || 0) * 100);
                    return (
                      <div
                        key={i}
                        style={{
                          padding: "0.5rem 0.625rem",
                          borderRadius: 6,
                          background: c.is_custom ? "var(--teal-pale)" : "var(--surface-2)",
                          border: `1px solid ${c.is_custom ? "var(--teal)" : "var(--border)"}`,
                        }}
                      >
                        <div className="flex items-center justify-between gap-2 mb-1">
                          <span style={{ fontSize: "0.8rem", fontWeight: 600, color: "var(--text-1)" }}>
                            {c.concept} {c.is_custom && <span className="badge badge-teal text-[10px]">User Focus</span>}
                          </span>
                          <span className="font-mono text-xs font-bold" style={{ color: "var(--teal)" }}>
                            {pct}%
                          </span>
                        </div>
                        <div style={{ width: "100%", height: 5, background: "var(--border)", borderRadius: 3, overflow: "hidden" }}>
                          <div
                            style={{
                              width: `${Math.min(100, Math.max(5, pct))}%`,
                              height: "100%",
                              background: "var(--teal)",
                              borderRadius: 3,
                              transition: "width 0.3s ease",
                            }}
                          />
                        </div>
                        <div style={{ fontSize: "0.7rem", color: "var(--text-3)", marginTop: 3 }}>
                          {c.note}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Model Limitations List */}
              {analysis.limitations && (
                <div style={{ background: "#f8fafc", borderRadius: 8, padding: "0.625rem", border: "1px solid #e2e8f0" }}>
                  <div style={{ fontWeight: 600, fontSize: "0.75rem", color: "#475569", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 4 }} className="flex items-center gap-1">
                    <Info size={12} /> Model Limitations &amp; Clinical Disclaimers
                  </div>
                  <ul style={{ listStyleType: "disc", paddingLeft: "1.25rem", color: "#64748b", fontSize: "0.75rem", lineHeight: 1.5 }}>
                    {analysis.limitations.map((lim: string, idx: number) => (
                      <li key={idx}>{lim}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Error message */}
      {error && (
        <div style={{ background: "#fee2e2", border: "1px solid #fca5a5", borderRadius: 8, padding: "0.75rem 1rem", color: "#991b1b", fontSize: "0.85rem" }}>
          {error}
        </div>
      )}

      {/* Literature Results */}
      {results && (
        <div className="space-y-4 animate-in">
          <div className="flex items-center justify-between border-b border-slate-200 pb-2">
            <h3 style={{ fontWeight: 700, fontSize: "1rem", color: "var(--navy)" }}>
              Retrieved Scientific Papers ({results.total})
            </h3>
            <span className="badge badge-teal">Pipeline: {results.mode || searchMode}</span>
          </div>

          {results.results.length === 0 ? (
            <div className="card">
              <div className="empty-state">
                <FlaskConical size={36} />
                <p>No related papers found for these concepts in the local index.</p>
                <p style={{ fontSize: "0.8rem" }}>Try editing or adding concepts above, or switch retrieval mode to Semantic / Hybrid.</p>
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              {results.results.map((r: any) => (
                <article key={r.paper_id} className="paper-card animate-in">
                  <div className="flex items-start justify-between gap-3">
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <Link
                        to={`/papers/${r.paper_id}`}
                        style={{
                          fontWeight: 700,
                          fontSize: "0.95rem",
                          color: "var(--navy)",
                          textDecoration: "none",
                          display: "block",
                          lineHeight: 1.35,
                          marginBottom: "0.375rem",
                        }}
                      >
                        {r.title}
                      </Link>
                      <div
                        className="flex flex-wrap items-center gap-2"
                        style={{ fontSize: "0.78rem", color: "var(--text-3)", marginBottom: "0.5rem" }}
                      >
                        {(r.authors || []).slice(0, 3).join(", ")}
                        {(r.authors || []).length > 3 && " et al."}
                        {r.year && (
                          <>
                            <span>•</span>
                            <span>{r.year}</span>
                          </>
                        )}
                        {r.journal && (
                          <>
                            <span>•</span>
                            <span style={{ fontStyle: "italic" }}>{r.journal}</span>
                          </>
                        )}
                        {r.source && (
                          <>
                            <span>•</span>
                            <span className="badge badge-teal">{r.source}</span>
                          </>
                        )}
                      </div>
                      <p
                        style={{ fontSize: "0.84rem", color: "var(--text-2)", lineHeight: 1.55 }}
                        dangerouslySetInnerHTML={{ __html: r.highlighted_snippet || r.abstract_snippet }}
                      />
                    </div>
                    {r.score != null && (
                      <span className="badge badge-navy shrink-0 font-mono text-xs">
                        {r.score.toFixed(3)}
                      </span>
                    )}
                  </div>

                  <div
                    className="flex flex-wrap items-center gap-2"
                    style={{ marginTop: "0.75rem", paddingTop: "0.625rem", borderTop: "1px solid var(--border)" }}
                  >
                    <Link
                      to={`/papers/${r.paper_id}`}
                      className="btn-primary"
                      style={{ padding: "0.3rem 0.75rem", fontSize: "0.78rem" }}
                    >
                      <ArrowRight size={12} /> View Paper Analysis
                    </Link>
                    {r.doi && (
                      <a
                        className="btn-ghost"
                        style={{ fontSize: "0.78rem" }}
                        href={`https://doi.org/${r.doi}`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <ExternalLink size={12} /> DOI
                      </a>
                    )}
                    {r.pmid && (
                      <a
                        className="btn-ghost"
                        style={{ fontSize: "0.78rem" }}
                        href={`https://pubmed.ncbi.nlm.nih.gov/${r.pmid}/`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <ExternalLink size={12} /> PubMed
                      </a>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
