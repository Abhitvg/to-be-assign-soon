import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "Research Interaction Study",
  description: "A consent-gated behavioural interaction research study."
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
