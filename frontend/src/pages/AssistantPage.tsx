import { useState } from "react";
import { Link } from "react-router-dom";
import {
  BookOpen,
  ExternalLink,
  Loader2,
  MessageCircle,
  Send,
  Sparkles,
} from "lucide-react";
import { api } from "../services/api";

const SUGGESTIONS = [
  "What are the recent advances in Alzheimer's disease research?",
  "Which approaches have been studied for early cancer detection?",
  "What are the limitations of deep learning for medical image analysis?",
  "Compare diabetes management approaches in recent studies",
  "Which questions remain underexplored in lung cancer imaging?",
];

export default function AssistantPage() {
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<"keyword" | "semantic" | "hybrid">("hybrid");
  const [messages, setMessages] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ask = async (q = question) => {
    if (!q.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.ask(q, mode);
      setMessages((m) => [...m, { question: q, response: res }]);
      setQuestion("");
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5 animate-in">
      <div>
        <h2 className="page-title">Research Assistant</h2>
        <p className="page-subtitle">
          Ask research questions and receive evidence-linked answers with inline citations.
        </p>
      </div>

      {/* Input area */}
      <div className="card p-5 space-y-4">
        <div
          style={{
            display: "flex",
            gap: "0.5rem",
            background: "var(--surface-2)",
            border: "1.5px solid var(--border)",
            borderRadius: "0.75rem",
            padding: "0.75rem",
            alignItems: "flex-start",
            transition: "border-color 0.15s, box-shadow 0.15s",
          }}
          onFocusCapture={(e) => {
            (e.currentTarget as HTMLElement).style.borderColor = "var(--teal)";
            (e.currentTarget as HTMLElement).style.boxShadow =
              "0 0 0 3px rgb(13 148 136 / 0.1)";
          }}
          onBlurCapture={(e) => {
            (e.currentTarget as HTMLElement).style.borderColor = "var(--border)";
            (e.currentTarget as HTMLElement).style.boxShadow = "none";
          }}
        >
          <Sparkles
            size={18}
            style={{ color: "var(--teal)", marginTop: 2, flexShrink: 0 }}
          />
          <textarea
            style={{
              flex: 1,
              border: "none",
              background: "transparent",
              outline: "none",
              fontSize: "0.95rem",
              color: "var(--text-1)",
              minHeight: 80,
              resize: "vertical",
              fontFamily: "inherit",
              lineHeight: 1.6,
            }}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a research question about diseases, treatments, methodologies…"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                ask();
              }
            }}
          />
        </div>

        {/* Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <div
            style={{
              display: "flex",
              background: "var(--surface-2)",
              borderRadius: 8,
              padding: "3px",
              border: "1.5px solid var(--border)",
            }}
          >
            {(["keyword", "semantic", "hybrid"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                style={{
                  padding: "0.3rem 0.75rem",
                  borderRadius: 6,
                  fontSize: "0.8rem",
                  fontWeight: 600,
                  border: "none",
                  cursor: "pointer",
                  background: mode === m ? "var(--teal)" : "transparent",
                  color: mode === m ? "white" : "var(--text-2)",
                  transition: "all 0.15s",
                  textTransform: "capitalize",
                }}
              >
                {m}
              </button>
            ))}
          </div>

          <button
            className="btn-primary"
            disabled={loading || !question.trim()}
            onClick={() => ask()}
            style={{ marginLeft: "auto" }}
          >
            {loading ? (
              <Loader2
                size={14}
                style={{ animation: "spin 0.75s linear infinite" }}
              />
            ) : (
              <Send size={14} />
            )}
            {loading ? "Retrieving…" : "Ask"}
          </button>
        </div>

        {/* Suggestion chips */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem" }}>
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => {
                setQuestion(s);
                ask(s);
              }}
              style={{
                fontSize: "0.75rem",
                padding: "0.25rem 0.75rem",
                borderRadius: 9999,
                border: "1.5px solid var(--border)",
                background: "var(--surface-2)",
                color: "var(--text-2)",
                cursor: "pointer",
                transition: "all 0.15s",
              }}
              onMouseEnter={(e) => {
                const el = e.currentTarget as HTMLElement;
                el.style.borderColor = "var(--teal)";
                el.style.color = "var(--teal)";
                el.style.background = "var(--teal-pale)";
              }}
              onMouseLeave={(e) => {
                const el = e.currentTarget as HTMLElement;
                el.style.borderColor = "var(--border)";
                el.style.color = "var(--text-2)";
                el.style.background = "var(--surface-2)";
              }}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {/* Error */}
      {error && (
        <div
          style={{
            background: "#fee2e2",
            border: "1px solid #fca5a5",
            borderRadius: 8,
            padding: "0.75rem 1rem",
            color: "#991b1b",
            fontSize: "0.875rem",
          }}
        >
          {error}
        </div>
      )}

      {/* Messages */}
      {messages.length === 0 && !loading && (
        <div className="card">
          <div className="empty-state">
            <MessageCircle size={40} style={{ color: "var(--teal)" }} />
            <h3
              style={{
                fontWeight: 600,
                fontSize: "1.1rem",
                color: "var(--navy)",
              }}
            >
              Ask a research question
            </h3>
            <p style={{ fontSize: "0.875rem", maxWidth: 380 }}>
              The assistant retrieves relevant papers and generates
              evidence-linked answers from abstract snippets.
            </p>
          </div>
        </div>
      )}

      <div className="space-y-4">
        {messages.map((m, idx) => (
          <div key={idx} className="space-y-3 animate-in">
            {/* Question bubble */}
            <div
              style={{
                display: "flex",
                justifyContent: "flex-end",
              }}
            >
              <div
                style={{
                  background:
                    "linear-gradient(135deg, var(--teal) 0%, #0a7c72 100%)",
                  color: "white",
                  padding: "0.75rem 1rem",
                  borderRadius: "0.75rem 0.75rem 0.25rem 0.75rem",
                  fontSize: "0.9rem",
                  maxWidth: "70%",
                  lineHeight: 1.5,
                  fontWeight: 500,
                }}
              >
                {m.question}
              </div>
            </div>

            {/* Answer card */}
            <div className="card p-5">
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  marginBottom: "1rem",
                }}
              >
                <div
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: 7,
                    background: "var(--teal)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  <Sparkles size={14} color="white" />
                </div>
                <span
                  style={{
                    fontWeight: 700,
                    fontSize: "0.85rem",
                    color: "var(--navy)",
                  }}
                >
                  Research Assistant
                </span>
                <span className="badge badge-teal">
                  {m.response.provider || "extractive_rag"}
                </span>
              </div>

              {/* Answer text */}
              <pre
                style={{
                  whiteSpace: "pre-wrap",
                  fontFamily: "inherit",
                  fontSize: "0.9rem",
                  lineHeight: 1.75,
                  color: "var(--text-1)",
                  margin: 0,
                  marginBottom: "1rem",
                }}
              >
                {m.response.answer}
              </pre>

              {/* Citations */}
              {(m.response.citations || []).length > 0 && (
                <div
                  style={{
                    borderTop: "1px solid var(--border)",
                    paddingTop: "0.75rem",
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.72rem",
                      fontWeight: 700,
                      color: "var(--text-3)",
                      textTransform: "uppercase",
                      letterSpacing: "0.06em",
                      marginBottom: "0.5rem",
                    }}
                  >
                    Sources
                  </div>
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      gap: "0.375rem",
                    }}
                  >
                    {(m.response.citations || []).map((c: any) => (
                      <div
                        key={c.marker}
                        style={{
                          display: "flex",
                          alignItems: "flex-start",
                          gap: "0.5rem",
                          padding: "0.5rem 0.625rem",
                          borderRadius: 6,
                          background: "var(--surface-2)",
                          fontSize: "0.82rem",
                        }}
                      >
                        <span
                          style={{
                            fontWeight: 700,
                            color: "var(--teal)",
                            flexShrink: 0,
                          }}
                        >
                          {c.marker}
                        </span>
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <Link
                            to={`/papers/${c.paper_id}`}
                            style={{
                              color: "var(--navy)",
                              textDecoration: "none",
                              fontWeight: 600,
                              lineHeight: 1.35,
                            }}
                            onMouseEnter={(e) => {
                              (e.currentTarget as HTMLElement).style.color =
                                "var(--teal)";
                            }}
                            onMouseLeave={(e) => {
                              (e.currentTarget as HTMLElement).style.color =
                                "var(--navy)";
                            }}
                          >
                            {c.title}
                          </Link>
                          <div
                            style={{
                              fontSize: "0.75rem",
                              color: "var(--text-3)",
                              display: "flex",
                              gap: "0.5rem",
                              marginTop: "0.2rem",
                            }}
                          >
                            {c.year && <span>{c.year}</span>}
                            {c.doi && (
                              <a
                                href={`https://doi.org/${c.doi}`}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                  color: "var(--teal)",
                                  display: "flex",
                                  alignItems: "center",
                                  gap: 2,
                                }}
                              >
                                <ExternalLink size={10} /> DOI
                              </a>
                            )}
                            {c.pmid && (
                              <a
                                href={`https://pubmed.ncbi.nlm.nih.gov/${c.pmid}/`}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                  color: "var(--teal)",
                                  display: "flex",
                                  alignItems: "center",
                                  gap: 2,
                                }}
                              >
                                <ExternalLink size={10} /> PubMed
                              </a>
                            )}
                          </div>
                        </div>
                        <Link
                          to={`/papers/${c.paper_id}`}
                          className="btn-ghost"
                          style={{ padding: "0.2rem 0.5rem", fontSize: "0.75rem", flexShrink: 0 }}
                        >
                          <BookOpen size={12} /> View
                        </Link>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Interpretations and limitations */}
              {((m.response.interpretations || []).length > 0 ||
                (m.response.limitations || []).length > 0) && (
                <div
                  style={{
                    marginTop: "0.75rem",
                    padding: "0.625rem 0.875rem",
                    background: "var(--surface-2)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    fontSize: "0.78rem",
                    color: "var(--text-2)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "0.35rem",
                  }}
                >
                  {(m.response.interpretations || []).map(
                    (t: string, i: number) => (
                      <div key={`int-${i}`} className="flex items-start gap-1.5">
                        <span className="font-semibold text-teal-700 shrink-0">•</span>
                        <span>{t}</span>
                      </div>
                    )
                  )}
                  {(m.response.limitations || []).map(
                    (l: string, i: number) => (
                      <div key={`lim-${i}`} className="flex items-start gap-1.5">
                        <span className="shrink-0">📌</span>
                        <span>{l}</span>
                      </div>
                    )
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
