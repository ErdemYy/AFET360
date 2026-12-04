import type { Metadata } from "next";
import { EarthquakeWorkspace } from "./workspace";
import "./earthquake.css";

export const metadata: Metadata = {
  title: "AFET360 | Deprem Araştırmaları",
  description: "Tarihsel deprem kataloğu, bilimsel yöntemler ve kaynak sicili.",
};

export default function Page() {
  return <EarthquakeWorkspace />;
}
