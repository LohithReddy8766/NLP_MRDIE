import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  BookMarked,
  BookOpen,
  Calendar,
  CheckCircle2,
  ExternalLink,
  FileText,
  Filter,
  Info,
  Loader2,
  Lock,
  RefreshCw,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "../services/api";

const SUGGESTIONS = [
  "Alzheimer's Disease",
  "Breast Cancer",
  "Diabetes Mellitus",
  "Parkinson's Disease",
  "Lung Cancer Detection",
  "CRISPR Gene Editing",
  "Artificial Intelligence in Medical Imaging",
];

const SOURCE_OPTIONS = [
  { id: "all", label: "All sources" },
  { id: "pubmed", label: "PubMed" },
  { id: "europe_pmc", label: "Europe PMC" },
  { id: "openalex", label: "OpenAlex" },
  { id: "semantic_scholar", label: "Semantic Scholar" },
];

function sourceLabel(name: string) {
  const map: Record<string, string> = {
    pubmed: "PubMed",
    europe_pmc: "Europe PMC",
    openalex: "OpenAlex",
    semantic_scholar: "Semantic Scholar",
  };
  return map[name] || name;
}

function PaperCard({
  r,
  onDetails,
  onSave,
}: {
  r: any;
  onDetails: (paper: any) => void;
  onSave: (paperId: string) => void;
}) {
  const readUrl = r.url || (r.doi ? `https://doi.org/${r.doi}` : r.pmid ? `https://pubmed.ncbi.nlm.nih.gov/${r.pmid}/` : null);
  const isFreeFullText = Boolean(r.has_free_full_text || r.availability_status === "free_full_text" || r.pmcid || (r.is_open_access && r.pdf_url));
  const fullTextUrl = r.full_text_url || (r.pmcid ? `https://europepmc.org/articles/${r.pmcid}` : (r.pdf_url || readUrl));

  return (
    <article className="paper-card animate-in">
      <div className="flex items-start justify-between gap-3">
        <div style={{ flex: 1, minWidth: 0 }}>
          <button
            onClick={() => onDetails(r)}
            style={{
              fontWeight: 700,
              fontSize: "1rem",
              color: "var(--navy)",
              textDecoration: "none",
              display: "block",
              lineHeight: 1.35,
              marginBottom: "0.375rem",
              background: "none",
              border: "none",
              padding: 0,
              textAlign: "left",
              cursor: "pointer",
            }}
          >
            {r.title}
          </button>
          <div className="flex flex-wrap items-center gap-2" style={{ fontSize: "0.78rem", color: "var(--text-3)", marginBottom: "0.625rem" }}>
            {(r.authors || []).slice(0, 3).join(", ")}
            {(r.authors || []).length > 3 && " et al."}
            {r.year && (
              <>
                <span style={{ color: "var(--border)" }}>•</span>
                <span className="flex items-center gap-1">
                  <Calendar size={11} /> {r.year}
                </span>
              </>
            )}
            {r.journal && (
              <>
                <span style={{ color: "var(--border)" }}>•</span>
                <span style={{ fontStyle: "italic" }}>{r.journal}</span>
              </>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-1.5" style={{ marginBottom: "0.5rem" }}>
            {(r.sources || [r.source]).filter(Boolean).map((s: string) => (
              <span key={s} className="badge badge-teal">{sourceLabel(s)}</span>
            ))}
            {/* Availability Indicator */}
            {isFreeFullText ? (
              <span className="badge badge-teal" style={{ background: "#ccfbf1", color: "#0f766e", fontWeight: 700, display: "inline-flex", alignItems: "center", gap: 3 }}>
                <CheckCircle2 size={11} /> Free Full Text Available
              </span>
            ) : (r.availability_status === "abstract_only" || r.abstract || r.abstract_snippet) ? (
              <span className="badge badge-navy" style={{ display: "inline-flex", alignItems: "center", gap: 3 }}>
                <Info size={11} /> Abstract Only
              </span>
            ) : r.availability_status === "restricted" ? (
              <span className="badge" style={{ background: "#fef3c7", color: "#92400e", display: "inline-flex", alignItems: "center", gap: 3 }}>
                <Lock size={11} /> Access Restricted
              </span>
            ) : (
              <span className="badge badge-navy">Availability Unverified</span>
            )}
            {typeof r.citation_count === "number" && r.citation_count > 0 && (
              <span className="badge badge-navy">{r.citation_count} citations</span>
            )}
          </div>
          {(r.highlighted_snippet || r.abstract_snippet) && (
            <p
              style={{
                fontSize: "0.85rem",
                color: "var(--text-2)",
                lineHeight: 1.6,
                display: "-webkit-box",
                WebkitLineClamp: 3,
                WebkitBoxOrient: "vertical",
                overflow: "hidden",
              }}
              dangerouslySetInnerHTML={{ __html: r.highlighted_snippet || r.abstract_snippet }}
            />
          )}
          <div style={{ marginTop: "0.5rem", fontSize: "0.75rem", color: "var(--text-3)" }}>
            {r.doi && <span>DOI: {r.doi} </span>}
            {r.pmid && <span>· PMID: {r.pmid} </span>}
            {r.pmcid && <span>· {r.pmcid}</span>}
          </div>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2" style={{ marginTop: "0.875rem", paddingTop: "0.75rem", borderTop: "1px solid var(--border)" }}>
        <button className="btn-primary" style={{ padding: "0.35rem 0.875rem", fontSize: "0.8rem" }} onClick={() => onDetails(r)}>
          <FileText size={13} /> View Paper Details
        </button>
        {isFreeFullText && fullTextUrl ? (
          <a
            className="btn-secondary"
            style={{ padding: "0.35rem 0.875rem", fontSize: "0.8rem", background: "linear-gradient(135deg, #0d9488 0%, #0a7c72 100%)", color: "#fff", border: "none" }}
            href={fullTextUrl}
            target="_blank"
            rel="noreferrer"
          >
            <ExternalLink size={13} /> Read Full Text
          </a>
        ) : (
          <span style={{ fontSize: "0.75rem", color: "var(--text-3)", fontStyle: "italic" }}>
            Full text is not currently available through the connected open-access sources.
          </span>
        )}
        {readUrl && !isFreeFullText && (
          <a className="btn-ghost" style={{ fontSize: "0.78rem" }} href={readUrl} target="_blank" rel="noreferrer">
            <ExternalLink size={12} /> Publisher Page
          </a>
        )}
        {r.paper_id && (
          <button className="btn-ghost" style={{ fontSize: "0.8rem", marginLeft: "auto" }} onClick={() => onSave(r.paper_id)}>
            <BookMarked size={13} /> Save to library
          </button>
        )}
      </div>
    </article>
  );
}

function DetailModal({
  detail,
  detailLoading,
  onClose,
  onSave,
}: {
  detail: any;
  detailLoading: boolean;
  onClose: () => void;
  onSave: (id: string) => void;
}) {
  const abstractText: string = detail.abstract || detail.abstract_snippet || "";
  const readUrl: string =
    detail.url ||
    (detail.doi ? `https://doi.org/${detail.doi}` : "") ||
    (detail.pmid ? `https://pubmed.ncbi.nlm.nih.gov/${detail.pmid}/` : "");
  const sources: string[] = Array.from(
    new Set(
      ((detail.sources as string[] | undefined) || [detail.source as string | undefined])
        .filter((s): s is string => typeof s === "string" && s.length > 0)
    )
  );

  const modalContent = (
    <div
      style={{
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: "rgba(15,23,42,0.6)",
        zIndex: 99999,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "1.5rem",
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: "#ffffff",
          border: "1px solid #e2e8f0",
          borderRadius: "0.75rem",
          boxShadow: "0 20px 60px rgba(0,0,0,0.3)",
          maxWidth: 760,
          width: "100%",
          maxHeight: "90vh",
          overflowY: "auto",
          padding: "1.5rem",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div style={{ display: "flex", alignItems: "flex-start", gap: "0.75rem", marginBottom: "0.75rem" }}>
          <h3
            style={{
              flex: 1,
              fontSize: "1.1rem",
              fontWeight: 800,
              color: "#0f1f3d",
              lineHeight: 1.35,
              margin: 0,
            }}
          >
            {detail.title || "Untitled paper"}
          </h3>
          <button
            onClick={onClose}
            style={{
              flexShrink: 0,
              background: "none",
              border: "none",
              cursor: "pointer",
              padding: "0.25rem",
              color: "#94a3b8",
              borderRadius: "0.375rem",
            }}
            aria-label="Close"
          >
            <X size={18} />
          </button>
        </div>

        {/* Loading indicator */}
        {detailLoading && (
          <p style={{ fontSize: "0.8rem", color: "#94a3b8", marginBottom: "0.5rem", display: "flex", alignItems: "center", gap: "0.4rem" }}>
            <Loader2 size={13} style={{ animation: "spin 0.75s linear infinite" }} />
            Loading full metadata…
          </p>
        )}

        {/* Authors / year / journal */}
        <p style={{ fontSize: "0.82rem", color: "#475569", margin: "0 0 0.75rem" }}>
          {((detail.authors as string[] | undefined) || []).slice(0, 6).join(", ")}
          {((detail.authors as string[] | undefined) || []).length > 6 && " et al."}
          {(detail.year || detail.publication_year) ? ` · ${detail.year || detail.publication_year}` : ""}
          {detail.journal ? ` · ${detail.journal}` : ""}
        </p>

        {/* Badges */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem", marginBottom: "0.875rem" }}>
          {sources.map((s) => (
            <span key={s} style={{ background: "#ccfbf1", color: "#0d9488", fontSize: "0.72rem", fontWeight: 600, padding: "0.2rem 0.6rem", borderRadius: 9999 }}>
              {sourceLabel(s)}
            </span>
          ))}
          {detail.is_open_access && (
            <span style={{ background: "#ede9fe", color: "#6366f1", fontSize: "0.72rem", fontWeight: 600, padding: "0.2rem 0.6rem", borderRadius: 9999 }}>Open access</span>
          )}
          {typeof detail.citation_count === "number" && detail.citation_count > 0 && (
            <span style={{ background: "#e2e8f0", color: "#475569", fontSize: "0.72rem", fontWeight: 600, padding: "0.2rem 0.6rem", borderRadius: 9999 }}>
              {detail.citation_count} citations
            </span>
          )}
          <span style={{ background: "#e2e8f0", color: "#475569", fontSize: "0.72rem", fontWeight: 600, padding: "0.2rem 0.6rem", borderRadius: 9999 }}>
            {detail.has_full_text ? "Full text" : "Abstract / metadata"}
          </span>
        </div>

        {/* Abstract */}
        {abstractText ? (
          <div
            style={{
              background: "#f8fafc",
              border: "1px solid #e2e8f0",
              borderRadius: 8,
              padding: "0.875rem 1rem",
              fontSize: "0.875rem",
              lineHeight: 1.75,
              marginBottom: "0.875rem",
              color: "#0f172a",
            }}
          >
            <div style={{ fontWeight: 700, fontSize: "0.68rem", color: "#94a3b8", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.5rem" }}>
              {detail.abstract ? "Abstract — not the full paper" : "Abstract preview"}
            </div>
            <div dangerouslySetInnerHTML={{ __html: abstractText }} />
          </div>
        ) : (
          <p style={{ fontSize: "0.85rem", color: "#94a3b8", marginBottom: "0.75rem" }}>
            No abstract available from this source.
          </p>
        )}

        {/* IDs */}
        <div style={{ fontSize: "0.78rem", color: "#475569", marginBottom: "0.875rem", lineHeight: 1.9 }}>
          {detail.doi && <div><strong>DOI:</strong> {detail.doi}</div>}
          {detail.pmid && <div><strong>PMID:</strong> {detail.pmid}</div>}
          {detail.pmcid && <div><strong>PMCID:</strong> {detail.pmcid}</div>}
        </div>

        {/* Actions */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", borderTop: "1px solid #e2e8f0", paddingTop: "0.875rem" }}>
          {readUrl && (
            <a
              href={readUrl}
              target="_blank"
              rel="noreferrer"
              style={{
                display: "inline-flex", alignItems: "center", gap: "0.375rem",
                padding: "0.45rem 1rem",
                background: "linear-gradient(135deg,#0d9488,#0a7c72)",
                color: "#fff", fontWeight: 600, fontSize: "0.85rem",
                borderRadius: "0.5rem", textDecoration: "none",
              }}
            >
              <ExternalLink size={13} /> Read Full Paper
            </a>
          )}
          {detail.doi && (
            <a
              href={`https://doi.org/${detail.doi}`}
              target="_blank"
              rel="noreferrer"
              style={{ display: "inline-flex", alignItems: "center", gap: "0.375rem", padding: "0.45rem 0.875rem", background: "#f1f5f9", color: "#475569", fontWeight: 500, fontSize: "0.8rem", borderRadius: "0.5rem", textDecoration: "none" }}
            >
              <ExternalLink size={12} /> DOI
            </a>
          )}
          {detail.pmid && (
            <a
              href={`https://pubmed.ncbi.nlm.nih.gov/${detail.pmid}/`}
              target="_blank"
              rel="noreferrer"
              style={{ display: "inline-flex", alignItems: "center", gap: "0.375rem", padding: "0.45rem 0.875rem", background: "#f1f5f9", color: "#475569", fontWeight: 500, fontSize: "0.8rem", borderRadius: "0.5rem", textDecoration: "none" }}
            >
              <ExternalLink size={12} /> PubMed
            </a>
          )}
          {detail.paper_id && (
            <Link
              to={`/papers/${detail.paper_id}`}
              style={{ display: "inline-flex", alignItems: "center", gap: "0.375rem", padding: "0.45rem 0.875rem", background: "#f1f5f9", color: "#0d9488", fontWeight: 500, fontSize: "0.8rem", borderRadius: "0.5rem", textDecoration: "none" }}
            >
              <BookOpen size={13} /> Open in explorer
            </Link>
          )}
          {detail.paper_id && (
            <button
              onClick={() => onSave(detail.paper_id as string)}
              style={{ display: "inline-flex", alignItems: "center", gap: "0.375rem", padding: "0.45rem 0.875rem", background: "#f1f5f9", color: "#475569", fontWeight: 500, fontSize: "0.8rem", borderRadius: "0.5rem", border: "none", cursor: "pointer" }}
            >
              <BookMarked size={13} /> Save to library
            </button>
          )}
        </div>
      </div>
    </div>
  );

  return createPortal(modalContent, document.body);
}

export default function SearchPage() {
  const [params] = useSearchParams();
  const [query, setQuery] = useState(params.get("q") || "");
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState<"relevance" | "newest" | "citations">("relevance");
  const [yearPreset, setYearPreset] = useState("all");
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [source, setSource] = useState("all");
  const [pubType, setPubType] = useState("");
  const [openAccess, setOpenAccess] = useState(false);
  const [fullTextAvailability, setFullTextAvailability] = useState("all");
  const [useLocalHybrid, setUseLocalHybrid] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<any>(null);
  const [detail, setDetail] = useState<any>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [analysis, setAnalysis] = useState<any>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const runSearch = async (q = query, p = 1, refresh = false) => {
    if (!q.trim()) return;
    setLoading(true);
    setError(null);
    setAnalysis(null);
    try {
      if (useLocalHybrid) {
        const res = await api.search({
          query: q,
          mode: "hybrid",
          page: p,
          page_size: 10,
          sort: sort === "newest" ? "date" : sort,
          filters: {
            scope: "corpus",
            year_from: yearFrom ? Number(yearFrom) : undefined,
            year_to: yearTo ? Number(yearTo) : undefined,
            publication_type: pubType || undefined,
            source: source !== "all" ? source : undefined,
            full_text_availability: fullTextAvailability !== "all" ? fullTextAvailability : undefined,
          },
        });
        setData(res);
      } else {
        const res = await api.literatureSearch({
          q,
          page: p,
          page_size: 10,
          sort,
          sources: source === "all" ? undefined : source,
          year_preset: yearPreset !== "all" && yearPreset !== "custom" ? yearPreset : undefined,
          year_from: yearPreset === "custom" && yearFrom ? Number(yearFrom) : undefined,
          year_to: yearPreset === "custom" && yearTo ? Number(yearTo) : undefined,
          publication_type: pubType || undefined,
          open_access: openAccess || undefined,
          full_text_availability: fullTextAvailability !== "all" ? fullTextAvailability : undefined,
          refresh: refresh || undefined,
        });
        setData(res);
      }
      setPage(p);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const q = params.get("q");
    if (q) {
      setQuery(q);
      runSearch(q, 1);
    }
    inputRef.current?.focus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const openDetails = async (paper: any) => {
    // Normalise card fields so the modal renders immediately with correct data
    const normalised = {
      ...paper,
      abstract: paper.abstract || paper.abstract_snippet || null,
      publication_year: paper.publication_year || paper.year,
    };
    setDetail(normalised);
    if (!paper?.paper_id) return;
    setDetailLoading(true);
    try {
      const full = await api.literaturePaper(paper.paper_id).catch(() => api.getPaper(paper.paper_id));
      // Merge: prefer longer abstract from the API response
      const mergedAbstract =
        (full?.abstract && full.abstract.length > (normalised.abstract || "").length)
          ? full.abstract
          : normalised.abstract;
      setDetail({ ...normalised, ...full, abstract: mergedAbstract });
    } catch {
      setDetail(normalised);
    } finally {
      setDetailLoading(false);
    }
  };

  const savePaper = async (paperId: string) => {
    await api.bookmark(paperId);
    setSaved(paperId);
  };

  const runAnalysis = async () => {
    if (!query.trim()) return;
    setAnalysisLoading(true);
    try {
      const ids = (data?.results || []).map((r: any) => r.paper_id).filter(Boolean);
      const res = await api.literatureAnalyze({ query, paper_ids: ids });
      setAnalysis(res);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setAnalysisLoading(false);
    }
  };

  const totalPages = data ? Math.ceil((data.total || 0) / (data.page_size || 10)) : 0;

  return (
    <div className="space-y-5 animate-in">
      <div>
        <h2 className="page-title">Literature Search</h2>
        <p className="page-subtitle">
          Live retrieval from PubMed, Europe PMC, OpenAlex, and Semantic Scholar. Local hybrid search remains available as an extra mode.
        </p>
      </div>

      <div className="card p-5 space-y-4">
        <div
          style={{
            display: "flex",
            gap: "0.5rem",
            background: "var(--surface-2)",
            border: "1.5px solid var(--border)",
            borderRadius: "0.75rem",
            padding: "0.5rem 0.75rem",
            alignItems: "center",
          }}
        >
          <Search size={18} style={{ color: "var(--text-3)", flexShrink: 0 }} />
          <input
            ref={inputRef}
            style={{ flex: 1, border: "none", background: "transparent", outline: "none", fontSize: "1rem", color: "var(--text-1)" }}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search any disease, drug, gene, method, or scientific topic…"
            onKeyDown={(e) => e.key === "Enter" && runSearch(query, 1)}
          />
          {query && (
            <button className="btn-ghost" style={{ padding: "0.25rem" }} onClick={() => { setQuery(""); setData(null); setAnalysis(null); }}>
              <X size={15} />
            </button>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-2" style={{ fontSize: "0.8rem", color: "var(--text-2)" }}>
            <input type="checkbox" checked={useLocalHybrid} onChange={(e) => setUseLocalHybrid(e.target.checked)} />
            Search local index only (BM25 / TF-IDF / semantic hybrid)
          </label>
          <button className="btn-primary" disabled={loading || !query.trim()} onClick={() => runSearch(query, 1)} style={{ marginLeft: "auto" }}>
            {loading ? <Loader2 size={14} className="animate-spin" /> : <Search size={14} />}
            {loading ? "Searching live databases…" : "Search"}
          </button>
          <button className="btn-secondary" disabled={loading || !query.trim()} onClick={() => runSearch(query, 1, true)}>
            <RefreshCw size={14} /> Refresh Results
          </button>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem" }}>
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => { setQuery(s); runSearch(s, 1); }}
              className="chip"
              style={{
                fontSize: "0.75rem",
                padding: "0.25rem 0.75rem",
                borderRadius: 9999,
                border: "1.5px solid var(--border)",
                background: "var(--surface-2)",
                color: "var(--text-2)",
                cursor: "pointer",
              }}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "minmax(220px, 260px) 1fr", gap: "1rem", alignItems: "start" }} className="search-grid">
        <aside className="card p-4 space-y-4" style={{ position: "sticky", top: "1rem" }}>
          <div className="flex items-center gap-2" style={{ fontWeight: 700, color: "var(--navy)" }}>
            <Filter size={15} /> Filters
          </div>
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", display: "block", marginBottom: 4 }}>Research source</label>
            <select className="input" value={source} onChange={(e) => setSource(e.target.value)}>
              {SOURCE_OPTIONS.map((s) => (
                <option key={s.id} value={s.id}>{s.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", display: "block", marginBottom: 4 }}>Publication year</label>
            <select className="input" value={yearPreset} onChange={(e) => setYearPreset(e.target.value)}>
              <option value="all">Any year</option>
              <option value="last_year">Last year</option>
              <option value="last_5_years">Last 5 years</option>
              <option value="last_10_years">Last 10 years</option>
              <option value="custom">Custom range</option>
            </select>
          </div>
          {yearPreset === "custom" && (
            <div className="flex gap-2">
              <input className="input" placeholder="From" value={yearFrom} onChange={(e) => setYearFrom(e.target.value)} />
              <input className="input" placeholder="To" value={yearTo} onChange={(e) => setYearTo(e.target.value)} />
            </div>
          )}
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", display: "block", marginBottom: 4 }}>Full-Text Availability</label>
            <select className="input" value={fullTextAvailability} onChange={(e) => setFullTextAvailability(e.target.value)}>
              <option value="all">All Papers (default)</option>
              <option value="free_full_text">Free Full Text Only</option>
              <option value="abstract_only">Abstract Available Only</option>
            </select>
          </div>
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", display: "block", marginBottom: 4 }}>Publication type</label>
            <select className="input" value={pubType} onChange={(e) => setPubType(e.target.value)}>
              <option value="">Any type</option>
              <option value="Journal Article">Journal Article</option>
              <option value="Review">Review</option>
              <option value="Clinical Trial">Clinical Trial</option>
              <option value="Meta-Analysis">Meta-Analysis</option>
            </select>
          </div>
          <label className="flex items-center gap-2" style={{ fontSize: "0.8rem" }}>
            <input type="checkbox" checked={openAccess} onChange={(e) => setOpenAccess(e.target.checked)} />
            Open-access papers only
          </label>
          <div>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", display: "block", marginBottom: 4 }}>Sort</label>
            <select className="input" value={sort} onChange={(e) => setSort(e.target.value as any)}>
              <option value="relevance">Relevance</option>
              <option value="newest">Newest</option>
              <option value="citations">Citation count</option>
            </select>
          </div>
          <button className="btn-secondary" style={{ width: "100%", justifyContent: "center" }} disabled={!query.trim() || loading} onClick={() => runSearch(query, 1)}>
            Apply filters
          </button>
        </aside>

        <section className="space-y-3">
          {error && (
            <div style={{ background: "#fee2e2", border: "1px solid #fca5a5", borderRadius: 8, padding: "0.75rem 1rem", color: "#991b1b", fontSize: "0.875rem" }}>
              {error}
            </div>
          )}
          {loading && (
            <div className="card p-6 flex items-center gap-3" style={{ color: "var(--text-2)" }}>
              <Loader2 className="animate-spin" size={18} /> Fetching live papers from academic databases…
            </div>
          )}
          {data && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2" style={{ fontSize: "0.85rem", color: "var(--text-2)" }}>
                <span>
                  <strong style={{ color: "var(--text-1)" }}>{(data.total || 0).toLocaleString()}</strong> papers
                  {data.live ? " retrieved live from the internet" : " in the local index"}
                </span>
                <span>Page {page}{totalPages ? ` of ${totalPages}` : ""}</span>
              </div>
              {data.source_status && (
                <div className="flex flex-wrap gap-2">
                  {data.source_status.map((s: any) => (
                    <span key={s.source} className={`badge ${s.ok ? "badge-teal" : "badge-red"}`}>
                      {sourceLabel(s.source)}: {s.ok ? `${s.count} returned` : "unavailable"}
                    </span>
                  ))}
                </div>
              )}
              {data.results?.length > 0 && (
                <button className="btn-secondary" onClick={runAnalysis} disabled={analysisLoading}>
                  {analysisLoading ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}
                  {analysisLoading ? "Analyzing retrieved papers…" : "AI literature analysis"}
                </button>
              )}
              {analysis && (
                <div className="card p-5 space-y-3">
                  <div className="badge badge-amber">AI-generated summary — not original paper content</div>
                  <p style={{ fontSize: "0.8rem", color: "var(--text-2)" }}>{analysis.disclaimer}</p>
                  {(analysis.themes || []).slice(0, 6).map((t: any) => (
                    <div key={t.theme} style={{ fontSize: "0.85rem" }}>
                      <strong>{t.theme}</strong> ({t.paper_count}) — {(t.citations || []).slice(0, 2).map((c: any) => (
                        <a key={c.paper_id} href={c.url} target="_blank" rel="noreferrer" style={{ color: "var(--teal)", marginLeft: 8 }}>{c.title}</a>
                      ))}
                    </div>
                  ))}
                  {(analysis.entities?.diseases || []).length > 0 && (
                    <div style={{ fontSize: "0.8rem" }}>Diseases: {analysis.entities.diseases.map((d: any) => d.name).join(", ")}</div>
                  )}
                  {(analysis.methodologies || []).length > 0 && (
                    <div style={{ fontSize: "0.8rem" }}>Methods: {analysis.methodologies.map((m: any) => m.method).join(", ")}</div>
                  )}
                </div>
              )}
              {data.results.length === 0 ? (
                <div className="card">
                  <div className="empty-state">
                    <Search size={36} />
                    <h3 style={{ fontWeight: 600, fontSize: "1rem" }}>No papers found</h3>
                    <p style={{ fontSize: "0.85rem" }}>Try another keyword, source, or year range. This search queried live academic APIs.</p>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  {data.results.map((r: any) => (
                    <PaperCard key={r.paper_id || r.doi || r.title} r={r} onDetails={openDetails} onSave={savePaper} />
                  ))}
                </div>
              )}
              {(totalPages > 1 || data.has_more) && (
                <div className="flex items-center justify-center gap-2" style={{ paddingTop: "1rem" }}>
                  <button className="btn-secondary" disabled={page <= 1} onClick={() => runSearch(query, page - 1)}>← Previous</button>
                  <span style={{ fontSize: "0.85rem", color: "var(--text-2)" }}>{page} / {totalPages || "?"}</span>
                  <button className="btn-secondary" disabled={page >= totalPages && !data.has_more} onClick={() => runSearch(query, page + 1)}>
                    Load More <ArrowRight size={14} />
                  </button>
                </div>
              )}
            </>
          )}
          {!data && !loading && (
            <div className="card">
              <div className="empty-state">
                <Search size={40} style={{ color: "var(--teal)" }} />
                <h3 style={{ fontWeight: 600, fontSize: "1.1rem", color: "var(--navy)" }}>Search the live research literature</h3>
                <p style={{ fontSize: "0.875rem", maxWidth: 420 }}>
                  Enter a biomedical or scientific keyword. Results come from PubMed, Europe PMC, OpenAlex, and Semantic Scholar — not from a canned local list.
                </p>
              </div>
            </div>
          )}
          {saved && <div style={{ fontSize: "0.8rem", color: "var(--teal)" }}>Saved to library.</div>}
        </section>
      </div>

      {detail && (
        <DetailModal
          detail={detail}
          detailLoading={detailLoading}
          onClose={() => setDetail(null)}
          onSave={savePaper}
        />
      )}
      <style>{`
        @media (max-width: 900px) {
          .search-grid { grid-template-columns: 1fr !important; }
        }
      `}</style>
    </div>
  );
}
