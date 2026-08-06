"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useMemo, useState } from "react";
import { api, exportPaperUrl } from "@/lib/api";
import type { Structure } from "@/lib/types";
import { statusColor } from "@/lib/utils";
import JobProgress from "@/components/JobProgress";
import StructureCard from "@/components/StructureCard";
import StructureModal from "@/components/StructureModal";

const BATCH_FORMATS = [
  { fmt: "zip", label: "Everything (ZIP)" },
  { fmt: "cdxml", label: "ChemDraw (CDXML)" },
  { fmt: "sdf", label: "SDF" },
  { fmt: "smi", label: "SMILES" },
] as const;

export default function PaperPage({ params }: { params: { id: string } }) {
  const paperId = params.id;
  const [query, setQuery] = useState("");
  const [hideDuplicates, setHideDuplicates] = useState(false);
  const [onlyRecognized, setOnlyRecognized] = useState(false);
  const [selected, setSelected] = useState<Structure | null>(null);

  const { data: paper } = useQuery({
    queryKey: ["paper", paperId],
    queryFn: () => api.getPaper(paperId),
    refetchInterval: (q) =>
      q.state.data && (q.state.data.status === "queued" || q.state.data.status === "processing")
        ? 2000
        : false,
  });

  const processing = paper?.status === "queued" || paper?.status === "processing";

  const { data: structures } = useQuery({
    queryKey: ["structures", paperId, query, hideDuplicates, onlyRecognized],
    queryFn: () =>
      api.listStructures(paperId, {
        q: query || undefined,
        include_duplicates: !hideDuplicates,
        only_recognized: onlyRecognized,
      }),
    refetchInterval: processing ? 2500 : false,
  });

  const exportable = useMemo(
    () => structures?.some((s) => s.recognition_status === "recognized") ?? false,
    [structures],
  );

  if (!paper) {
    return <p className="text-sm text-ink-muted">Loading paper…</p>;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link href="/" className="text-sm text-ink-muted hover:text-ink">
          ← All papers
        </Link>
        <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-2xl font-bold tracking-tight">
              {paper.title || paper.filename}
            </h1>
            <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-sm text-ink-muted">
              {paper.authors && <span className="line-clamp-1">{paper.authors}</span>}
              {paper.year && <span>{paper.year}</span>}
              {paper.doi && (
                <a
                  href={`https://doi.org/${paper.doi}`}
                  target="_blank"
                  rel="noreferrer"
                  className="text-accent hover:underline"
                >
                  {paper.doi}
                </a>
              )}
              <span>{paper.page_count} pages</span>
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium capitalize ${statusColor(paper.status)}`}
              >
                {paper.status}
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {BATCH_FORMATS.map(({ fmt, label }) => (
              <a
                key={fmt}
                href={exportable ? exportPaperUrl(paperId, fmt, hideDuplicates) : undefined}
                aria-disabled={!exportable}
                title={
                  exportable
                    ? undefined
                    : "Export needs at least one recognized structure"
                }
                className={`rounded-lg border border-edge px-3 py-1.5 text-sm ${
                  exportable
                    ? "hover:border-accent hover:text-accent"
                    : "cursor-not-allowed opacity-40"
                }`}
              >
                {label}
              </a>
            ))}
          </div>
        </div>
        {paper.error && (
          <p className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-400">
            {paper.error}
          </p>
        )}
      </div>

      <JobProgress paperId={paperId} />

      <div className="flex flex-wrap items-center gap-3">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search SMILES, formula, label…"
          className="w-full max-w-xs rounded-lg border border-edge bg-surface-raised px-3 py-1.5 text-sm focus:border-accent focus:outline-none"
        />
        <label className="flex items-center gap-1.5 text-sm text-ink-muted">
          <input
            type="checkbox"
            checked={hideDuplicates}
            onChange={(e) => setHideDuplicates(e.target.checked)}
            className="accent-[rgb(var(--accent))]"
          />
          Hide duplicates
        </label>
        <label className="flex items-center gap-1.5 text-sm text-ink-muted">
          <input
            type="checkbox"
            checked={onlyRecognized}
            onChange={(e) => setOnlyRecognized(e.target.checked)}
            className="accent-[rgb(var(--accent))]"
          />
          Only recognized
        </label>
        {structures && (
          <span className="ml-auto text-sm text-ink-faint">
            {structures.length} structure{structures.length === 1 ? "" : "s"}
          </span>
        )}
      </div>

      {structures?.length ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {structures.map((structure) => (
            <StructureCard key={structure.id} structure={structure} onOpen={setSelected} />
          ))}
        </div>
      ) : (
        <p className="rounded-xl border border-dashed border-edge p-8 text-center text-sm text-ink-muted">
          {processing
            ? "Structures will appear here as pages are scanned…"
            : "No structures found for this filter."}
        </p>
      )}

      {selected && (
        <StructureModal structure={selected} onClose={() => setSelected(null)} />
      )}
    </div>
  );
}
