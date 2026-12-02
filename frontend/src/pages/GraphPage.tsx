import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import ForceGraph2D from "react-force-graph-2d";
import {
  ExternalLink,
  Filter,
  Info,
  Network,
  RotateCcw,
  Search,
  Sparkles,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { api } from "../services/api";

const ENTITY_CONFIG: Record<string, { label: string; color: string; bg: string; border: string }> = {
  disease: { label: "Disease / Disorder", color: "#e11d48", bg: "#ffe4e6", border: "#f43f5e" },
  gene: { label: "Gene / Protein", color: "#7c3aed", bg: "#ede9fe", border: "#8b5cf6" },
  drug: { label: "Drug / Chemical", color: "#0d9488", bg: "#ccfbf1", border: "#14b8a6" },
  paper: { label: "Paper Mention", color: "#2563eb", bg: "#dbeafe", border: "#3b82f6" },
  default: { label: "Concept", color: "#64748b", bg: "#f1f5f9", border: "#94a3b8" },
};

export default function GraphPage() {
  const [entityType, setEntityType] = useState("");
  const [q, setQ] = useState("");
  const [graph, setGraph] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [selectedEdge, setSelectedEdge] = useState<any>(null);
  const [dimensions, setDimensions] = useState({ width: 900, height: 560 });
  const containerRef = useRef<HTMLDivElement>(null);
  const fgRef = useRef<any>(null);
  const navigate = useNavigate();

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.knowledgeGraph({ entity_type: entityType || undefined, q: q || undefined });
      setGraph(res);
      setSelectedNode(null);
      setSelectedEdge(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Responsive container measurement
  useEffect(() => {
    const updateSize = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        setDimensions({
          width: Math.max(rect.width - 2, 400),
          height: Math.max(window.innerHeight - 380, 520),
        });
      }
    };
    updateSize();
    window.addEventListener("resize", updateSize);
    return () => window.removeEventListener("resize", updateSize);
  }, []);

  // Compute node degrees and map graph structure
  const data = useMemo(() => {
    if (!graph || !graph.nodes) return { nodes: [], links: [] };

    // Calculate degree
    const degrees: Record<string, number> = {};
    (graph.edges || []).forEach((e: any) => {
      degrees[e.source] = (degrees[e.source] || 0) + 1;
      degrees[e.target] = (degrees[e.target] || 0) + 1;
    });

    const nodes = (graph.nodes || []).map((n: any) => {
      const conf = ENTITY_CONFIG[n.type] || ENTITY_CONFIG.default;
      const deg = degrees[n.id] || 1;
      return {
        ...n,
        id: n.id,
        name: n.label,
        val: Math.max(Math.min(deg * 2 + 3, 24), 5),
        color: conf.color,
        degree: deg,
      };
    });

    const links = (graph.edges || []).map((e: any) => ({
      source: e.source,
      target: e.target,
      ...e,
      color: "rgba(148, 163, 184, 0.4)",
    }));

    return { nodes, links };
  }, [graph]);

  const handleZoomIn = () => {
    if (fgRef.current) fgRef.current.zoom(fgRef.current.zoom() * 1.3, 300);
  };

  const handleZoomOut = () => {
    if (fgRef.current) fgRef.current.zoom(fgRef.current.zoom() / 1.3, 300);
  };

  const handleReset = () => {
    if (fgRef.current) {
      fgRef.current.centerAt(0, 0, 400);
      fgRef.current.zoom(1, 400);
    }
  };

  return (
    <div className="space-y-6 animate-in">
      {/* Page Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="page-title">Biomedical Knowledge Graph</h2>
            <span className="badge badge-teal">Interactive Co-occurrence</span>
          </div>
          <p className="page-subtitle">
            Explore relationships between diseases, genes, treatments, and scientific publications extracted across the local corpus.
          </p>
        </div>
      </div>

      {/* Advisory Banner */}
      <div
        className="flex items-start gap-3"
        style={{
          background: "#f0fdf4",
          border: "1.5px solid #86efac",
          borderRadius: "0.75rem",
          padding: "0.875rem 1rem",
        }}
      >
        <Info
          style={{ width: "1.125rem", height: "1.125rem", color: "#16a34a", flexShrink: 0, marginTop: "0.125rem" }}
        />
        <div style={{ fontSize: "0.8125rem", color: "#166534", lineHeight: 1.5 }}>
          <strong>Knowledge Representation Note:</strong> Graph nodes represent named entities identified via rule-based
          biomedical extractors; edges represent statistical literature co-occurrences within individual papers.
          They visualize connections rather than formal ontologies or clinical proof.
        </div>
      </div>

      {/* Controls Bar */}
      <div className="card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2 flex-1">
            <div className="relative min-w-[200px] flex-1 max-w-sm">
              <Search
                style={{
                  position: "absolute",
                  left: "0.75rem",
                  top: "50%",
                  transform: "translateY(-50%)",
                  width: "0.875rem",
                  height: "0.875rem",
                  color: "var(--text-3)",
                }}
              />
              <input
                className="input pl-8 py-1.5 text-sm"
                placeholder="Search entity name..."
                value={q}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && load()}
              />
            </div>

            <select
              aria-label="Filter by entity type"
              className="input max-w-xs py-1.5 text-sm"
              value={entityType}
              onChange={(e) => setEntityType(e.target.value)}
            >
              <option value="">All entity types</option>
              <option value="disease">Diseases</option>
              <option value="gene">Genes / Proteins</option>
              <option value="drug">Drugs / Treatments</option>
              <option value="paper">Papers</option>
            </select>

            <button className="btn-primary py-1.5 text-sm" onClick={load} disabled={loading}>
              <Filter style={{ width: "0.875rem", height: "0.875rem" }} />
              {loading ? "Filtering..." : "Apply Filter"}
            </button>
          </div>

          {/* Quick Zoom Tools */}
          <div className="flex items-center gap-1.5">
            <button
              onClick={handleZoomIn}
              className="btn-secondary p-1.5"
              title="Zoom In"
              style={{ padding: "0.375rem" }}
            >
              <ZoomIn style={{ width: "1rem", height: "1rem" }} />
            </button>
            <button
              onClick={handleZoomOut}
              className="btn-secondary p-1.5"
              title="Zoom Out"
              style={{ padding: "0.375rem" }}
            >
              <ZoomOut style={{ width: "1rem", height: "1rem" }} />
            </button>
            <button
              onClick={handleReset}
              className="btn-secondary p-1.5"
              title="Reset View"
              style={{ padding: "0.375rem" }}
            >
              <RotateCcw style={{ width: "1rem", height: "1rem" }} />
            </button>
          </div>
        </div>

        {/* Legend */}
        <div className="flex flex-wrap items-center gap-4 pt-2 border-t border-slate-200/60 text-xs">
          <span style={{ fontWeight: 600, color: "var(--text-3)" }}>LEGEND:</span>
          {Object.entries(ENTITY_CONFIG)
            .filter(([k]) => k !== "default")
            .map(([typeKey, cfg]) => (
              <div key={typeKey} className="flex items-center gap-1.5">
                <span
                  style={{
                    width: "0.75rem",
                    height: "0.75rem",
                    borderRadius: "50%",
                    background: cfg.color,
                    display: "inline-block",
                  }}
                />
                <span style={{ color: "var(--text-2)", fontWeight: 500 }}>{cfg.label}</span>
              </div>
            ))}
          <div className="ml-auto text-xs text-slate-400">
            {data.nodes.length} nodes · {data.links.length} relationships
          </div>
        </div>
      </div>

      {/* Main Canvas & Details Panel Layout */}
      <div className="grid gap-6 lg:grid-cols-4 items-start">
        {/* Graph Canvas */}
        <div
          ref={containerRef}
          className="card overflow-hidden relative lg:col-span-3 bg-slate-900 border-slate-800"
          style={{ minHeight: `${dimensions.height}px` }}
        >
          {data.nodes.length > 0 ? (
            <ForceGraph2D
              ref={fgRef}
              graphData={data}
              nodeLabel={(n: any) => `${n.name} (${n.type}) — ${n.degree || 1} connections`}
              nodeColor={(n: any) => n.color}
              nodeRelSize={4}
              linkDirectionalParticles={1}
              linkDirectionalParticleSpeed={0.005}
              linkDirectionalParticleWidth={1.5}
              linkColor={() => "rgba(203, 213, 225, 0.25)"}
              linkWidth={(l: any) => Math.min(Math.max(l.weight || 1, 1), 5)}
              width={dimensions.width}
              height={dimensions.height}
              onNodeClick={(node: any) => {
                setSelectedNode(node);
                setSelectedEdge(null);
                if (fgRef.current) {
                  fgRef.current.centerAt(node.x, node.y, 400);
                  fgRef.current.zoom(2.5, 400);
                }
              }}
              onLinkClick={(link: any) => {
                setSelectedEdge(link);
                setSelectedNode(null);
              }}
              backgroundColor="#090d16"
            />
          ) : (
            <div className="flex flex-col h-[520px] items-center justify-center p-8 text-center text-slate-400">
              <Network style={{ width: "3rem", height: "3rem", color: "#475569", marginBottom: "1rem" }} />
              <div style={{ fontSize: "1.125rem", fontWeight: 600, color: "#f8fafc" }}>
                No Graph Nodes Found
              </div>
              <p style={{ fontSize: "0.875rem", color: "#94a3b8", maxWidth: "24rem", marginTop: "0.25rem" }}>
                There are no entities matching this filter. Try clearing filters or ingesting new papers from Settings.
              </p>
            </div>
          )}
        </div>

        {/* Selected Entity / Edge Inspector Drawer */}
        <div className="card p-5 space-y-4 lg:col-span-1">
          <h3
            style={{
              fontSize: "0.875rem",
              fontWeight: 700,
              color: "var(--text-3)",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
            }}
          >
            Graph Inspector
          </h3>

          {selectedNode ? (
            <div className="space-y-4 animate-in">
              <div>
                <span
                  className="badge inline-block mb-1.5"
                  style={{
                    background: (ENTITY_CONFIG[selectedNode.type] || ENTITY_CONFIG.default).bg,
                    color: (ENTITY_CONFIG[selectedNode.type] || ENTITY_CONFIG.default).color,
                    borderColor: (ENTITY_CONFIG[selectedNode.type] || ENTITY_CONFIG.default).border,
                  }}
                >
                  {selectedNode.type.toUpperCase()}
                </span>
                <h4 style={{ fontSize: "1.125rem", fontWeight: 700, color: "var(--text-1)", lineHeight: 1.3 }}>
                  {selectedNode.name}
                </h4>
              </div>

              <div
                className="p-3 rounded-lg space-y-1 text-xs"
                style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
              >
                <div className="flex justify-between">
                  <span className="text-slate-500">Degree (Connections):</span>
                  <span className="font-semibold">{selectedNode.degree || 1}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Corpus Mentions:</span>
                  <span className="font-semibold">{(selectedNode.paper_ids || []).length} papers</span>
                </div>
              </div>

              {/* Related Papers */}
              {(selectedNode.paper_ids || []).length > 0 && (
                <div className="space-y-2">
                  <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-3)" }}>
                    PAPERS WITH THIS CONCEPT:
                  </div>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                    {selectedNode.paper_ids.map((pid: string) => (
                      <Link
                        key={pid}
                        to={`/papers/${pid}`}
                        className="block p-2 rounded text-xs hover:bg-teal-50 transition border border-transparent hover:border-teal-200"
                        style={{ background: "var(--surface-2)" }}
                      >
                        <div className="font-medium text-teal-700 flex items-center justify-between">
                          <span>Paper ID: {pid}</span>
                          <ExternalLink style={{ width: "0.75rem", height: "0.75rem" }} />
                        </div>
                      </Link>
                    ))}
                  </div>
                </div>
              )}

              <div className="pt-2 border-t border-slate-200/60 space-y-2">
                <button
                  className="btn-primary w-full text-xs justify-center"
                  onClick={() => navigate(`/search?q=${encodeURIComponent(selectedNode.name)}&mode=hybrid`)}
                >
                  <Search style={{ width: "0.875rem", height: "0.875rem" }} />
                  Search Literature for Entity
                </button>
                <button
                  className="btn-secondary w-full text-xs justify-center"
                  onClick={() => navigate(`/assistant?q=${encodeURIComponent(`What role does ${selectedNode.name} play according to current literature?`)}`)}
                >
                  <Sparkles style={{ width: "0.875rem", height: "0.875rem" }} />
                  Query Assistant
                </button>
              </div>
            </div>
          ) : selectedEdge ? (
            <div className="space-y-3 animate-in">
              <span className="badge badge-purple">CO-OCCURRENCE EDGE</span>
              <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--text-1)" }}>
                Co-occurrence Weight: {selectedEdge.weight}
              </div>
              <p style={{ fontSize: "0.75rem", color: "var(--text-2)" }}>
                Both concepts co-occur across {selectedEdge.evidence_paper_ids?.length || 0} indexed publications.
              </p>
              <div className="space-y-1">
                {(selectedEdge.evidence_paper_ids || []).map((pid: string) => (
                  <Link
                    key={pid}
                    to={`/papers/${pid}`}
                    className="block p-2 rounded text-xs text-teal-700 hover:underline"
                    style={{ background: "var(--surface-2)" }}
                  >
                    View Paper {pid}
                  </Link>
                ))}
              </div>
            </div>
          ) : (
            <div className="py-8 text-center text-slate-400 space-y-2">
              <Network style={{ width: "2rem", height: "2rem", margin: "0 auto", color: "var(--text-3)" }} />
              <div style={{ fontSize: "0.8125rem", color: "var(--text-2)" }}>
                Click on any node or edge on the canvas to inspect co-occurrences, mentions, and source publications.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
