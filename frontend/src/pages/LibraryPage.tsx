import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bookmark as BookmarkIcon,
  BookOpen,
  Calendar,
  Check,
  Clock,
  Copy,
  Download,
  ExternalLink,
  FileSpreadsheet,
  Folder,
  History,
  Loader2,
  Search,
  Trash2,
  User,
} from "lucide-react";
import { api, getSessionId } from "../services/api";

export default function LibraryPage() {
  const [library, setLibrary] = useState<any>(null);
  const [history, setHistory] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"collections" | "history">("collections");
  const [selectedCollection, setSelectedCollection] = useState<string>("all");
  const [exporting, setExporting] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const navigate = useNavigate();

  const refresh = async () => {
    setLoading(true);
    try {
      const [libData, histData] = await Promise.all([api.library(), api.history()]);
      setLibrary(libData);
      setHistory(histData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
  }, []);

  const handleExport = async (format: "csv" | "bibtex") => {
    setExporting(format);
    try {
      const res = await fetch(`/api/library/export?format=${format}`, {
        headers: { "X-Session-Id": getSessionId() },
      });
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `medical_research_library.${format === "csv" ? "csv" : "bib"}`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(null);
    }
  };

  const handleRemove = async (paperId: string) => {
    await api.removeBookmark(paperId);
    refresh();
  };

  const copyCitation = (item: any) => {
    const authors = Array.isArray(item.authors) ? item.authors.join(", ") : item.authors || "Unknown Authors";
    const citation = `${authors} (${item.year || "n.d."}). ${item.title}. PMID: ${item.pmid || item.paper_id}`;
    navigator.clipboard.writeText(citation);
    setCopiedId(item.paper_id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const collectionsMap: Record<string, any[]> = library?.collections || {};
  const collectionNames = Object.keys(collectionsMap);
  const totalBookmarks = Object.values(collectionsMap).reduce((acc, list) => acc + list.length, 0);

  // Filtered items
  const displayedItems: { collection: string; item: any }[] = [];
  Object.entries(collectionsMap).forEach(([cname, items]) => {
    if (selectedCollection === "all" || selectedCollection === cname) {
      items.forEach((item) => displayedItems.push({ collection: cname, item }));
    }
  });

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="page-title">Research Library</h2>
            <span className="badge badge-teal">Session Scoped</span>
          </div>
          <p className="page-subtitle">
            Curate collections, annotate findings, track query histories, and export citations in CSV or BibTeX format.
          </p>
        </div>

        {/* Export Buttons */}
        <div className="flex items-center gap-2">
          <button
            className="btn-secondary text-xs"
            disabled={exporting !== null || totalBookmarks === 0}
            onClick={() => handleExport("csv")}
          >
            {exporting === "csv" ? (
              <Loader2 className="animate-spin" style={{ width: "0.875rem", height: "0.875rem" }} />
            ) : (
              <FileSpreadsheet style={{ width: "0.875rem", height: "0.875rem" }} />
            )}
            Export CSV
          </button>
          <button
            className="btn-secondary text-xs"
            disabled={exporting !== null || totalBookmarks === 0}
            onClick={() => handleExport("bibtex")}
          >
            {exporting === "bibtex" ? (
              <Loader2 className="animate-spin" style={{ width: "0.875rem", height: "0.875rem" }} />
            ) : (
              <Download style={{ width: "0.875rem", height: "0.875rem" }} />
            )}
            Export BibTeX
          </button>
        </div>
      </div>

      {/* Overview Stat Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="stat-card">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Saved Papers</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{totalBookmarks}</div>
        </div>
        <div className="stat-card">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Collections</div>
          <div className="text-2xl font-bold text-teal-600 mt-1">{collectionNames.length}</div>
        </div>
        <div className="stat-card">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Queries Logged</div>
          <div className="text-2xl font-bold text-indigo-600 mt-1">{history?.searches?.length || 0}</div>
        </div>
        <div className="stat-card">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Papers Viewed</div>
          <div className="text-2xl font-bold text-amber-600 mt-1">{history?.views?.length || 0}</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200">
        <button
          onClick={() => setActiveTab("collections")}
          className={`flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition-all ${
            activeTab === "collections"
              ? "border-teal-600 text-teal-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <BookmarkIcon style={{ width: "1rem", height: "1rem" }} />
          Saved Collections ({totalBookmarks})
        </button>
        <button
          onClick={() => setActiveTab("history")}
          className={`flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition-all ${
            activeTab === "history"
              ? "border-teal-600 text-teal-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <History style={{ width: "1rem", height: "1rem" }} />
          Activity History
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12 text-slate-400">
          <Loader2 className="animate-spin mr-2" style={{ width: "1.25rem", height: "1.25rem" }} />
          Loading research library...
        </div>
      ) : (
        <>
          {/* Tab: Saved Collections */}
          {activeTab === "collections" && (
        <div className="space-y-4">
          {/* Collection Filter Chips */}
          {collectionNames.length > 0 && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider mr-1">
                Filter:
              </span>
              <button
                onClick={() => setSelectedCollection("all")}
                className="chip"
                style={{
                  background: selectedCollection === "all" ? "var(--teal)" : "var(--surface)",
                  color: selectedCollection === "all" ? "#ffffff" : "var(--text-2)",
                  borderColor: selectedCollection === "all" ? "var(--teal)" : "var(--border)",
                  cursor: "pointer",
                }}
              >
                All Papers ({totalBookmarks})
              </button>
              {collectionNames.map((cname) => (
                <button
                  key={cname}
                  onClick={() => setSelectedCollection(cname)}
                  className="chip flex items-center gap-1.5"
                  style={{
                    background: selectedCollection === cname ? "var(--teal)" : "var(--surface)",
                    color: selectedCollection === cname ? "#ffffff" : "var(--text-2)",
                    borderColor: selectedCollection === cname ? "var(--teal)" : "var(--border)",
                    cursor: "pointer",
                  }}
                >
                  <Folder style={{ width: "0.75rem", height: "0.75rem" }} />
                  {cname} ({collectionsMap[cname]?.length || 0})
                </button>
              ))}
            </div>
          )}

          {/* Bookmarks List */}
          {displayedItems.length > 0 ? (
            <div className="grid gap-3">
              {displayedItems.map(({ collection, item }) => (
                <div
                  key={item.bookmark_id}
                  className="card p-4 transition-all hover:border-teal-300 space-y-3"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="space-y-1 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="badge badge-teal text-xs">
                          <Folder style={{ width: "0.75rem", height: "0.75rem", marginRight: "0.25rem" }} />
                          {collection}
                        </span>
                        {item.year && (
                          <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                            <Calendar style={{ width: "0.75rem", height: "0.75rem" }} />
                            {item.year}
                          </span>
                        )}
                        {item.pmid && (
                          <span className="text-xs font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                            PMID:{item.pmid}
                          </span>
                        )}
                      </div>

                      <Link
                        to={`/papers/${item.paper_id}`}
                        className="text-base font-semibold text-slate-900 hover:text-teal-700 transition block leading-snug"
                      >
                        {item.title}
                      </Link>

                      {item.authors && (
                        <div className="text-xs text-slate-500 flex items-center gap-1">
                          <User style={{ width: "0.75rem", height: "0.75rem" }} />
                          {Array.isArray(item.authors) ? item.authors.join(", ") : item.authors}
                        </div>
                      )}
                    </div>

                    {/* Actions */}
                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        onClick={() => copyCitation(item)}
                        className="p-1.5 rounded hover:bg-slate-100 text-slate-500 transition"
                        title="Copy Citation"
                      >
                        {copiedId === item.paper_id ? (
                          <Check style={{ width: "1rem", height: "1rem", color: "#16a34a" }} />
                        ) : (
                          <Copy style={{ width: "1rem", height: "1rem" }} />
                        )}
                      </button>
                      <button
                        onClick={() => handleRemove(item.paper_id)}
                        className="p-1.5 rounded hover:bg-rose-50 text-slate-400 hover:text-rose-600 transition"
                        title="Remove Bookmark"
                      >
                        <Trash2 style={{ width: "1rem", height: "1rem" }} />
                      </button>
                    </div>
                  </div>

                  {item.notes && (
                    <div
                      className="p-2.5 rounded text-xs bg-slate-50 border border-slate-200/70 text-slate-700"
                      style={{ fontStyle: "italic" }}
                    >
                      " {item.notes} "
                    </div>
                  )}

                  <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-xs text-slate-500">
                    <Link
                      to={`/papers/${item.paper_id}`}
                      className="text-teal-700 font-medium hover:underline inline-flex items-center gap-1"
                    >
                      View full analysis & summaries
                      <ExternalLink style={{ width: "0.75rem", height: "0.75rem" }} />
                    </Link>
                    <button
                      onClick={() =>
                        navigate(`/compare?ids=${encodeURIComponent(item.paper_id)}`)
                      }
                      className="text-slate-500 hover:text-slate-800 transition"
                    >
                      Add to Paper Comparison
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="card p-12 text-center space-y-3">
              <BookOpen style={{ width: "2.5rem", height: "2.5rem", margin: "0 auto", color: "var(--text-3)" }} />
              <h3 className="text-base font-semibold text-slate-800">Your library is currently empty</h3>
              <p className="text-xs text-slate-500 max-w-sm mx-auto">
                Bookmark papers from literature search or detail views to organize them into collections and export citations.
              </p>
              <button
                onClick={() => navigate("/search")}
                className="btn-primary text-xs mx-auto mt-2"
              >
                <Search style={{ width: "0.875rem", height: "0.875rem" }} />
                Search Literature
              </button>
            </div>
          )}
        </div>
      )}

      {/* Tab: Activity History */}
      {activeTab === "history" && (
        <div className="grid gap-6 md:grid-cols-2">
          {/* Recent Searches */}
          <section className="card p-5 space-y-3">
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
              <Search style={{ width: "1rem", height: "1rem", color: "var(--teal)" }} />
              <h3 className="font-semibold text-sm text-slate-800">Recent Search Queries</h3>
            </div>

            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {(history?.searches || []).length > 0 ? (
                history.searches.map((s: any, i: number) => (
                  <div
                    key={i}
                    className="p-3 rounded-lg border border-slate-100 hover:border-slate-300 bg-slate-50/50 flex items-center justify-between gap-2 text-xs"
                  >
                    <div className="truncate flex-1">
                      <div className="font-medium text-slate-900 truncate">{s.query}</div>
                      <div className="text-slate-400 flex items-center gap-1.5 mt-0.5">
                        <span className="uppercase font-semibold text-[10px] text-teal-700 bg-teal-50 px-1 rounded">
                          {s.mode}
                        </span>
                        <span>•</span>
                        <Clock style={{ width: "0.6875rem", height: "0.6875rem" }} />
                        {new Date(s.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                      </div>
                    </div>
                    <button
                      onClick={() => navigate(`/search?q=${encodeURIComponent(s.query)}&mode=${s.mode || "hybrid"}`)}
                      className="btn-secondary py-1 px-2 text-xs shrink-0"
                    >
                      Re-run
                    </button>
                  </div>
                ))
              ) : (
                <div className="text-center py-6 text-xs text-slate-400">No recent queries in this session.</div>
              )}
            </div>
          </section>

          {/* Recently Viewed Papers */}
          <section className="card p-5 space-y-3">
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
              <Clock style={{ width: "1rem", height: "1rem", color: "#6366f1" }} />
              <h3 className="font-semibold text-sm text-slate-800">Recently Viewed Papers</h3>
            </div>

            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {(history?.views || []).length > 0 ? (
                history.views.map((v: any, i: number) => (
                  <div
                    key={i}
                    className="p-3 rounded-lg border border-slate-100 hover:border-slate-300 bg-slate-50/50 flex items-center justify-between gap-2 text-xs"
                  >
                    <div className="truncate flex-1">
                      <Link
                        to={`/papers/${v.paper_id}`}
                        className="font-medium text-slate-900 hover:text-teal-700 transition truncate block"
                      >
                        {v.title}
                      </Link>
                      <div className="text-slate-400 flex items-center gap-1.5 mt-0.5">
                        <span className="font-mono text-[10px]">{v.paper_id}</span>
                        <span>•</span>
                        <Clock style={{ width: "0.6875rem", height: "0.6875rem" }} />
                        {new Date(v.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                      </div>
                    </div>
                    <Link
                      to={`/papers/${v.paper_id}`}
                      className="text-teal-700 hover:underline shrink-0 text-xs font-medium"
                    >
                      Open
                    </Link>
                  </div>
                ))
              ) : (
                <div className="text-center py-6 text-xs text-slate-400">No papers viewed in this session yet.</div>
              )}
            </div>
          </section>
        </div>
      )}
        </>
      )}
    </div>
  );
}
