import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AFET360 | Coğrafi Afet İstihbaratı",
  description: "Muğla araştırma haritası ve bilimsel veri kataloğu",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="tr"><body>{children}</body></html>;
}
