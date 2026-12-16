"use client";

import { Hero, Shell } from "./ui";
import { Overview } from "./overview";

export default function Page() {
  return <Shell screen="overview">{(model) => <><Hero screen="overview" t={model.t}/><Overview model={model}/></>}</Shell>;
}
