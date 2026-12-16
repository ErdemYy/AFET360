"use client";

import { Hero, Shell } from "../ui";
import { Atlas } from "../atlas";

export default function Page() {
  return <Shell screen="atlas">{(model) => <><Hero screen="atlas" t={model.t}/><Atlas model={model}/></>}</Shell>;
}
