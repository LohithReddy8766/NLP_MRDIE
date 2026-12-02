import { useState } from "react";
import { Link } from "react-router-dom";
import {
  GitCompareArrows,
  Loader2,
  Search,
} from "lucide-react";
import { api } from "../services/api";

const FIELDS = [
  { key: "research_objective", label: "Research Objective" },
  { key: "disease_or_topic", label: "Disease / Topic" },
  { key: "dataset_sample_size", label: "Dataset / Sample Size" },
  { key: "methodology", label: "Methodology" },
  { key: "model_or_intervention", label: "Model / Intervention" },
  { key: "evaluation_metrics", label: "Evaluation Metrics" },
  { key: "main_findings", label: "Main Findings" },
  { key: "limitations", label: "Limitations" },
  { key: "publication_year", label: "Publication Year" },
];

export default function ComparePage() {
  const [idsText, setIdsText] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [searchLoading, setSearchLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const searchPapers = async () => {
    if (!searchQuery.trim()) return;
    setSearchLoading(true);
    try {
      const res = await api.search({ query: searchQuery, mode: "hybrid", page: 1, page_size: 20 });
      setSearchResults(res.results || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSearchLoading(false);
    }
  };

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id)
        ? prev.filter((x) => x !== id)
        : prev.length < 5
        ? [...prev, id]
        : prev
    );
  };

  const run = async () => {
    const ids =
      selectedIds.length >= 2
        ? selectedIds
        : idsText
            .split("\n")
            .map((s) => s.trim())
            .filter(Boolean);
    if (ids.length < 2) {
      setError("Select at least 2 papers to compare.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const res = await api.compare(ids);
      setData(res);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5 animate-in">
      <div>
        <h2 className="page-title">Compare Papers</h2>
        <p className="page-subtitle">
          Select 2–5 papers and compare their objectives, methodologies,
          findings, and limitations in a structured table.
        </p>
      </div>

      {/* Search to find papers */}
      <div className="card p-5 space-y-4">
        <h3
          style={{
            fontWeight: 700,
            fontSize: "0.95rem",
            color: "var(--navy)",
            display: "flex",
            alignItems: "center",
            gap: "0.5rem",
          }}
        >
          <Search size={16} style={{ color: "var(--teal)" }} />
          Find papers to compare
        </h3>
        <div className="flex gap-2">
          <input
            className="input"
            placeholder="Search for papers…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && searchPapers()}
          />
          <button
            className="btn-primary"
            disabled={searchLoading}
            onClick={searchPapers}
          >
            {searchLoading ? (
              <Loader2 size={14} style={{ animation: "spin 0.75s linear infinite" }} />
            ) : (
              <Search size={14} />
            )}
            Search
          </button>
        </div>

        {/* Search results with checkboxes */}
        {searchResults.length > 0 && (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.375rem", maxHeight: 320, overflow: "auto" }}>
            {searchResults.map((r) => (
              <label
                key={r.paper_id}
                style={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: "0.625rem",
                  padding: "0.625rem 0.75rem",
                  borderRadius: 8,
                  border: `1.5px solid ${selectedIds.includes(r.paper_id) ? "var(--teal)" : "var(--border)"}`,
                  background: selectedIds.includes(r.paper_id) ? "var(--teal-pale)" : "var(--surface-2)",
                  cursor: "pointer",
                  transition: "all 0.15s",
                  fontSize: "0.85rem",
                }}
              >
                <input
                  type="checkbox"
                  checked={selectedIds.includes(r.paper_id)}
                  onChange={() => toggleSelect(r.paper_id)}
                  style={{ marginTop: 3, accentColor: "var(--teal)" }}
                />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div
                    style={{
                      fontWeight: 600,
                      color: "var(--navy)",
                      lineHeight: 1.35,
                    }}
                  >
                    {r.title}
                  </div>
                  <div
                    style={{
                      fontSize: "0.75rem",
                      color: "var(--text-3)",
                      marginTop: "0.2rem",
                    }}
                  >
                    {(r.authors || []).slice(0, 3).join(", ")}
                    {r.year && ` · ${r.year}`}
                  </div>
                </div>
              </label>
            ))}
          </div>
        )}

        {selectedIds.length > 0 && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.5rem",
              fontSize: "0.83rem",
              color: "var(--text-2)",
            }}
          >
            <span className="badge badge-teal">
              {selectedIds.length} selected
            </span>
            <span>of 2–5 papers</span>
          </div>
        )}

        {/* Manual ID input fallback */}
        <details style={{ fontSize: "0.83rem" }}>
          <summary
            style={{ cursor: "pointer", color: "var(--text-3)", fontWeight: 500 }}
          >
            Or enter paper IDs manually
          </summary>
          <textarea
            className="input"
            style={{
              marginTop: "0.5rem",
              minHeight: 80,
              fontFamily: "monospace",
              fontSize: "0.8rem",
            }}
            value={idsText}
            onChange={(e) => setIdsText(e.target.value)}
            placeholder="Paste paper IDs, one per line…"
          />
        </details>

        <button
          className="btn-primary"
          disabled={loading || (selectedIds.length < 2 && idsText.split("\n").filter(Boolean).length < 2)}
          onClick={run}
          style={{ width: "100%" }}
        >
          {loading ? (
            <Loader2 size={14} style={{ animation: "spin 0.75s linear infinite" }} />
          ) : (
            <GitCompareArrows size={14} />
          )}
          {loading ? "Comparing…" : "Compare Papers"}
        </button>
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

      {/* Comparison table */}
      {data && (
        <div className="space-y-4 animate-in">
          {/* Synthesis Note */}
          <div
            style={{
              background: "var(--surface)",
              border: "1px solid var(--border)",
              borderRadius: 10,
              padding: "0.75rem 1rem",
              display: "flex",
              alignItems: "flex-start",
              gap: "0.625rem",
              fontSize: "0.83rem",
              color: "var(--text-2)",
            }}
          >
            <div>{data.disclaimer}</div>
          </div>

          {/* Table */}
          <div
            className="card"
            style={{ overflow: "auto", padding: 0 }}
          >
            <table
              style={{
                width: "100%",
                borderCollapse: "collapse",
                fontSize: "0.82rem",
              }}
            >
              <thead>
                <tr>
                  <th
                    style={{
                      position: "sticky",
                      left: 0,
                      background: "var(--surface-2)",
                      padding: "0.75rem 1rem",
                      textAlign: "left",
                      fontWeight: 700,
                      color: "var(--navy)",
                      fontSize: "0.75rem",
                      textTransform: "uppercase",
                      letterSpacing: "0.06em",
                      borderBottom: "2px solid var(--border)",
                      minWidth: 140,
                    }}
                  >
                    Field
                  </th>
                  {data.rows.map((r: any) => (
                    <th
                      key={r.paper_id}
                      style={{
                        padding: "0.75rem 1rem",
                        textAlign: "left",
                        fontWeight: 600,
                        color: "var(--teal)",
                        fontSize: "0.8rem",
                        borderBottom: "2px solid var(--border)",
                        minWidth: 200,
                        maxWidth: 300,
                        lineHeight: 1.3,
                      }}
                    >
                      <Link
                        to={`/papers/${r.paper_id}`}
                        style={{ color: "var(--teal)", textDecoration: "none" }}
                      >
                        {r.title.length > 60
                          ? r.title.slice(0, 60) + "…"
                          : r.title}
                      </Link>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {FIELDS.map((field, fi) => (
                  <tr
                    key={field.key}
                    style={{
                      background: fi % 2 === 0 ? "var(--surface)" : "var(--surface-2)",
                    }}
                  >
                    <td
                      style={{
                        position: "sticky",
                        left: 0,
                        background: fi % 2 === 0 ? "var(--surface)" : "var(--surface-2)",
                        padding: "0.625rem 1rem",
                        fontWeight: 600,
                        color: "var(--navy)",
                        borderBottom: "1px solid var(--border)",
                        fontSize: "0.8rem",
                        verticalAlign: "top",
                      }}
                    >
                      {field.label}
                    </td>
                    {data.rows.map((r: any) => (
                      <td
                        key={r.paper_id + field.key}
                        style={{
                          padding: "0.625rem 1rem",
                          color: r[field.key] === "Not reported" ? "var(--text-3)" : "var(--text-1)",
                          fontStyle: r[field.key] === "Not reported" ? "italic" : "normal",
                          borderBottom: "1px solid var(--border)",
                          lineHeight: 1.5,
                          verticalAlign: "top",
                        }}
                      >
                        {r[field.key]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Synthesis */}
          <div className="card p-5">
            <h3
              style={{
                fontWeight: 700,
                fontSize: "1rem",
                color: "var(--navy)",
                marginBottom: "1rem",
              }}
            >
              Synthesis
            </h3>
            <div className="grid gap-4" style={{ gridTemplateColumns: "1fr 1fr" }}>
              <div
                style={{
                  background: "#ecfdf5",
                  borderRadius: 8,
                  padding: "1rem",
                  border: "1px solid #a7f3d0",
                }}
              >
                <div
                  style={{
                    fontWeight: 700,
                    fontSize: "0.78rem",
                    color: "#065f46",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                    marginBottom: "0.5rem",
                  }}
                >
                  Agreements
                </div>
                {(data.synthesis.agreements || []).map(
                  (a: string, i: number) => (
                    <div
                      key={i}
                      style={{
                        fontSize: "0.85rem",
                        color: "#065f46",
                        lineHeight: 1.6,
                      }}
                    >
                      • {a}
                    </div>
                  )
                )}
              </div>
              <div
                style={{
                  background: "#fef2f2",
                  borderRadius: 8,
                  padding: "1rem",
                  border: "1px solid #fecaca",
                }}
              >
                <div
                  style={{
                    fontWeight: 700,
                    fontSize: "0.78rem",
                    color: "#991b1b",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                    marginBottom: "0.5rem",
                  }}
                >
                  Disagreements
                </div>
                {(data.synthesis.disagreements || []).map(
                  (d: string, i: number) => (
                    <div
                      key={i}
                      style={{
                        fontSize: "0.85rem",
                        color: "#991b1b",
                        lineHeight: 1.6,
                      }}
                    >
                      • {d}
                    </div>
                  )
                )}
              </div>
            </div>
            {(data.synthesis.methodology_differences || []).length > 0 && (
              <div
                style={{
                  marginTop: "0.75rem",
                  padding: "0.625rem 0.875rem",
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                  borderRadius: 8,
                  fontSize: "0.78rem",
                  color: "var(--text-2)",
                }}
              >
                {(data.synthesis.methodology_differences || []).map(
                  (m: string, i: number) => (
                    <div key={i}>📌 {m}</div>
                  )
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
