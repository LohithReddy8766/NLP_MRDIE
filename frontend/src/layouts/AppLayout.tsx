import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  ChevronLeft,
  ChevronRight,
  GitCompare,
  HelpCircle,
  ImageIcon,
  LayoutDashboard,
  Library,
  Menu,
  Microscope,
  Network,
  Search,
  Settings,
  Sparkles,
  X,
} from "lucide-react";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/search", label: "Literature Search", icon: Search },
  { to: "/image", label: "Image Explorer", icon: ImageIcon },
  { to: "/assistant", label: "Research Assistant", icon: Sparkles },
  { to: "/compare", label: "Compare Papers", icon: GitCompare },
  { to: "/graph", label: "Knowledge Graph", icon: Network },
  { to: "/gaps", label: "Research Gaps", icon: HelpCircle },
  { to: "/library", label: "My Library", icon: Library },
  { to: "/settings", label: "Settings", icon: Settings },
];

function NavItems({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  return (
    <>
      {nav.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
          title={collapsed ? label : undefined}
          onClick={onNavigate}
          className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}
          style={{
            marginBottom: "4px",
            justifyContent: collapsed ? "center" : "flex-start",
            paddingTop: "0.6rem",
            paddingBottom: "0.6rem",
            paddingRight: collapsed ? "0.5rem" : "0.75rem",
            paddingLeft: collapsed ? "0.5rem" : "0.75rem",
          }}
        >
          <Icon size={18} style={{ flexShrink: 0 }} />
          {!collapsed && (
            <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {label}
            </span>
          )}
        </NavLink>
      ))}
    </>
  );
}

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="app-shell" style={{ background: "var(--surface-2)" }}>
      <aside
        className="app-sidebar sidebar-desktop"
        style={{
          width: collapsed ? "72px" : "244px",
          minWidth: collapsed ? "72px" : "244px",
          background: "white",
          borderRight: "1px solid var(--border)",
          minHeight: "100vh",
          transition: "width 0.2s ease, min-width 0.2s ease",
          position: "sticky",
          top: 0,
          height: "100vh",
          overflow: "hidden",
          flexDirection: "column",
          zIndex: 20,
          flexShrink: 0,
        }}
      >
        <div
          style={{
            padding: collapsed ? "1rem 0.5rem" : "1.25rem 1rem",
            borderBottom: "1px solid var(--border)",
            overflow: "hidden",
            whiteSpace: "nowrap",
            minHeight: "72px",
            display: "flex",
            alignItems: "center",
          }}
        >
          <div
            className="flex items-center gap-3"
            style={{ width: "100%", justifyContent: collapsed ? "center" : "flex-start" }}
          >
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: 8,
                background: "linear-gradient(135deg, var(--teal) 0%, var(--accent) 100%)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                flexShrink: 0,
              }}
            >
              <Microscope size={19} color="white" />
            </div>
            {!collapsed && (
              <div style={{ overflow: "hidden" }}>
                <div
                  style={{
                    fontSize: "0.65rem",
                    fontWeight: 700,
                    letterSpacing: "0.1em",
                    color: "var(--teal)",
                    textTransform: "uppercase",
                  }}
                >
                  MDRIE
                </div>
                <div
                  style={{
                    fontSize: "0.825rem",
                    fontWeight: 700,
                    color: "var(--navy)",
                    lineHeight: 1.2,
                  }}
                >
                  Disease Research
                  <br />
                  Intelligence
                </div>
              </div>
            )}
          </div>
        </div>

        <nav
          style={{
            flex: 1,
            padding: collapsed ? "0.75rem 0.5rem" : "0.75rem",
            overflowY: "auto",
            overflowX: "hidden",
          }}
        >
          <NavItems collapsed={collapsed} />
        </nav>

        <div
          style={{
            padding: "0.75rem",
            borderTop: "1px solid var(--border)",
            background: "var(--surface)",
          }}
        >
          {!collapsed && (
            <p
              style={{
                fontSize: "0.65rem",
                color: "var(--text-3)",
                marginBottom: "0.5rem",
                lineHeight: 1.4,
                textAlign: "left",
              }}
            >
              Research &amp; education platform — live literature plus NLP analysis.
            </p>
          )}
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="btn-ghost"
            style={{ width: "100%", justifyContent: "center" }}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <div
          className="md:hidden"
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15,23,42,0.35)",
            zIndex: 40,
          }}
          onClick={() => setMobileOpen(false)}
        >
          <aside
            className="app-sidebar"
            style={{
              width: 244,
              height: "100%",
              background: "white",
              display: "flex",
              flexDirection: "column",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ padding: "1rem", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong style={{ color: "var(--navy)" }}>MDRIE</strong>
              <button className="btn-ghost" onClick={() => setMobileOpen(false)}>
                <X size={16} />
              </button>
            </div>
            <nav style={{ padding: "0.75rem", flex: 1 }}>
              <NavItems collapsed={false} onNavigate={() => setMobileOpen(false)} />
            </nav>
          </aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0" style={{ minHeight: "100vh" }}>
        <div
          className="md:hidden"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.75rem",
            padding: "0.75rem 1rem",
            background: "white",
            borderBottom: "1px solid var(--border)",
          }}
        >
          <button className="btn-ghost" onClick={() => setMobileOpen(true)} aria-label="Open navigation">
            <Menu size={18} />
          </button>
          <span style={{ fontWeight: 700, color: "var(--navy)" }}>MDRIE</span>
        </div>
        <main
          style={{
            flex: 1,
            padding: "1.5rem 1.75rem 2rem",
            width: "100%",
            maxWidth: "1280px",
            margin: "0",
            minWidth: 0,
          }}
        >
          <Outlet />
        </main>
      </div>
    </div>
  );
}
