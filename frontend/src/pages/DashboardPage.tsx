import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  BookMarked,
  Brain,
  FileText,
  FlaskConical,
  ImageIcon,
  Layers,
  Search,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { api } from "../services/api";

function StatCard({
  icon: Icon,
  label,
  value,
  color = "teal",
}: {
  icon: any;
  label: string;
  value: number | string;
  color?: "teal" | "navy" | "purple" | "emerald";
}) {
  const colors = {
    teal: { bg: "#ccfbf1", fg: "#0d9488", iconBg: "#0d9488" },
    navy: { bg: "#dbeafe", fg: "#1e40af", iconBg: "#1e40af" },
    purple: { bg: "#ede9fe", fg: "#6d28d9", iconBg: "#6d28d9" },
    emerald: { bg: "#dcfce7", fg: "#15803d", iconBg: "#16a34a" },
  };
  const c = colors[color];

  return (
    <div className="stat-card animate-in">
      <div className="flex items-start justify-between">
        <div>
          <div
            style={{
              fontSize: "0.75rem",
              fontWeight: 600,
              color: "var(--text-3)",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              marginBottom: "0.375rem",
            }}
          >
            {label}
          </div>
          <div
            style={{
              fontSize: "2rem",
              fontWeight: 800,
              color: c.fg,
              lineHeight: 1,
            }}
          >
            {value?.toLocaleString?.() ?? value}
          </div>
        </div>
        <div
          style={{
            width: 40,
            height: 40,
            borderRadius: 10,
            background: c.iconBg,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <Icon size={20} color="white" />
        </div>
      </div>
    </div>
  );
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload?.length) {
    return (
      <div
        style={{
          background: "white",
          border: "1px solid var(--border)",
          borderRadius: 8,
          padding: "0.5rem 0.875rem",
          fontSize: "0.8rem",
          boxShadow: "0 4px 16px rgb(0 0 0 / 0.12)",
        }}
      >
        <div style={{ fontWeight: 600, color: "var(--navy)" }}>{label}</div>
        <div style={{ color: "var(--teal)" }}>{payload[0].value} papers</div>
      </div>
    );
  }
  return null;
};

export default function DashboardPage() {
  const [stats, setStats] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .dashboardStats()
      .then(setStats)
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div
        className="card p-6"
        style={{ color: "#991b1b", background: "#fee2e2" }}
      >
        <strong>Dashboard error:</strong> {error}
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="space-y-4">
        <div style={{ height: 32, background: "var(--border)", borderRadius: 8 }} className="animate-pulse-soft" />
        <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(4, 1fr)" }}>
          {[...Array(4)].map((_, i) => (
            <div key={i} style={{ height: 96, background: "var(--border)", borderRadius: 12 }} className="animate-pulse-soft" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in">
      {/* Hero header */}
      <div
        style={{
          background: "linear-gradient(135deg, var(--navy) 0%, #1a3461 60%, #0d4f5c 100%)",
          borderRadius: "1rem",
          padding: "2rem",
          color: "white",
          position: "relative",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundImage:
              "radial-gradient(ellipse at 70% 50%, rgba(13,148,136,0.25) 0%, transparent 60%)",
            pointerEvents: "none",
          }}
        />
        <div style={{ position: "relative" }}>
          <div
            style={{
              fontSize: "0.75rem",
              fontWeight: 700,
              letterSpacing: "0.1em",
              color: "rgba(255,255,255,0.6)",
              textTransform: "uppercase",
              marginBottom: "0.375rem",
            }}
          >
            Multimodal Disease Research Intelligence Explorer
          </div>
          <h1 className="page-title" style={{ color: "white", fontSize: "1.875rem" }}>
            Research Dashboard
          </h1>
          <p style={{ color: "rgba(255,255,255,0.7)", marginTop: "0.5rem", fontSize: "0.9rem", maxWidth: "520px" }}>
            Discover scientific literature through natural language search, semantic retrieval, image analysis, and AI-powered research assistance.
          </p>
          <div className="flex gap-3" style={{ marginTop: "1.25rem" }}>
            <Link to="/search" className="btn-primary">
              <Search size={15} /> Literature Search
            </Link>
            <Link
              to="/image"
              className="btn-secondary"
              style={{ background: "rgba(255,255,255,0.12)", border: "1.5px solid rgba(255,255,255,0.3)", color: "white" }}
            >
              <ImageIcon size={15} /> Image Explorer
            </Link>
          </div>
        </div>
      </div>

      {/* Stat cards */}
      <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))" }}>
        <StatCard icon={FileText} label="Indexed Papers" value={stats.total_papers} color="teal" />
        <StatCard icon={Brain} label="Biomedical Concepts" value={stats.indexed_concepts} color="navy" />
        <StatCard icon={BookMarked} label="Saved Papers" value={stats.saved_papers} color="purple" />
        <StatCard icon={Layers} label="Popular Topics" value={stats.popular_topics?.length || 0} color="emerald" />
      </div>

      {/* Charts row */}
      <div className="grid gap-4" style={{ gridTemplateColumns: "1fr 1fr" }}>
        {/* Publication trend */}
        <div className="card p-5">
          <div className="flex items-center gap-2" style={{ marginBottom: "1rem" }}>
            <TrendingUp size={16} style={{ color: "var(--teal)" }} />
            <h3 style={{ fontWeight: 600, fontSize: "0.95rem" }}>Publication Trends</h3>
          </div>
          <div style={{ height: 200 }}>
            {(stats.publication_trends || []).length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.publication_trends} barSize={28}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="year" tick={{ fontSize: 11, fill: "var(--text-3)" }} axisLine={false} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "var(--text-3)" }} axisLine={false} tickLine={false} />
                  <Tooltip content={<CustomTooltip />} cursor={{ fill: "rgba(13,148,136,0.06)" }} />
                  <Bar dataKey="count" fill="var(--teal)" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty-state" style={{ height: "100%" }}>
                <TrendingUp size={28} />
                <p>No trend data yet</p>
              </div>
            )}
          </div>
        </div>

        {/* Popular topics */}
        <div className="card p-5">
          <div className="flex items-center gap-2" style={{ marginBottom: "1rem" }}>
            <FlaskConical size={16} style={{ color: "var(--teal)" }} />
            <h3 style={{ fontWeight: 600, fontSize: "0.95rem" }}>Top Research Topics</h3>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {(stats.popular_topics || []).slice(0, 6).map((t: any, i: number) => {
              const max = stats.popular_topics[0]?.count || 1;
              const pct = Math.round((t.count / max) * 100);
              return (
                <div key={t.topic}>
                  <div className="flex justify-between" style={{ fontSize: "0.8rem", marginBottom: "0.2rem" }}>
                    <span style={{ fontWeight: 500, color: "var(--text-1)" }}>{t.topic}</span>
                    <span style={{ color: "var(--text-3)" }}>{t.count}</span>
                  </div>
                  <div style={{ background: "var(--border)", borderRadius: 4, height: 6 }}>
                    <div
                      style={{
                        width: `${pct}%`,
                        height: "100%",
                        borderRadius: 4,
                        background: i === 0 ? "var(--teal)" : i === 1 ? "var(--accent)" : "#f59e0b",
                        transition: "width 0.6s ease",
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* History row */}
      <div className="grid gap-4" style={{ gridTemplateColumns: "1fr 1fr" }}>
        {/* Recent searches */}
        <div className="card p-5">
          <div className="flex items-center gap-2" style={{ marginBottom: "1rem" }}>
            <Search size={16} style={{ color: "var(--teal)" }} />
            <h3 style={{ fontWeight: 600, fontSize: "0.95rem" }}>Recent Searches</h3>
          </div>
          {(stats.recent_searches || []).length === 0 ? (
            <div className="empty-state" style={{ padding: "1.5rem" }}>
              <Search size={24} />
              <p style={{ fontSize: "0.85rem" }}>No searches yet</p>
              <Link to="/search" className="btn-primary" style={{ marginTop: "0.25rem" }}>
                Start searching
              </Link>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.375rem" }}>
              {(stats.recent_searches || []).map((s: any, i: number) => (
                <Link
                  key={i}
                  to={`/search?q=${encodeURIComponent(s.query)}`}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "0.5rem 0.625rem",
                    borderRadius: 6,
                    background: "var(--surface-2)",
                    textDecoration: "none",
                    transition: "background 0.15s",
                    fontSize: "0.85rem",
                  }}
                  onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = "var(--teal-pale)"; }}
                  onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = "var(--surface-2)"; }}
                >
                  <span style={{ color: "var(--teal)", fontWeight: 500, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {s.query}
                  </span>
                  <span className="badge badge-teal" style={{ marginLeft: "0.5rem", flexShrink: 0 }}>
                    {s.mode}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Recently viewed */}
        <div className="card p-5">
          <div className="flex items-center gap-2" style={{ marginBottom: "1rem" }}>
            <FileText size={16} style={{ color: "var(--teal)" }} />
            <h3 style={{ fontWeight: 600, fontSize: "0.95rem" }}>Recently Viewed</h3>
          </div>
          {(stats.recently_viewed || []).length === 0 ? (
            <div className="empty-state" style={{ padding: "1.5rem" }}>
              <FileText size={24} />
              <p style={{ fontSize: "0.85rem" }}>No papers viewed yet</p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.375rem" }}>
              {(stats.recently_viewed || []).map((v: any) => (
                <Link
                  key={v.paper_id}
                  to={`/papers/${v.paper_id}`}
                  style={{
                    display: "block",
                    padding: "0.5rem 0.625rem",
                    borderRadius: 6,
                    background: "var(--surface-2)",
                    textDecoration: "none",
                    fontSize: "0.85rem",
                    color: "var(--teal)",
                    fontWeight: 500,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    transition: "background 0.15s",
                  }}
                  onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = "var(--teal-pale)"; }}
                  onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = "var(--surface-2)"; }}
                >
                  {v.title}
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Quick actions */}
      <div className="card p-5">
        <h3 style={{ fontWeight: 600, fontSize: "0.95rem", marginBottom: "1rem" }}>Quick Actions</h3>
        <div className="flex flex-wrap gap-3">
          {[
            { to: "/assistant", icon: Sparkles, label: "Ask a Research Question", desc: "Extractive RAG with citations" },
            { to: "/compare", icon: GitCompare, label: "Compare Papers", desc: "Side-by-side structured comparison" },
            { to: "/gaps", icon: HelpCircle, label: "Research Gaps", desc: "Discover underexplored topics" },
            { to: "/graph", icon: Network, label: "Knowledge Graph", desc: "Explore biomedical entities" },
          ].map(({ to, icon: Icon, label, desc }) => (
            <Link
              key={to}
              to={to}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.75rem",
                padding: "0.75rem 1rem",
                borderRadius: 8,
                border: "1.5px solid var(--border)",
                textDecoration: "none",
                background: "var(--surface-2)",
                flex: "1 1 200px",
                transition: "border-color 0.15s, background 0.15s",
              }}
              onMouseEnter={(e) => {
                const el = e.currentTarget as HTMLElement;
                el.style.borderColor = "var(--teal)";
                el.style.background = "var(--teal-pale)";
              }}
              onMouseLeave={(e) => {
                const el = e.currentTarget as HTMLElement;
                el.style.borderColor = "var(--border)";
                el.style.background = "var(--surface-2)";
              }}
            >
              <div
                style={{
                  width: 36,
                  height: 36,
                  borderRadius: 8,
                  background: "var(--teal)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                <Icon size={16} color="white" />
              </div>
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.85rem", color: "var(--navy)" }}>{label}</div>
                <div style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>{desc}</div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}

// Missing imports for quick actions icons
function GitCompare({ size, color }: any) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color || "currentColor"} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/>
      <polyline points="15 9 18 6 21 9"/><polyline points="9 15 6 18 3 15"/>
    </svg>
  );
}
function HelpCircle({ size, color }: any) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color || "currentColor"} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>
    </svg>
  );
}
function Network({ size, color }: any) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color || "currentColor"} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/>
      <path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/>
    </svg>
  );
}
