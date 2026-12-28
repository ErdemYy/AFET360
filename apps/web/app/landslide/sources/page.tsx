"use client";

import { Hero, Shell } from "../ui";
import { Sources } from "../sources";

export default function Page() {
  return <Shell screen="sources">{(model) => <><Hero screen="sources" t={model.t}/><Sources model={model}/></>}</Shell>;
}
