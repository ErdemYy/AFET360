"use client";

import { Hero, Shell } from "../ui";
import { Hydrology } from "../resources";

export default function Page() {
  return <Shell screen="hydrology">{(model) => <><Hero screen="hydrology" t={model.t}/><Hydrology model={model}/></>}</Shell>;
}
