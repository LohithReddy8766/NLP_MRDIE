const SESSION_KEY = "mdre_session_id";

export function getSessionId(): string {
  let id = localStorage.getItem(SESSION_KEY);
  if (!id) {
    id = `session-${crypto.randomUUID()}`;
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      "X-Session-Id": getSessionId(),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string }>("/api/health"),
  dashboardStats: () => request<any>("/api/dashboard/stats"),
  search: (body: unknown) =>
    request<any>("/api/papers/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  literatureSearch: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value === undefined || value === "" || value === null) return;
      qs.set(key, String(value));
    });
    return request<any>(`/api/literature/search?${qs.toString()}`);
  },
  literaturePaper: (id: string) => request<any>(`/api/literature/paper/${encodeURIComponent(id)}`),
  literatureFilters: () => request<any>("/api/literature/filters"),
  literatureAnalyze: (body: unknown) =>
    request<any>("/api/literature/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  getPaper: (id: string) => request<any>(`/api/papers/${id}`),
  summarize: (id: string, force = false) =>
    request<any>(`/api/papers/${id}/summarize${force ? "?force=true" : ""}`, { method: "POST" }),
  getSummary: (id: string) => request<any>(`/api/papers/${id}/summary`),
  ingest: (query: string, max_papers?: number, source: "pubmed" | "europe_pmc" | "all" = "all") =>
    request<any>("/api/papers/ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, max_papers, source }),
    }),
  rebuildIndex: () =>
    request<any>("/api/index/rebuild", {
      method: "POST",
    }),
  ask: (question: string, mode = "hybrid") =>
    request<any>("/api/research/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, mode }),
    }),
  compare: (paper_ids: string[]) =>
    request<any>("/api/research/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ paper_ids }),
    }),
  gaps: (topic?: string) =>
    request<any>("/api/research/gaps", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, k: 5 }),
    }),
  knowledgeGraph: (params?: { entity_type?: string; q?: string }) => {
    const qs = new URLSearchParams();
    if (params?.entity_type) qs.set("entity_type", params.entity_type);
    if (params?.q) qs.set("q", params.q);
    return request<any>(`/api/knowledge-graph?${qs.toString()}`);
  },
  library: () => request<any>("/api/library"),
  bookmark: (paper_id: string, notes?: string, collection_name = "Default") =>
    request<any>("/api/library/bookmarks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ paper_id, notes, collection_name }),
    }),
  removeBookmark: (paper_id: string) =>
    request<any>(`/api/library/bookmarks/${paper_id}`, {
      method: "DELETE",
    }),
  history: () => request<any>("/api/history"),
  analyzeImage: async (file: File, modality: string, researchQuestion?: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("modality", modality);
    if (researchQuestion) form.append("research_question", researchQuestion);
    const res = await fetch("/api/images/analyze", {
      method: "POST",
      headers: { "X-Session-Id": getSessionId() },
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Image analysis failed");
    }
    return res.json();
  },
  imageSearch: (concepts: string[], mode = "hybrid") =>
    request<any>("/api/images/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ concepts, mode }),
    }),
};
