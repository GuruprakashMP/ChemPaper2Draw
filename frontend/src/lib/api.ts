import type {
  Health,
  Job,
  Paper,
  PaperDetail,
  Structure,
  UploadResult,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const API = `${API_BASE}/api/v1`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, init);
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* keep statusText */
    }
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const fileUrl = (path: string) => `${API_BASE}/files/${path}`;

export const exportStructureUrl = (structureId: string, fmt: string) =>
  `${API}/structures/${structureId}/export?fmt=${fmt}`;

export const exportPaperUrl = (paperId: string, fmt: string, uniqueOnly = true) =>
  `${API}/papers/${paperId}/export?fmt=${fmt}&unique_only=${uniqueOnly}`;

export const api = {
  health: () => request<Health>("/health"),

  uploadPapers: (files: File[]) => {
    const form = new FormData();
    files.forEach((file) => form.append("files", file));
    return request<UploadResult>("/papers", { method: "POST", body: form });
  },

  listPapers: () => request<Paper[]>("/papers"),
  getPaper: (id: string) => request<PaperDetail>(`/papers/${id}`),
  deletePaper: (id: string) =>
    request<void>(`/papers/${id}`, { method: "DELETE" }),
  paperJobs: (id: string) => request<Job[]>(`/papers/${id}/jobs`),

  listStructures: (
    paperId: string,
    params: {
      q?: string;
      page_number?: number;
      include_duplicates?: boolean;
      only_recognized?: boolean;
    } = {},
  ) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.page_number) search.set("page_number", String(params.page_number));
    if (params.include_duplicates === false) search.set("include_duplicates", "false");
    if (params.only_recognized) search.set("only_recognized", "true");
    const query = search.toString();
    return request<Structure[]>(
      `/papers/${paperId}/structures${query ? `?${query}` : ""}`,
    );
  },

  getStructure: (id: string) => request<Structure>(`/structures/${id}`),
  updateStructure: (
    id: string,
    payload: { molblock?: string; smiles?: string; label?: string },
  ) =>
    request<Structure>(`/structures/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteStructure: (id: string) =>
    request<void>(`/structures/${id}`, { method: "DELETE" }),

  getJob: (id: string) => request<Job>(`/jobs/${id}`),
  cancelJob: (id: string) =>
    request<Job>(`/jobs/${id}/cancel`, { method: "POST" }),
};
