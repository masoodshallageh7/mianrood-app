import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Hybrid App",
  manifest: "/manifest.json",
  themeColor: "#0c447c",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fa" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
