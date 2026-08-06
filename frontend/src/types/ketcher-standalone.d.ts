// ketcher-standalone ships type definitions but its package.json "exports"
// field does not expose them, so TypeScript cannot resolve the module under
// moduleResolution "bundler". Minimal declaration for the API we use.
declare module "ketcher-standalone" {
  import type { StructServiceProvider } from "ketcher-core";

  export class StandaloneStructServiceProvider implements StructServiceProvider {
    mode: StructServiceProvider["mode"];
    createStructService: StructServiceProvider["createStructService"];
  }
}
