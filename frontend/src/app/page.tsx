import PaperList from "@/components/PaperList";
import UploadDropzone from "@/components/UploadDropzone";

export default function HomePage() {
  return (
    <div className="space-y-10">
      <section className="space-y-3 pt-4 text-center">
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
          Stop redrawing structures from papers
        </h1>
        <p className="mx-auto max-w-2xl text-ink-muted">
          Upload a chemistry paper and ChemPaper2Draw finds every structure,
          converts it into an editable molecule, and exports ChemDraw-ready
          CDXML — plus MOL, SDF, SMILES, InChI, PNG, and SVG.
        </p>
      </section>

      <section>
        <UploadDropzone />
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Your papers</h2>
        <PaperList />
      </section>
    </div>
  );
}
