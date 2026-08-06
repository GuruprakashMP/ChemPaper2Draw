export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function statusColor(status: string): string {
  switch (status) {
    case "completed":
    case "recognized":
      return "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400";
    case "processing":
    case "running":
    case "queued":
      return "bg-sky-500/15 text-sky-600 dark:text-sky-400";
    case "failed":
    case "invalid":
      return "bg-red-500/15 text-red-600 dark:text-red-400";
    default:
      return "bg-zinc-500/15 text-zinc-600 dark:text-zinc-400";
  }
}
