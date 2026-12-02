import type { Metadata } from "next";
import "../earthquake.css";
import "../labs/labs.css";
import "../research/research.css";
import { SourceWorkspace } from "./workspace";

export const metadata: Metadata = {
  title: "AFET360 | Bilimsel Kaynak Merkezi",
  description: "Deprem araştırması kaynak sicili, veri hakları, yöntemler ve hipotez kanıtları.",
};

export default function Page() {
  return <SourceWorkspace/>;
}
