"use client";

/**
 * Ketcher (EPAM's open-source structure editor) embedded client-side only.
 * The standalone service provider runs the Indigo engine in the browser, so
 * no external chemistry server is required.
 */

import { Editor } from "ketcher-react";
import { StandaloneStructServiceProvider } from "ketcher-standalone";
import type { Ketcher } from "ketcher-core";
import { useRef } from "react";
import "ketcher-react/dist/index.css";

const structServiceProvider = new StandaloneStructServiceProvider();

export interface KetcherHandle {
  getMolfile: () => Promise<string>;
}

export default function KetcherEditor({
  initialMolblock,
  initialSmiles,
  onReady,
}: {
  initialMolblock?: string | null;
  initialSmiles?: string | null;
  onReady: (handle: KetcherHandle) => void;
}) {
  const ketcherRef = useRef<Ketcher | null>(null);

  return (
    <div className="ketcher-wrapper overflow-hidden rounded-lg border border-edge">
      <Editor
        staticResourcesUrl=""
        structServiceProvider={structServiceProvider}
        errorHandler={(message) => console.error("Ketcher:", message)}
        onInit={(ketcher: Ketcher) => {
          ketcherRef.current = ketcher;
          const structure = initialMolblock || initialSmiles;
          if (structure) {
            ketcher.setMolecule(structure).catch((err: unknown) => {
              console.error("Could not load structure into Ketcher", err);
            });
          }
          onReady({
            getMolfile: () => ketcher.getMolfile("v2000"),
          });
        }}
      />
    </div>
  );
}
