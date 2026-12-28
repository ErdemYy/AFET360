import Link from "next/link";
import type { Endpoint } from "../../lib/drought";
import type { Translate } from "../workspace/strings";
import { useDrought } from "./read";

const indices = [
  ["SPI","meteorological/spi/timeseries","meteorological"],
  ["SPEI","spei/timeseries","evapotranspiration"],
  ["SSMI","soil-moisture/ssmi/timeseries","soil-moisture"],
  ["SRI","hydrological/sri/timeseries","hydrological"],
  ["DR7","compound/state","compound"],
] as const;

function Count({ endpoint, t }: { endpoint: Endpoint; t: Translate }) {
  const { remote, retry } = useDrought(endpoint, {limit:1});
  if (remote.state === "error") return <button onClick={retry}>{remote.code} · {t("Yenile","Retry")}</button>;
  if (remote.state !== "ready") return <span>…</span>;
  const count = remote.data.total_count;
  return <span>{typeof count === "number" ? count.toLocaleString(t("tr","en"))+" "+t("kayıt","records") : "—"}</span>;
}

export function Summary({t}: {t: Translate}) {
  return <section className="dr-indices" aria-label={t("Seri kapsamı","Series coverage")}>
    {indices.map(([name,endpoint,href]) => <div key={name}>
      <Link prefetch={false} href={"/drought/"+href}>{name === "DR7" ? t("Bileşik","Compound") : name}</Link>
      <Count endpoint={endpoint} t={t}/>
    </div>)}
  </section>;
}
