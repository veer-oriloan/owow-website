import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono, Newsreader } from "next/font/google";
import { Behaviours, Footer, Nav } from "@/components/Chrome";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
const serif = Newsreader({ variable: "--font-serif", subsets: ["latin"], style: ["normal", "italic"], axes: ["opsz"], weight: "variable" });

export const metadata: Metadata = {
  title: { default: "O’WOW — The data and deployment layer for Physical AI", template: "%s — O’WOW" },
  description:
    "From demonstration to deployment. O’WOW captures how people really do the work — every sense, in real workplaces — and turns it into verified data robots can learn from and deploy with.",
};

export const viewport: Viewport = {
  themeColor: "#161614",
  colorScheme: "dark",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} ${serif.variable}`}>
      <body>
        <Behaviours />
        <Nav />
        <main>{children}</main>
        <Footer />
      </body>
    </html>
  );
}
