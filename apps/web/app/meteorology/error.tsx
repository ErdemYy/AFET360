"use client";

import Link from "next/link";

export default function ErrorBoundary({ reset }: { reset: () => void }) {
  return <main className="meteorology met-recovery">
    <h1>Meteoroloji araştırmaları · Meteorology research</h1>
    <p>Görünüm yüklenemedi. The workspace could not load.</p>
    <button onClick={reset}>Yeniden dene · Retry</button>
    <Link href="/">Ana harita · Main map</Link>
  </main>;
}
