import type { Metadata } from "next";
import "../earthquake.css";
import "../labs/labs.css";
import "./research.css";
import { AftershockLaboratory } from "./workspace";

export const metadata: Metadata = {
  title: "AFET360 | Artçı Deprem Laboratuvarı",
  description: "Tarihsel artçı dizileri, Omori–Utsu, ETAS ve retrospektif model karşılaştırmaları.",
};

export default function Page() {
  return <AftershockLaboratory/>;
}
