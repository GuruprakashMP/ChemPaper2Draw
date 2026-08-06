/** Mirrors backend/app/api/schemas.py */

export type PaperStatus = "queued" | "processing" | "completed" | "failed" | "cancelled";
export type JobStatus = "queued" | "running" | "completed" | "failed" | "cancelled";
export type RecognitionStatus = "recognized" | "unrecognized" | "invalid";

export interface Paper {
  id: string;
  filename: string;
  status: PaperStatus;
  error: string | null;
  title: string | null;
  authors: string | null;
  doi: string | null;
  year: number | null;
  page_count: number;
  file_size: number;
  created_at: string;
  structure_count: number;
  recognized_count: number;
}

export interface Page {
  id: string;
  number: number;
  image_path: string;
  width: number;
  height: number;
}

export interface PaperDetail extends Paper {
  pages: Page[];
}

export interface Structure {
  id: string;
  paper_id: string;
  index: number;
  page_number: number;
  bbox: Record<string, number> | null;
  image_path: string;
  engine: string | null;
  confidence: number | null;
  smiles: string | null;
  molblock: string | null;
  inchi: string | null;
  inchikey: string | null;
  formula: string | null;
  mol_weight: number | null;
  num_atoms: number | null;
  num_bonds: number | null;
  recognition_status: RecognitionStatus;
  validation_issues: string[] | null;
  edited: boolean;
  label: string | null;
  duplicate_of: string | null;
}

export interface Job {
  id: string;
  paper_id: string;
  status: JobStatus;
  progress: number;
  message: string | null;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface UploadResult {
  papers: Paper[];
  job_ids: string[];
}

export interface Health {
  status: string;
  version: string;
  rdkit_version: string;
  detector: string;
  recognition_engines: Record<string, boolean>;
}
