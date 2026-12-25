import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/components/AuthProvider";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jb" });

export const metadata = {
  title: "AI Service Hub — Intelligent People Services",
  description: "Mesa de servicio inteligente para Shared Services (demo académica con datos sintéticos).",
};

export default function RootLayout({ children }) {
  return (
    <html lang="es" className={`${inter.variable} ${mono.variable}`}>
      <body className="font-sans"><AuthProvider>{children}</AuthProvider></body>
    </html>
  );
}
