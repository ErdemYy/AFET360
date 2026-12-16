"use client";

import { Hero, Shell } from "../ui";
import { Terrain } from "../terrain";

export default function Page() {
  return <Shell screen="terrain">{(model) => <><Hero screen="terrain" t={model.t}/><Terrain model={model}/></>}</Shell>;
}
