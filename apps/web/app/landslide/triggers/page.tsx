"use client";

import { Hero, Shell } from "../ui";
import { Triggers } from "../triggers";

export default function Page() {
  return <Shell screen="triggers">{(model) => <><Hero screen="triggers" t={model.t}/><Triggers model={model}/></>}</Shell>;
}
