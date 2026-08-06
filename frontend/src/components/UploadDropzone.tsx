"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useRef, useState } from "react";
import { api } from "@/lib/api";

export default function UploadDropzone() {
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const upload = useMutation({
    mutationFn: (files: File[]) => api.uploadPapers(files),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["papers"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const handleFiles = useCallback(
    (list: FileList | null) => {
      if (!list?.length) return;
      const pdfs = Array.from(list).filter((f) =>
        f.name.toLowerCase().endsWith(".pdf"),
      );
      if (!pdfs.length) {
        setError("Only PDF files are supported.");
        return;
      }
      upload.mutate(pdfs);
    },
    [upload],
  );

  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed p-10 text-center transition-colors ${
          dragging
            ? "border-accent bg-accent-soft/40"
            : "border-edge bg-surface-raised hover:border-accent/60"
        }`}
      >
        <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-ink-faint">
          <path d="M12 16V4m0 0 4 4m-4-4-4 4" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" strokeLinecap="round" />
        </svg>
        <div>
          <p className="font-medium">
            {upload.isPending ? "Uploading…" : "Drop research paper PDFs here"}
          </p>
          <p className="mt-1 text-sm text-ink-muted">
            or click to browse — multiple files supported
          </p>
        </div>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          multiple
          hidden
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>
      {error && (
        <p className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}
    </div>
  );
}
