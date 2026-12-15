"use client";

import { Hero, Shell } from "../ui";
import { History } from "../catalogue";

export default function Page() {
  return <Shell screen="history">{(model) => <><Hero screen="history" t={model.t}/><History model={model}/></>}</Shell>;
}
