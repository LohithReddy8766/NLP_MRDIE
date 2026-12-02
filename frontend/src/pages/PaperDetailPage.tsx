import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  BarChart2,
  BookMarked,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronRight,
  ExternalLink,
  FileCheck,
  FileText,
  FlaskConical,
  Info,
  Lightbulb,
  Loader2,
  Microscope,
  RefreshCw,
  Sparkles,
  Tag,
  TrendingUp,
  User,
} from "lucide-react";
import { api } from "../services/api";

const SECTION_CONFIG: Record<string, { label: string; icon: any; color: string }> = {
  research_objective: { label: "1. Research Objective", icon: Lightbulb, color: "var(--teal)" },
  background: { label: "2. Background & Motivation", icon: BookOpen, color: "#6366f1" },
  methodology: { label: "3. Methodology & Architecture", icon: FlaskConical, color: "#0ea5e9" },
  dataset: { label: "4. Dataset & Experimental Setup", icon: FileText, color: "#8b5cf6" },
  results: { label: "5. Experimental Results & Numerical Findings", icon: TrendingUp, color: "#10b981" },
  discussion: { label: "6. Discussion & Interpretations", icon: Microscope, color: "#06b6d4" },
  limitations: { label: "7. Identified Limitations", icon: Info, color: "#f97316" },
  conclusion: { label: "8. Main Contributions & Conclusion", icon: CheckCircle2, color: "var(--teal)" },
  future_scope: { label: "9. Future Research Directions", icon: Sparkles, color: "#a855f7" },
};

