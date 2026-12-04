import type { Metadata } from "next";
import "../earthquake.css";
import "../labs/labs.css";
import { SeismicityLaboratory } from "./workspace";

export const metadata: Metadata = {
  title: "AFET360 | Sismisite Laboratuvarı",
  description: "Tarihsel deprem kataloglarının büyüklük dağılımı, tamamlılığı, derinliği ve sismisite oranı.",
};

export default function Page() {
  return <SeismicityLaboratory/>;
}
