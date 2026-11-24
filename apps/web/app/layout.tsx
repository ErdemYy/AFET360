import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AFET360 | Platform Foundation",
  description: "AFET360 yerel sistem doğrulama ekranı",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="tr"><body>{children}</body></html>;
}
