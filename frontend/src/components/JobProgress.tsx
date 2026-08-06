"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

export default function JobProgress({ paperId }: { paperId: string }) {
  const queryClient = useQueryClient();
  const { data: jobs } = useQuery({
    queryKey: ["jobs", paperId],
    queryFn: () => api.paperJobs(paperId),
    refetchInterval: (query) =>
      query.state.data?.some((j) => j.status === "queued" || j.status === "running")
        ? 1200
        : false,
  });

  const cancel = useMutation({
    mutationFn: (jobId: string) => api.cancelJob(jobId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["jobs", paperId] }),
  });

  const active = jobs?.find((j) => j.status === "queued" || j.status === "running");
  if (!active) return null;

  return (
    <div className="rounded-xl border border-edge bg-surface-raised p-4">
      <div className="flex items-center justify-between gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium">{active.message || "Queued…"}</span>
            <span className="text-ink-muted">{Math.round(active.progress * 100)}%</span>
          </div>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-edge">
            <div
              className="h-full rounded-full bg-accent transition-all duration-500"
              style={{ width: `${Math.max(2, active.progress * 100)}%` }}
            />
          </div>
        </div>
        <button
          onClick={() => cancel.mutate(active.id)}
          className="shrink-0 rounded-lg border border-edge px-3 py-1.5 text-xs text-ink-muted hover:bg-red-500/10 hover:text-red-500"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
