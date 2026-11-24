import type { NextConfig } from "next";

const config: NextConfig = {
  poweredByHeader: false,
  devIndicators: false,
  ...(process.env.AFET360_QUALITY_BUILD === "1" ? { distDir: ".next/quality" } : {}),
} satisfies NextConfig;

export default config;
