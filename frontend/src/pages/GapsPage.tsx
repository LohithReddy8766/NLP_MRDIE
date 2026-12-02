import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  GitFork,
  HelpCircle,
  Lightbulb,
  Loader2,
  MessageSquareQuote,
  Search,
  Sparkles,
  Tag,
  TrendingDown,
} from "lucide-react";
import { api } from "../services/api";

const PRESET_TOPICS = [
  "Cardiovascular complications in diabetes",
  "Immunotherapy resistance in glioblastoma",
  "Early detection biomarkers for Alzheimer's",
  "Deep learning generalization on clinical MRI",
  "Targeted therapies for lung adenocarcinoma",
];

export default function GapsPage() {
  const [topic, setTopic] = useState("");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const runAnalysis = async (selectedTopic?: string) => {
    const query = selectedTopic !== undefined ? selectedTopic : topic;
    setLoading(true);
    setError(null);
    try {
      const res = await api.gaps(query || undefined);
      setData(res);
    } catch (e: any) {
      setError(e.message || "Failed to analyze research gaps");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="page-title">Research Gap Explorer</h2>
            <span className="badge badge-teal">
              Global &amp; Indexed Literature
            </span>
          </div>
          <p className="page-subtitle">
            Uncover literature clusters, under-researched questions, and sparse-evidence domains across global literature and indexed biomedical publications.
          </p>
        </div>
      </div>

      {/* Control Card */}
      <div className="card p-5 space-y-4">
        <label
          htmlFor="gap-topic-input"
          style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--text-1)" }}
        >
          Target Research Domain or Hypothesis (Optional)
        </label>
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search
              style={{
                position: "absolute",
                left: "0.875rem",
                top: "50%",
                transform: "translateY(-50%)",
                width: "1rem",
                height: "1rem",
                color: "var(--text-3)",
              }}
            />
            <input
              id="gap-topic-input"
              className="input pl-9"
              placeholder="e.g. neurodegeneration, microvascular dysfunction, EGFR resistance..."
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && runAnalysis()}
            />
          </div>
          <button
            className="btn-primary shrink-0"
            disabled={loading}
            onClick={() => runAnalysis()}
          >
            {loading ? (
              <>
                <Loader2 className="animate-spin" style={{ width: "1rem", height: "1rem" }} />
                Analyzing Literature...
              </>
            ) : (
              <>
                <Sparkles style={{ width: "1rem", height: "1rem" }} />
                Analyze Gaps
              </>
            )}
          </button>
        </div>

        {/* Preset Topic Chips */}
        <div>
          <div
            style={{
              fontSize: "0.75rem",
              fontWeight: 600,
              color: "var(--text-3)",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              marginBottom: "0.5rem",
            }}
          >
            Or try an exploratory domain:
          </div>
          <div className="flex flex-wrap gap-2">
            {PRESET_TOPICS.map((t) => (
              <button
                key={t}
                onClick={() => {
                  setTopic(t);
                  runAnalysis(t);
                }}
                className="chip"
                style={{
                  background: topic === t ? "var(--teal-pale)" : "var(--surface-2)",
                  color: topic === t ? "var(--teal)" : "var(--text-2)",
                  borderColor: topic === t ? "var(--teal)" : "var(--border)",
                  cursor: "pointer",
                }}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      </div>

      {error && (
        <div
          className="card p-4 text-sm"
          style={{
            background: "#fef2f2",
            border: "1px solid #fecaca",
            color: "#b91c1c",
          }}
        >
          {error}
        </div>
      )}

      {/* Analysis Output */}
      {data && (
        <div className="space-y-6 animate-in">
          {/* Summary Stats */}
          <div
            className="card p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-3"
            style={{ borderLeft: "4px solid var(--teal)" }}
          >
            <div>
              <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--text-1)" }}>
                Analysis completed on {data.corpus_size || data.themes?.reduce((acc: number, t: any) => acc + (t.paper_count || 0), 0) || 0} publications
              </div>
              <div style={{ fontSize: "0.8125rem", color: "var(--text-2)", marginTop: "0.125rem" }}>
                {data.disclaimer}
              </div>
            </div>
            {data.themes && (
              <div className="flex gap-2">
                <span className="badge badge-teal">
                  {data.themes.length} Core Themes
                </span>
                <span className="badge badge-purple">
                  {(data.suggested_questions || []).length} Gap Questions
                </span>
              </div>
            )}
          </div>

          {/* Grid: Clustered Themes & Suggested Gap Questions */}
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Clustered Literature Themes */}
            <section className="card p-5 space-y-4">
              <div className="flex items-center justify-between border-b pb-3" style={{ borderColor: "var(--border)" }}>
                <div className="flex items-center gap-2">
                  <div
                    style={{
                      width: "2rem",
                      height: "2rem",
                      borderRadius: "0.5rem",
                      background: "var(--teal-pale)",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      color: "var(--teal)",
                    }}
                  >
                    <BookOpen style={{ width: "1rem", height: "1rem" }} />
                  </div>
                  <div>
                    <h3 style={{ fontSize: "1rem", fontWeight: 600, color: "var(--text-1)" }}>
                      Identified Research Clusters
                    </h3>
                    <p style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>
                      Dominant semantic clusters in the analyzed literature
                    </p>
                  </div>
                </div>
              </div>

              <div className="space-y-3">
                {(data.themes || []).map((t: any) => (
                  <div
                    key={t.theme_id}
                    className="p-3.5 rounded-lg border transition-all"
                    style={{
                      background: "var(--surface-2)",
                      borderColor: "var(--border)",
                    }}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex flex-wrap gap-1.5">
                        {(t.keywords || []).map((kw: string, kidx: number) => (
                          <span
                            key={kidx}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium"
                            style={{ background: "#ffffff", border: "1px solid var(--border)", color: "var(--navy)" }}
                          >
                            <Tag style={{ width: "0.6875rem", height: "0.6875rem", color: "var(--teal)" }} />
                            {kw}
                          </span>
                        ))}
                      </div>
                      <span
                        className="shrink-0 text-xs font-semibold px-2 py-0.5 rounded-full"
                        style={{ background: "var(--teal-pale)", color: "var(--teal)" }}
                      >
                        {t.paper_count} papers
                      </span>
                    </div>
                    {t.top_papers && t.top_papers.length > 0 && (
                      <div className="mt-2.5 pt-2 border-t border-slate-200/60 text-xs text-slate-500 space-y-1">
                        <span className="font-semibold text-slate-600">Sample publications:</span>
                        {t.top_papers.slice(0, 2).map((p: any) => (
                          <div key={p.id} className="truncate">
                            <Link to={`/papers/${p.id}`} className="text-teal-700 hover:underline">
                              • {p.title}
                            </Link>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
                {(!data.themes || data.themes.length === 0) && (
                  <p className="text-sm text-slate-500 italic py-4 text-center">
                    No distinct themes found for this query filter.
                  </p>
                )}
              </div>
            </section>

            {/* Suggested Unanswered Questions */}
            <section className="card p-5 space-y-4">
              <div className="flex items-center justify-between border-b pb-3" style={{ borderColor: "var(--border)" }}>
                <div className="flex items-center gap-2">
                  <div
                    style={{
                      width: "2rem",
                      height: "2rem",
                      borderRadius: "0.5rem",
                      background: "#ede9fe",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      color: "#6d28d9",
                    }}
                  >
                    <Lightbulb style={{ width: "1rem", height: "1rem" }} />
                  </div>
                  <div>
                    <h3 style={{ fontSize: "1rem", fontWeight: 600, color: "var(--text-1)" }}>
                      Synthesized Research Gaps
                    </h3>
                    <p style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>
                      Under-addressed cross-cutting hypotheses
                    </p>
                  </div>
                </div>
              </div>

              <div className="space-y-3">
                {(data.suggested_questions || []).map((q: string, idx: number) => (
                  <div
                    key={idx}
                    className="p-3.5 rounded-lg border group hover:border-indigo-300 transition-all"
                    style={{ background: "var(--surface)", borderColor: "var(--border)" }}
                  >
                    <div className="flex items-start gap-2.5">
                      <HelpCircle
                        style={{
                          width: "1.125rem",
                          height: "1.125rem",
                          color: "#6366f1",
                          flexShrink: 0,
                          marginTop: "0.125rem",
                        }}
                      />
                      <div className="flex-1">
                        <div style={{ fontSize: "0.875rem", fontWeight: 500, color: "var(--text-1)", lineHeight: 1.45 }}>
                          {q}
                        </div>
                        <div className="mt-2.5 flex items-center gap-2">
                          <button
                            onClick={() => navigate(`/assistant?q=${encodeURIComponent(q)}`)}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-800 transition"
                          >
                            <MessageSquareQuote style={{ width: "0.875rem", height: "0.875rem" }} />
                            Explore with Assistant
                            <ArrowRight style={{ width: "0.75rem", height: "0.75rem" }} />
                          </button>
                          <span style={{ color: "var(--border)" }}>|</span>
                          <button
                            onClick={() => navigate(`/search?q=${encodeURIComponent(q)}&mode=hybrid`)}
                            className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-700 transition"
                          >
                            <Search style={{ width: "0.75rem", height: "0.75rem" }} />
                            Search papers
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
                {(!data.suggested_questions || data.suggested_questions.length === 0) && (
                  <p className="text-sm text-slate-500 italic py-4 text-center">
                    No suggested questions generated for this filter.
                  </p>
                )}
              </div>
            </section>
          </div>

          {/* Conflicting / Divergent Outcomes Section */}
          {(data.conflicts || []).length > 0 && (
            <section className="card p-5 space-y-4">
              <div className="flex items-center gap-2 border-b pb-3" style={{ borderColor: "var(--border)" }}>
                <GitFork style={{ width: "1.125rem", height: "1.125rem", color: "var(--teal)" }} />
                <div>
                  <h3 style={{ fontSize: "1rem", fontWeight: 600, color: "var(--text-1)" }}>
                    Contrasting &amp; Divergent Literature Outcomes
                  </h3>
                  <p style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>
                    Identified topics with conflicting clinical reports or discordant therapeutic responses
                  </p>
                </div>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                {(data.conflicts || []).map((c: any, i: number) => (
                  <div
                    key={i}
                    className="p-4 rounded-lg border space-y-2.5"
                    style={{ background: "var(--surface)", borderColor: "var(--border)" }}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm text-slate-900">{c.topic}</span>
                      <span className="badge badge-navy">Divergent Evidence</span>
                    </div>
                    <div style={{ fontSize: "0.8125rem", color: "var(--text-2)", lineHeight: 1.5 }}>
                      {c.note}
                    </div>
                    <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-2 text-xs">
                      {c.positive_paper_ids && c.positive_paper_ids.length > 0 && (
                        <div className="flex items-center gap-1">
                          <span className="text-emerald-700 font-medium">Favorable:</span>
                          {c.positive_paper_ids.slice(0, 2).map((pid: string) => (
                            <Link key={pid} to={`/papers/${pid}`} className="font-mono text-teal-700 hover:underline">
                              [{pid}]
                            </Link>
                          ))}
                        </div>
                      )}
                      {c.critical_paper_ids && c.critical_paper_ids.length > 0 && (
                        <div className="flex items-center gap-1 ml-auto">
                          <span className="text-rose-700 font-medium">Critical/Relapse:</span>
                          {c.critical_paper_ids.slice(0, 2).map((pid: string) => (
                            <Link key={pid} to={`/papers/${pid}`} className="font-mono text-rose-700 hover:underline">
                              [{pid}]
                            </Link>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Limited Evidence Questions Section */}
          {(data.limited_evidence_questions || []).length > 0 && (
            <section className="card p-5 space-y-4">
              <div className="flex items-center gap-2 border-b pb-3" style={{ borderColor: "var(--border)" }}>
                <TrendingDown style={{ width: "1.125rem", height: "1.125rem", color: "var(--teal)" }} />
                <h3 style={{ fontSize: "1rem", fontWeight: 600, color: "var(--text-1)" }}>
                  Limited-Evidence Hypotheses &amp; Supporting Anchors
                </h3>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                {(data.limited_evidence_questions || []).map((item: any, i: number) => (
                  <div
                    key={i}
                    className="p-4 rounded-lg border space-y-2.5"
                    style={{ background: "var(--surface-2)", borderColor: "var(--border)" }}
                  >
                    <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--text-1)" }}>
                      {item.question}
                    </div>
                    {item.context && (
                      <div style={{ fontSize: "0.8125rem", color: "var(--text-2)" }}>
                        {item.context}
                      </div>
                    )}
                    <div className="pt-2 border-t border-slate-200/60">
                      <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)", marginBottom: "0.375rem" }}>
                        References with partial mentions:
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {(item.supporting_paper_ids || []).map((pid: string) => (
                          <Link
                            key={pid}
                            to={`/papers/${pid}`}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-mono font-medium"
                            style={{
                              background: "var(--surface)",
                              border: "1px solid var(--border)",
                              color: "var(--teal)",
                            }}
                          >
                            PMID:{pid}
                            <ArrowRight style={{ width: "0.625rem", height: "0.625rem" }} />
                          </Link>
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {/* Initial Empty State if no analysis loaded */}
      {!data && !loading && (
        <div className="card p-12 text-center space-y-3">
          <div
            className="mx-auto"
            style={{
              width: "3.5rem",
              height: "3.5rem",
              borderRadius: "1rem",
              background: "var(--teal-pale)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "var(--teal)",
            }}
          >
            <HelpCircle style={{ width: "2rem", height: "2rem" }} />
          </div>
          <h3 style={{ fontSize: "1.125rem", fontWeight: 600, color: "var(--text-1)" }}>
            Ready to Discover Unexplored Questions
          </h3>
          <p style={{ fontSize: "0.875rem", color: "var(--text-2)", maxWidth: "34rem", margin: "0 auto" }}>
            Click "Analyze Gaps" or select one of the suggested domains above to run unsupervised clustering across
            biomedical publications and identify research frontiers.
          </p>
        </div>
      )}
    </div>
  );
}
