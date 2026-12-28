"use client";

import { Hero, Shell } from "../ui";
import { Analysis } from "../analysis";

export default function Page() {
  return <Shell screen="analysis">{(model) => <><Hero screen="analysis" t={model.t}/><Analysis model={model}/></>}</Shell>;
}