function StructuredSection({
  secKey,
  content,
  detail,
}: {
  secKey: string;
  content: string;
  detail?: any;
}) {
  const cfg = SECTION_CONFIG[secKey] || {
    label: secKey.replace(/_/g, " ").toUpperCase(),
    icon: Microscope,
    color: "var(--teal)",
  };
  const Icon = cfg.icon;
  const isNotReported = content.toLowerCase().includes("not reported in the available paper text");

  // For limitations: split author_reported vs inferred_constraints
  const isLimitations = secKey === "limitations";
  const authorReported: string[] = detail?.author_reported || [];
  const inferredConstraints: string[] = detail?.inferred_constraints || [];

  // For future_scope: split author_proposed vs suggested_extensions
  const isFutureScope = secKey === "future_scope";
  const authorProposed: string[] = detail?.author_proposed || [];
  const suggestedExtensions: string[] = detail?.suggested_extensions || [];

  return (
    <div
      style={{
        borderLeft: `3px solid ${isNotReported ? "var(--border)" : cfg.color}`,
        paddingLeft: "1rem",
        marginBottom: "1.25rem",
      }}
    >
      <div className="flex items-center gap-2" style={{ marginBottom: "0.4rem" }}>
        <Icon size={16} style={{ color: isNotReported ? "var(--text-3)" : cfg.color }} />
        <h4
          style={{
            fontWeight: 700,
            fontSize: "0.85rem",
            textTransform: "uppercase",
            letterSpacing: "0.05em",
            color: isNotReported ? "var(--text-3)" : "var(--navy)",
          }}
        >
          {cfg.label}
        </h4>
      </div>

      <div
        style={{
          fontSize: "0.9rem",
          color: isNotReported ? "var(--text-3)" : "var(--text-1)",
          lineHeight: 1.7,
          fontStyle: isNotReported ? "italic" : "normal",
        }}
      >
        {content}
      </div>

      {/* Limitations: distinct sub-lists */}
      {isLimitations && (authorReported.length > 0 || inferredConstraints.length > 0) && (
        <div style={{ marginTop: "0.6rem" }}>
          {authorReported.length > 0 && (
            <div style={{ marginBottom: "0.4rem" }}>
              <div style={{ fontSize: "0.7rem", fontWeight: 700, color: "#f97316", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.25rem" }}>
                Author-Reported Limitations
              </div>
              <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
                {authorReported.map((item, i) => (
                  <li key={i} style={{ fontSize: "0.82rem", color: "var(--text-1)", lineHeight: 1.55, marginBottom: "0.2rem" }}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {inferredConstraints.length > 0 && (
            <div>
              <div style={{ fontSize: "0.7rem", fontWeight: 700, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.25rem" }}>
                Inferred Constraints
              </div>
              <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
                {inferredConstraints.map((item, i) => (
                  <li key={i} style={{ fontSize: "0.82rem", color: "var(--text-2)", lineHeight: 1.55, marginBottom: "0.2rem", fontStyle: "italic" }}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Future Scope: distinct sub-lists */}
      {isFutureScope && (authorProposed.length > 0 || suggestedExtensions.length > 0) && (
        <div style={{ marginTop: "0.6rem" }}>
          {authorProposed.length > 0 && (
            <div style={{ marginBottom: "0.4rem" }}>
              <div style={{ fontSize: "0.7rem", fontWeight: 700, color: "#a855f7", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.25rem" }}>
                Proposed by Authors
              </div>
              <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
                {authorProposed.map((item, i) => (
                  <li key={i} style={{ fontSize: "0.82rem", color: "var(--text-1)", lineHeight: 1.55, marginBottom: "0.2rem" }}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {suggestedExtensions.length > 0 && (
            <div>
              <div style={{ fontSize: "0.7rem", fontWeight: 700, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.25rem" }}>
                Suggested Extensions
              </div>
              <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
                {suggestedExtensions.map((item, i) => (
                  <li key={i} style={{ fontSize: "0.82rem", color: "var(--text-2)", lineHeight: 1.55, marginBottom: "0.2rem", fontStyle: "italic" }}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

const SUMMARY_STAGES = [
  "Retrieving full text from academic sources…",
  "Extracting and cleaning paper sections…",
  "Processing and chunking document sections…",
  "Synthesizing research findings and metrics…",
  "Preparing final hierarchical summary…",
];

export default function PaperDetailPage() {
  const { paperId } = useParams<{ paperId: string }>();
  const [paper, setPaper] = useState<any>(null);
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [currentStageIdx, setCurrentStageIdx] = useState(0);
  const [bookmarked, setBookmarked] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!paperId) return;
    setLoading(true);
    api
      .getPaper(paperId)
      .then((p) => {
        setPaper(p);
        // Automatically check if cached summary already exists
        api
          .getSummary(paperId)
          .then(setSummary)
          .catch(() => {});
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [paperId]);

  const runSummarize = async (force = false) => {
    if (!paperId) return;
    setSummaryLoading(true);
    setCurrentStageIdx(0);

    // Simulate animated stage stepper while backend processes
    const interval = setInterval(() => {
      setCurrentStageIdx((prev) => (prev < SUMMARY_STAGES.length - 1 ? prev + 1 : prev));
    }, 1200);

    try {
      const s = await api.summarize(paperId, force);
      setSummary(s);
    } catch (e: any) {
      setError(e.message);
    } finally {
      clearInterval(interval);
      setSummaryLoading(false);
    }
  };

  const bookmark = async () => {
    if (!paperId) return;
    await api.bookmark(paperId);
    setBookmarked(true);
  };

  if (loading) {
    return (
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          height: 300,
          gap: "0.75rem",
          color: "var(--text-3)",
        }}
      >
        <Loader2 size={22} style={{ animation: "spin 0.75s linear infinite" }} />
        Loading paper…
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ background: "#fee2e2", border: "1px solid #fca5a5", borderRadius: 10, padding: "1.25rem", color: "#991b1b" }}>
        {error}
      </div>
    );
  }

  if (!paper) return null;

  const entities = paper.entities || {};

  return (
    <div className="space-y-5 animate-in">
      {/* Breadcrumb */}
      <div className="flex items-center gap-1" style={{ fontSize: "0.8rem", color: "var(--text-3)" }}>
        <Link to="/search" style={{ color: "var(--teal)", textDecoration: "none" }}>Search</Link>
        <ChevronRight size={13} />
        <span>Paper Details</span>
      </div>

      {/* Header card */}
      <div className="card p-6">
        <h1
          style={{
            fontSize: "1.4rem",
            fontWeight: 800,
            color: "var(--navy)",
            lineHeight: 1.3,
            marginBottom: "0.875rem",
          }}
        >
          {paper.title}
        </h1>

        {/* Meta row */}
        <div className="flex flex-wrap gap-3" style={{ fontSize: "0.82rem", color: "var(--text-2)", marginBottom: "1rem" }}>
          {(paper.authors || []).length > 0 && (
            <span className="flex items-center gap-1">
              <User size={13} />
              {paper.authors.slice(0, 5).join(", ")}
              {paper.authors.length > 5 && " et al."}
            </span>
          )}
          {paper.publication_year && (
            <span className="flex items-center gap-1">
              <Calendar size={13} /> {paper.publication_year}
            </span>
          )}
          {paper.journal && (
            <span className="flex items-center gap-1">
              <BookOpen size={13} /> <em>{paper.journal}</em>
            </span>
          )}
        </div>

        {/* Badges row */}
        <div className="flex flex-wrap gap-2" style={{ marginBottom: "1.25rem" }}>
          {paper.source && <span className="badge badge-teal">{paper.source}</span>}
          {paper.publication_type && <span className="badge badge-navy">{paper.publication_type}</span>}
          {paper.has_full_text ? (
            <span className="badge badge-teal" style={{ background: "#ccfbf1", color: "#0f766e" }}>
              <FileCheck size={12} style={{ marginRight: 4 }} /> Full text indexed
            </span>
          ) : (
            <span className="badge badge-navy">Abstract metadata</span>
          )}
          {paper.is_open_access && <span className="badge badge-purple">Open access</span>}
          {paper.citation_count > 0 && (
            <span className="badge badge-navy">{paper.citation_count} citations</span>
          )}
        </div>

        {/* Abstract Preview */}
        {paper.abstract && (
          <div
            style={{
              background: "var(--surface-2)",
              borderRadius: 8,
              padding: "1rem",
              fontSize: "0.9rem",
              lineHeight: 1.75,
              color: "var(--text-1)",
              marginBottom: "1.25rem",
            }}
          >
            <div style={{ fontWeight: 700, fontSize: "0.75rem", color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.5rem" }}>
              Abstract
            </div>
            {paper.abstract}
          </div>
        )}

        {/* Action buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            className={`btn-${bookmarked ? "secondary" : "primary"}`}
            onClick={bookmark}
            disabled={bookmarked}
          >
            <BookMarked size={14} />
            {bookmarked ? "Saved" : "Save paper"}
          </button>

          {/* Full Research Summary Button */}
          <button
            className="btn-primary"
            style={{ background: "linear-gradient(135deg, var(--teal) 0%, #0d766e 100%)" }}
            onClick={() => runSummarize(false)}
            disabled={summaryLoading}
          >
            {summaryLoading ? (
              <Loader2 size={14} style={{ animation: "spin 0.75s linear infinite" }} />
            ) : (
              <Sparkles size={14} />
            )}
            {summaryLoading ? "Summarizing…" : summary ? "Summary Ready" : "Generate Full Research Summary"}
          </button>

          {summary && (
            <button
              className="btn-secondary"
              onClick={() => runSummarize(true)}
              disabled={summaryLoading}
              title="Re-run full-text extraction and update cached summary"
            >
              <RefreshCw size={13} />
              Regenerate Summary
            </button>
          )}

          {(paper.url || paper.doi) && (
            <a
              className="btn-secondary"
              href={paper.url || `https://doi.org/${paper.doi}`}
              target="_blank"
              rel="noreferrer"
            >
              <ExternalLink size={13} /> Read Full Paper
            </a>
          )}
          {paper.pdf_url && (
            <a className="btn-secondary" href={paper.pdf_url} target="_blank" rel="noreferrer">
              <ExternalLink size={13} /> Open-access PDF
            </a>
          )}
          {paper.doi && (
            <a className="btn-ghost" href={`https://doi.org/${paper.doi}`} target="_blank" rel="noreferrer">
              <ExternalLink size={13} /> DOI
            </a>
          )}
          {paper.pmid && (
            <a className="btn-ghost" href={`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`} target="_blank" rel="noreferrer">
              <ExternalLink size={13} /> PubMed
            </a>
          )}
        </div>

        {/* Live Progress Indicator during Summarization */}
        {summaryLoading && (
          <div
            className="animate-in"
            style={{
              marginTop: "1.25rem",
              background: "var(--surface-2)",
              border: "1px solid var(--border)",
              borderRadius: 8,
              padding: "1rem",
            }}
          >
            <div className="flex items-center justify-between" style={{ marginBottom: "0.5rem" }}>
              <span style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--navy)", display: "flex", alignItems: "center", gap: 6 }}>
                <Loader2 size={15} style={{ animation: "spin 0.75s linear infinite", color: "var(--teal)" }} />
                Hierarchical Summarization in Progress
              </span>
              <span style={{ fontSize: "0.75rem", color: "var(--text-3)", fontWeight: 600 }}>
                Stage {currentStageIdx + 1} of {SUMMARY_STAGES.length}
              </span>
            </div>
            {/* Progress Bar */}
            <div style={{ width: "100%", height: 6, background: "var(--border)", borderRadius: 9999, overflow: "hidden", marginBottom: "0.75rem" }}>
              <div
                style={{
                  width: `${((currentStageIdx + 1) / SUMMARY_STAGES.length) * 100}%`,
                  height: "100%",
                  background: "linear-gradient(90deg, var(--teal), #6366f1)",
                  transition: "width 0.4s ease",
                }}
              />
            </div>
            <div style={{ fontSize: "0.82rem", color: "var(--text-2)" }}>
              {SUMMARY_STAGES[currentStageIdx]}
            </div>
          </div>
        )}
      </div>

      <div className="grid gap-5" style={{ gridTemplateColumns: "2fr 1fr" }}>
        {/* Left: Summary + Analysis */}
        <div className="space-y-5">
          {/* Comprehensive Full Research Summary */}
          {summary && (
            <div className="card p-6 animate-in space-y-5">
              {/* Summary Header */}
              <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4" style={{ borderColor: "var(--border)" }}>
                <div>
                  <h3 style={{ fontWeight: 800, fontSize: "1.2rem", color: "var(--navy)", margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
                    <Sparkles size={18} style={{ color: "var(--teal)" }} />
                    Full Research Paper Summary
                  </h3>
                  <p style={{ fontSize: "0.8rem", color: "var(--text-3)", marginTop: 2 }}>
                    Hierarchical extraction grounded strictly in paper sections
                  </p>
                </div>
              </div>

              {/* Why This Paper Matters */}
              {summary.why_it_matters && (
                <div
                  style={{
                    background: "linear-gradient(135deg, rgba(13,148,136,0.08) 0%, rgba(99,102,241,0.08) 100%)",
                    border: "1.5px solid rgba(13,148,136,0.3)",
                    borderRadius: 10,
                    padding: "1rem 1.25rem",
                  }}
                >
                  <div
                    style={{
                      fontWeight: 800,
                      fontSize: "0.85rem",
                      color: "var(--teal)",
                      textTransform: "uppercase",
                      letterSpacing: "0.06em",
                      marginBottom: "0.35rem",
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <Lightbulb size={16} /> Why This Paper Matters
                  </div>
                  <p style={{ margin: 0, fontSize: "0.92rem", color: "var(--navy)", lineHeight: 1.65, fontWeight: 500 }}>
                    {summary.why_it_matters}
                  </p>
                </div>
              )}

              {/* Key Takeaways */}
              {(summary.key_takeaways || []).length > 0 && (
                <div
                  style={{
                    background: "var(--surface-2)",
                    border: "1px solid var(--border)",
                    borderRadius: 10,
                    padding: "1rem 1.25rem",
                  }}
                >
                  <div
                    style={{
                      fontWeight: 700,
                      fontSize: "0.85rem",
                      color: "var(--navy)",
                      textTransform: "uppercase",
                      letterSpacing: "0.06em",
                      marginBottom: "0.6rem",
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <CheckCircle2 size={16} style={{ color: "var(--teal)" }} /> Key Takeaways ({summary.key_takeaways.length})
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "1.2rem" }}>
                    {summary.key_takeaways.map((point: string, idx: number) => (
                      <li key={idx} style={{ fontSize: "0.88rem", color: "var(--text-1)", lineHeight: 1.6, marginBottom: "0.35rem" }}>
                        {point}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Numerical Findings Table/List */}
              {(summary.numerical_findings || []).length > 0 && (
                <div
                  style={{
                    background: "var(--surface)",
                    border: "1px solid var(--border)",
                    borderRadius: 10,
                    padding: "1rem 1.25rem",
                  }}
                >
                  <div
                    style={{
                      fontWeight: 700,
                      fontSize: "0.85rem",
                      color: "var(--navy)",
                      textTransform: "uppercase",
                      letterSpacing: "0.06em",
                      marginBottom: "0.6rem",
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <BarChart2 size={16} style={{ color: "#10b981" }} /> Quantitative Findings &amp; Metrics
                  </div>
                  <div className="grid gap-2" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))" }}>
                    {summary.numerical_findings.map((nf: any, idx: number) => (
                      <div
                        key={idx}
                        style={{
                          background: "var(--surface-2)",
                          border: "1px solid var(--border)",
                          borderRadius: 6,
                          padding: "0.5rem 0.75rem",
                          fontSize: "0.8rem",
                        }}
                      >
                        <span style={{ fontWeight: 700, color: "var(--teal)", display: "block", marginBottom: 2 }}>
                          {nf.metric}
                        </span>
                        <span style={{ color: "var(--text-2)", lineHeight: 1.4 }}>
                          {nf.context}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 10 Core Research Sections */}
              <div>
                <h4 style={{ fontWeight: 800, fontSize: "0.95rem", color: "var(--navy)", marginBottom: "1rem", letterSpacing: "0.02em" }}>
                  Comprehensive Structured Sections
                </h4>
                {summary.sections &&
                  Object.entries(summary.sections).map(([secKey, content]) => (
                    <StructuredSection
                      key={secKey}
                      secKey={secKey}
                      content={content as string}
                      detail={summary.sections_detailed?.[secKey]}
                    />
                  ))}
              </div>

              {/* Disclaimer */}
              <div style={{ borderTop: "1px solid var(--border)", paddingTop: "0.75rem", fontSize: "0.72rem", color: "var(--text-3)" }}>
                {summary.disclaimer}
              </div>
            </div>
          )}

          {/* Fallback to auto-analysis if summary hasn't been generated yet */}
          {!summary && paper.analysis && (
            <div className="card p-5">
              <h3 style={{ fontWeight: 700, fontSize: "1rem", marginBottom: "1.25rem", color: "var(--navy)" }}>
                Extracted Analysis Preview
              </h3>
              {paper.analysis.key_findings && (
                <div style={{ borderLeft: "3px solid var(--teal)", paddingLeft: "1rem", marginBottom: "1.25rem" }}>
                  <h4 style={{ fontWeight: 700, fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-3)", marginBottom: "0.5rem" }}>
                    Key Findings
                  </h4>
                  <div style={{ fontSize: "0.9rem", color: "var(--text-1)", lineHeight: 1.65 }}>
                    {paper.analysis.key_findings}
                  </div>
                </div>
              )}
              {paper.analysis.methodology && (
                <div style={{ borderLeft: "3px solid var(--teal)", paddingLeft: "1rem", marginBottom: "1.25rem" }}>
                  <h4 style={{ fontWeight: 700, fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-3)", marginBottom: "0.5rem" }}>
                    Methodology
                  </h4>
                  <div style={{ fontSize: "0.9rem", color: "var(--text-1)", lineHeight: 1.65 }}>
                    {paper.analysis.methodology}
                  </div>
                </div>
              )}
              {paper.analysis.limitations && (
                <div style={{ borderLeft: "3px solid var(--teal)", paddingLeft: "1rem", marginBottom: "1.25rem" }}>
                  <h4 style={{ fontWeight: 700, fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-3)", marginBottom: "0.5rem" }}>
                    Limitations
                  </h4>
                  <div style={{ fontSize: "0.9rem", color: "var(--text-1)", lineHeight: 1.65 }}>
                    {paper.analysis.limitations}
                  </div>
                </div>
              )}
              <div style={{ marginTop: "1rem" }}>
                <button className="btn-primary" onClick={() => runSummarize(false)}>
                  <Sparkles size={14} /> Generate Full Research Summary
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Right column: entities, keywords, similar */}
        <div className="space-y-4">
          {/* Entities */}
          {Object.keys(entities).length > 0 && (
            <div className="card p-4">
              <h4 style={{ fontWeight: 700, fontSize: "0.85rem", color: "var(--navy)", marginBottom: "0.75rem", display: "flex", alignItems: "center", gap: 6 }}>
                <Tag size={14} style={{ color: "var(--teal)" }} />
                Biomedical Entities
              </h4>
              {Object.entries(entities).map(([type, vals]) =>
                (vals as string[]).length > 0 ? (
                  <div key={type} style={{ marginBottom: "0.625rem" }}>
                    <div style={{ fontSize: "0.72rem", fontWeight: 600, color: "var(--text-3)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.3rem" }}>
                      {type}
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {(vals as string[]).slice(0, 8).map((v) => (
                        <span key={v} className="badge badge-teal">
                          {v}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : null
              )}
            </div>
          )}

          {/* Keywords */}
          {(paper.keywords || paper.mesh_terms || []).length > 0 && (
            <div className="card p-4">
              <h4 style={{ fontWeight: 700, fontSize: "0.85rem", color: "var(--navy)", marginBottom: "0.75rem" }}>
                Keywords &amp; MeSH
              </h4>
              <div className="flex flex-wrap gap-1">
                {[...(paper.keywords || []), ...(paper.mesh_terms || [])].slice(0, 16).map((k: string) => (
                  <span key={k} className="badge badge-navy">
                    {k}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Similar papers */}
          {(paper.similar_papers || []).length > 0 && (
            <div className="card p-4">
              <h4 style={{ fontWeight: 700, fontSize: "0.85rem", color: "var(--navy)", marginBottom: "0.75rem" }}>
                Similar Papers
              </h4>
              <div className="space-y-2">
                {(paper.similar_papers || []).slice(0, 6).map((s: any) => (
                  <Link
                    key={s.paper_id}
                    to={`/papers/${s.paper_id}`}
                    style={{
                      display: "block",
                      padding: "0.5rem",
                      borderRadius: 6,
                      background: "var(--surface-2)",
                      textDecoration: "none",
                      fontSize: "0.82rem",
                      color: "var(--teal)",
                      fontWeight: 500,
                      lineHeight: 1.35,
                      transition: "background 0.15s",
                    }}
                    onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = "var(--teal-pale)"; }}
                    onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = "var(--surface-2)"; }}
                  >
                    {s.title}
                    {s.year && (
                      <span style={{ color: "var(--text-3)", fontWeight: 400 }}> ({s.year})</span>
                    )}
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
