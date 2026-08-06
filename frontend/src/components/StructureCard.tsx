"use client";

/* eslint-disable @next/next/no-img-element */

import { fileUrl } from "@/lib/api";
import type { Structure } from "@/lib/types";
import { statusColor } from "@/lib/utils";

export default function StructureCard({
  structure,
  onOpen,
}: {
  structure: Structure;
  onOpen: (structure: Structure) => void;
}) {
  return (
    <button
      onClick={() => onOpen(structure)}
      className="group flex flex-col overflow-hidden rounded-xl border border-edge bg-surface-raised text-left transition-shadow hover:shadow-md"
    >
      <div className="relative aspect-[4/3] w-full bg-white p-2">
        <img
          src={fileUrl(structure.image_path)}
          alt={structure.label || `Structure ${structure.index}`}
          className="h-full w-full object-contain"
          loading="lazy"
        />
        {structure.duplicate_of && (
          <span className="absolute left-2 top-2 rounded bg-amber-500/90 px-1.5 py-0.5 text-[10px] font-medium text-white">
            duplicate
          </span>
        )}
        {structure.edited && (
          <span className="absolute right-2 top-2 rounded bg-accent/90 px-1.5 py-0.5 text-[10px] font-medium text-white">
            edited
          </span>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-1 border-t border-edge p-3">
        <div className="flex items-center justify-between gap-2">
          <span className="truncate text-sm font-medium">
            {structure.label || `Structure ${structure.index}`}
          </span>
          <span
            className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium ${statusColor(structure.recognition_status)}`}
          >
            {structure.recognition_status}
          </span>
        </div>
        <div className="flex flex-wrap gap-x-3 text-xs text-ink-muted">
          <span>page {structure.page_number}</span>
          {structure.formula && <span>{structure.formula}</span>}
          {structure.mol_weight != null && <span>{structure.mol_weight.toFixed(1)} g/mol</span>}
          {structure.confidence != null && (
            <span>{Math.round(structure.confidence * 100)}% conf.</span>
          )}
        </div>
        {structure.smiles && (
          <code className="truncate text-[11px] text-ink-faint">{structure.smiles}</code>
        )}
      </div>
    </button>
  );
}
