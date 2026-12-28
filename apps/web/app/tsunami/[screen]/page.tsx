import { notFound } from "next/navigation";
import { screens, type ScreenId } from "../screens";
import { TsunamiWorkspace } from "../workspace";

export function generateStaticParams() {
  return Object.keys(screens)
    .filter((screen) => screen !== "overview")
    .map((screen) => ({ screen }));
}

export default async function Page({ params }: { params: Promise<{ screen: string }> }) {
  const { screen } = await params;
  if (screen === "overview" || !Object.hasOwn(screens, screen)) notFound();
  return <TsunamiWorkspace key={screen} screen={screen as ScreenId} />;
}
