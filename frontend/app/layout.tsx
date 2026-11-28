import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BrowserPilot — Intelligent browser testing",
  description: "Plan, execute, observe, and improve browser tests with AI.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
