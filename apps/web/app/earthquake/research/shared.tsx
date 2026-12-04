"use client";

import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import type { z } from "zod";
import { researchSchemas } from "../../../lib/earthquake-research";
import { Boundaries, Tag } from "../panels";
import { ResearchHeader, ResearchRail } from "../research-nav";
import type { View } from "../labs/shared";
import { useResearchRead, type Remote } from "../labs/use-research-read";

type Key = keyof typeof researchSchemas;
export function useResearch<K extends Key>(key: K, enabled = true) {
  return useResearchRead<z.infer<(typeof researchSchemas)[K]>>(enabled ? `/api/earthquake/labs/research/${key}` : null, researchSchemas[key]);
}

export function ResearchState({ read, model, empty }: { read: Remote<unknown> & { retry: () => void }; model: View; empty: string }) {
  const { t } = model;
  if (read.status === "loading") return <p className="lab-status" role="status">{t("Araştırma kayıtları yükleniyor…", "Loading research records…")}</p>;
  if (read.status === "invalid" || read.status === "unavailable") return <div className="lab-status" role="status">
    {read.status === "invalid" ? t("Bilimsel veri sözleşmesi doğrulanamadı.", "The scientific data contract could not be verified.") :
      t("Yerel araştırma API’sine erişilemiyor.", "The local research API is unavailable.")}
    {" "}<button type="button" onClick={read.retry}>{t("Tekrar dene", "Retry")}</button>
  </div>;
  return <p className="lab-status">{empty}</p>;
}

export function ResearchWorkspace({ model, page, title, description, icon: Icon, children, capabilities }: {
  model: View; page: "ground-motion" | "sources"; title: string; description: string; icon: LucideIcon; children: ReactNode;
  capabilities?: ReturnType<typeof useResearch<"capabilities">>;
}) {
  const fetched = useResearch("capabilities", !capabilities);
  const caps = capabilities ?? fetched;
  const { t } = model;
  return <div className="eq eq-lab eq-research-workspace" data-theme={model.dark ? "dark" : "light"}>
    <ResearchHeader model={model} target="research-main" snapshot={model.requested ?? undefined}/>
    <div className="eq-shell">
      <ResearchRail model={model} page={page} snapshot={model.requested ?? undefined}/>
      <main className="eq-main" id="research-main" tabIndex={-1}>
        <header className="eq-hero lab-hero">
          <div className="eq-hero-meta"><Icon size={18} aria-hidden="true"/><Tag tone="research">{t("Yalnızca bilimsel araştırma", "Scientific research only")}</Tag>
            <span>{t("Tarihsel kapsam", "Historical scope")}</span></div>
          <h1>{title}</h1><p>{description}</p>
        </header>
        <div className="research-stack">{children}</div>
        <section className="lab-notes">
          <Boundaries t={t}/>
          <div id="scientific-notes" className="research-notes">
            {caps.data ? <ul>{caps.data.mandatory_disclaimers[model.locale].map((note) => <li key={note}>{note}</li>)}</ul> :
              <ResearchState read={caps} model={model} empty={t("Bilimsel uyarı kaydı bulunamadı.", "No caveat record was found.")}/>}
            <p>{t("Bina düzeyinde değerlendirme için konum, ölçüm, zemin ve yapı verisi gerekir.",
              "Building-level assessment requires site, observation, soil and structural data.")}</p>
          </div>
        </section>
      </main>
    </div>
  </div>;
}
