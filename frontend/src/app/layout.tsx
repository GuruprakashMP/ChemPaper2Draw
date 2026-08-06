import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
import Providers from "./providers";
import ThemeToggle from "@/components/ThemeToggle";

export const metadata: Metadata = {
  title: "ChemPaper2Draw",
  description:
    "Extract every chemical structure from research paper PDFs as editable, ChemDraw-compatible molecules.",
};

const themeInit = `
try {
  const stored = localStorage.getItem("theme");
  const dark = stored ? stored === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  if (dark) document.documentElement.classList.add("dark");
} catch {}
`;

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInit }} />
      </head>
      <body className="min-h-screen">
        <Providers>
          <header className="sticky top-0 z-40 border-b border-edge bg-surface/80 backdrop-blur">
            <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4">
              <Link href="/" className="flex items-center gap-2 font-semibold">
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-accent text-sm font-bold text-white">
                  C2
                </span>
                ChemPaper2Draw
              </Link>
              <nav className="flex items-center gap-3 text-sm text-ink-muted">
                <a
                  href="https://github.com/GuruprakashMP/ChemPaper2Draw"
                  target="_blank"
                  rel="noreferrer"
                  className="hover:text-ink"
                >
                  GitHub
                </a>
                <ThemeToggle />
              </nav>
            </div>
          </header>
          <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
        </Providers>
      </body>
    </html>
  );
}
