import type { Metadata } from "next";
import "../earthquake.css";
import "../labs/labs.css";
import { ClusteringLaboratory } from "./workspace";

export const metadata: Metadata = {
  title: "AFET360 | Mekânsal Kümelendirme",
  description: "Deprem kümeleri, olay yoğunluğu, mekânsal istatistik ve fay ilişkisi araştırmaları.",
};

export default function Page() {
  return <ClusteringLaboratory/>;
}
