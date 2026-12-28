import type { Metadata } from "next";
import "../earthquake.css";
import "../labs/labs.css";
import "../research/research.css";
import { GroundMotionWorkspace } from "./workspace";

export const metadata: Metadata = {
  title: "AFET360 | Yer Hareketi Araştırmaları",
  description: "Referans kaya senaryoları, tehlike metadata’sı ve araştırma belirsizliği.",
};

export default function Page() {
  return <GroundMotionWorkspace/>;
}
