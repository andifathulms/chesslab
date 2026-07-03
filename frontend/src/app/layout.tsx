import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "ChessLab — Chess Meta Analytics",
  description:
    "How chess openings trend over time, what works at each rating, and where players blunder most — powered by Lichess data.",
};

const NAV = [
  { href: "/", label: "Home" },
  { href: "/trends", label: "Trends" },
  { href: "/meta", label: "Meta" },
  { href: "/blunders", label: "Blunders" },
  { href: "/player", label: "Player" },
  { href: "/pulse", label: "Pulse" },
];

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <header className="border-b border-line bg-surface">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
            <Link href="/" className="flex items-center gap-2">
              <span className="text-2xl">♟</span>
              <span className="text-lg font-bold text-text-primary">
                ChessLab
              </span>
            </Link>
            <nav className="flex gap-5 text-sm font-medium text-text-secondary">
              {NAV.map((n) => (
                <Link key={n.href} href={n.href} className="hover:text-text-primary">
                  {n.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
        <footer className="mx-auto max-w-6xl px-4 py-8 text-xs text-text-muted">
          ChessLab — meta-level chess analytics powered by Lichess open data.
        </footer>
      </body>
    </html>
  );
}
