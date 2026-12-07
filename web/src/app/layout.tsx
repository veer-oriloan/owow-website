import type { Metadata, Viewport } from "next";
import { Archivo, JetBrains_Mono } from "next/font/google";
import { Behaviours, Footer, Nav } from "@/components/Chrome";
import { BASE_PATH } from "@/lib/asset";
import "./globals.css";

const display = Archivo({ variable: "--font-display", subsets: ["latin"], axes: ["wdth"] });
const mono = JetBrains_Mono({ variable: "--font-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "O’WOW — The data and deployment layer for Physical AI", template: "%s — O’WOW" },
  description:
    "From demonstration to deployment. O’WOW captures how people really do the work — every sense, in real workplaces — and turns it into verified data robots can learn from and deploy with.",
  // the GitHub Pages copy is a review preview: keep it out of search results
  ...(BASE_PATH ? { robots: { index: false, follow: false } } : {}),
};

export const viewport: Viewport = { themeColor: "#0f0f0e", colorScheme: "dark" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${display.variable} ${mono.variable}`}>
      <body>
        <Behaviours />
        <Nav />
        <main>{children}</main>
        <Footer />
      </body>
    </html>
  );
}
