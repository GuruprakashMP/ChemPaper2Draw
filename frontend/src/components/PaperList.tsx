"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import type { Paper } from "@/lib/types";
import { formatBytes, formatDate, statusColor } from "@/lib/utils";

function PaperCard({ paper }: { paper: Paper }) {
  const queryClient = useQueryClient();
  const remove = useMutation({
    mutationFn: () => api.deletePaper(paper.id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["papers"] }),
  });

  return (
    <div className="group relative rounded-xl border border-edge bg-surface-raised p-4 transition-shadow hover:shadow-md">
      <Link href={`/papers/${paper.id}`} className="block">
        <div className="flex items-start justify-between gap-2">
          <h3 className="line-clamp-2 pr-6 font-medium">
            {paper.title || paper.filename}
          </h3>
          <span
            className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium capitalize ${statusColor(paper.status)}`}
          >
            {paper.status}
          </span>
        </div>
        <p className="mt-1 line-clamp-1 text-sm text-ink-muted">
          {paper.authors || paper.filename}
        </p>
        <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-faint">
          <span>{paper.page_count} pages</span>
          <span>
            {paper.structure_count} structures
            {paper.recognized_count > 0 && ` (${paper.recognized_count} recognized)`}
          </span>
          <span>{formatBytes(paper.file_size)}</span>
          <span>{formatDate(paper.created_at)}</span>
        </div>
        {paper.error && (
          <p className="mt-2 line-clamp-2 text-xs text-red-500">{paper.error}</p>
        )}
      </Link>
      <button
        aria-label="Delete paper"
        onClick={(e) => {
          e.preventDefault();
          if (confirm(`Delete "${paper.filename}" and all extracted structures?`)) {
            remove.mutate();
          }
        }}
        className="absolute right-3 top-10 rounded p-1 text-ink-faint opacity-0 transition-opacity hover:bg-red-500/10 hover:text-red-500 group-hover:opacity-100"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2m3 0v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" strokeLinecap="round" />
        </svg>
      </button>
    </div>
  );
}

export default function PaperList() {
  const { data: papers, isLoading, error } = useQuery({
    queryKey: ["papers"],
    queryFn: api.listPapers,
    refetchInterval: (query) =>
      query.state.data?.some((p) => p.status === "queued" || p.status === "processing")
        ? 2000
        : false,
  });

  if (isLoading) {
    return <p className="text-sm text-ink-muted">Loading papers…</p>;
  }
  if (error) {
    return (
      <p className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-400">
        Cannot reach the API — is the backend running on port 8000? ({(error as Error).message})
      </p>
    );
  }
  if (!papers?.length) {
    return (
      <p className="text-sm text-ink-muted">
        No papers yet. Upload a PDF above to extract its chemical structures.
      </p>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {papers.map((paper) => (
        <PaperCard key={paper.id} paper={paper} />
      ))}
    </div>
  );
}
