import type { Metadata } from "next";
import "../earthquake.css";
import "./atlas.css";
import { EarthquakeAtlas } from "./workspace";

export const metadata: Metadata = {
  title: "AFET360 | Deprem Atlası",
  description: "Tarihsel deprem olayları, araştırma alanları ve GEM aktif fay izleri.",
};

export default function Page() {
  return <EarthquakeAtlas/>;
}
