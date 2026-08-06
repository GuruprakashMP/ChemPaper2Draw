"use client";

/* eslint-disable @next/next/no-img-element */

import { useMutation, useQueryClient } from "@tanstack/react-query";
import dynamic from "next/dynamic";
import { useState } from "react";
import { exportStructureUrl, fileUrl, api } from "@/lib/api";
import type { Structure } from "@/lib/types";
import type { KetcherHandle } from "./KetcherEditor";

// Ketcher touches window/document; it must never render on the server.
const KetcherEditor = dynamic(() => import("./KetcherEditor"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[560px] items-center justify-center rounded-lg border border-edge text-sm text-ink-muted">
      Loading editor…
    </div>
  ),
});

const EXPORT_FORMATS = ["cdxml", "mol", "sdf", "smi", "inchi", "png", "svg"] as const;

type Tab = "preview" | "edit" | "data";

export default function StructureModal({
  structure,
  onClose,
}: {
  structure: Structure;
  onClose: () => void;
}) {
  const [tab, setTab] = useState<Tab>("preview");
  const [handle, setHandle] = useState<KetcherHandle | null>(null);
  const [label, setLabel] = useState(structure.label ?? "");
  const [saveError, setSaveError] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const save = useMutation({
    mutationFn: async () => {
      const payload: { molblock?: string; label?: string } = {};
      if (tab === "edit" && handle) {
        payload.molblock = await handle.getMolfile();
      }
      if (label !== (structure.label ?? "")) {
        payload.label = label;
      }
      if (!payload.molblock && payload.label === undefined) return structure;
      return api.updateStructure(structure.id, payload);
    },
    onSuccess: () => {
      setSaveError(null);
      queryClient.invalidateQueries({ queryKey: ["structures", structure.paper_id] });
      onClose();
    },
    onError: (err: Error) => setSaveError(err.message),
  });

  const canEditMolecule = structure.recognition_status !== "unrecognized" || true;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-edge bg-surface-raised shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-edge px-5 py-3">
          <div className="flex items-center gap-3">
            <input
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              placeholder={`Structure ${structure.index}`}
              className="rounded-lg border border-edge bg-surface px-2 py-1 text-sm font-medium focus:border-accent focus:outline-none"
            />
            <span className="text-xs text-ink-faint">page {structure.page_number}</span>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            className="rounded-lg p-1.5 text-ink-muted hover:bg-surface"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18 6 6 18M6 6l12 12" strokeLinecap="round" />
            </svg>
          </button>
        </div>

        <div className="flex gap-1 border-b border-edge px-5 pt-2">
          {(["preview", "edit", "data"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-t-lg px-3 py-1.5 text-sm capitalize ${
                tab === t
                  ? "border border-b-0 border-edge bg-surface-raised font-medium text-accent"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              {t === "edit" ? "Edit molecule" : t}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {tab === "preview" && (
            <div className="space-y-4">
              <div className="rounded-lg bg-white p-3">
                <img
                  src={fileUrl(structure.image_path)}
                  alt="Extracted structure crop"
                  className="mx-auto max-h-[380px] object-contain"
                />
              </div>
              <p className="text-xs text-ink-faint">
                Original crop from the paper
                {structure.engine && ` — recognized by ${structure.engine}`}
                {structure.confidence != null &&
                  ` (${Math.round(structure.confidence * 100)}% confidence)`}
              </p>
              {structure.recognition_status === "unrecognized" && (
                <p className="rounded-lg bg-amber-500/10 px-3 py-2 text-sm text-amber-600 dark:text-amber-400">
                  No recognition engine was available when this paper was processed.
                  You can still draw the molecule yourself in the &quot;Edit molecule&quot; tab —
                  or install MolScribe/DECIMER on the backend for automatic recognition.
                </p>
              )}
            </div>
          )}

          {tab === "edit" && canEditMolecule && (
            <KetcherEditor
              initialMolblock={structure.molblock}
              initialSmiles={structure.smiles}
              onReady={setHandle}
            />
          )}

          {tab === "data" && (
            <dl className="grid grid-cols-1 gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
              {[
                ["Formula", structure.formula],
                ["Molecular weight", structure.mol_weight?.toFixed(2)],
                ["Atoms", structure.num_atoms],
                ["Bonds", structure.num_bonds],
                ["InChIKey", structure.inchikey],
                ["Engine", structure.engine],
              ].map(([key, value]) => (
                <div key={key as string}>
                  <dt className="text-xs uppercase tracking-wide text-ink-faint">{key}</dt>
                  <dd className="mt-0.5 break-all">{value ?? "—"}</dd>
                </div>
              ))}
              <div className="sm:col-span-2">
                <dt className="text-xs uppercase tracking-wide text-ink-faint">SMILES</dt>
                <dd className="mt-0.5 break-all font-mono text-xs">{structure.smiles ?? "—"}</dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-xs uppercase tracking-wide text-ink-faint">InChI</dt>
                <dd className="mt-0.5 break-all font-mono text-xs">{structure.inchi ?? "—"}</dd>
              </div>
              {structure.validation_issues?.length ? (
                <div className="sm:col-span-2">
                  <dt className="text-xs uppercase tracking-wide text-ink-faint">
                    Validation notes
                  </dt>
                  <dd className="mt-0.5 text-xs text-amber-600 dark:text-amber-400">
                    {structure.validation_issues.join("; ")}
                  </dd>
                </div>
              ) : null}
            </dl>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-edge px-5 py-3">
          <div className="flex flex-wrap gap-1.5">
            {EXPORT_FORMATS.map((fmt) => (
              <a
                key={fmt}
                href={
                  structure.smiles || structure.molblock
                    ? exportStructureUrl(structure.id, fmt)
                    : undefined
                }
                aria-disabled={!structure.smiles && !structure.molblock}
                className={`rounded-lg border border-edge px-2.5 py-1 text-xs uppercase ${
                  structure.smiles || structure.molblock
                    ? "text-ink-muted hover:border-accent hover:text-accent"
                    : "cursor-not-allowed opacity-40"
                }`}
              >
                {fmt}
              </a>
            ))}
          </div>
          <div className="flex items-center gap-3">
            {saveError && <span className="text-xs text-red-500">{saveError}</span>}
            <button
              onClick={() => save.mutate()}
              disabled={save.isPending}
              className="rounded-lg bg-accent px-4 py-1.5 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50"
            >
              {save.isPending ? "Saving…" : "Save changes"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
