// import type {Metadata} from 'next';
// import './globals.css';
// export const metadata:Metadata={title:'Intelligence | AI Analytics',description:'Business data and customer intelligence'};
// export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}



import type { Metadata } from "next";

import "./globals.css";
import "./overview.css";
import "./landing.css";
import "./workspace.css";
import "./analyst.css";
import "./studio.css";
import "./weather.css";
import "./sidebar.css";
import "./loaders.css";
import "./city-selector.css";
import "./onboarding.css";

export const metadata: Metadata = {
  title: {
    default: "Analytica Lab — The Intelligence Sandbox",
    template: "%s | Analytica Lab",
  },

  description:
    "An interactive analytical sandbox built on 10 million historical food-delivery orders. Explore autonomous AI agents, predictive analytics, anomaly detection, semantic retrieval and evidence-driven business intelligence.",

  applicationName: "Analytica Lab",

  authors: [
    {
      name: "Vishnu Yadav",
      url: "https://github.com/vishnu210603",
    },
  ],

  creator: "Vishnu Yadav",

  keywords: [
    "Analytica Lab",
    "AI Intelligence Sandbox",
    "Agentic Analytics",
    "Business Intelligence",
    "Data Engineering",
    "Predictive Analytics",
    "Autonomous AI Agents",
    "DuckDB",
    "Retrieval Augmented Generation",
    "Time Series Forecasting",
    "Anomaly Detection",
    "Text to SQL",
  ],

  openGraph: {
    title: "Analytica Lab — The Intelligence Sandbox",

    description:
      "Real computations. Experimental intelligence. Explore an interactive business analytics environment powered by historical data, autonomous AI and statistical models.",

    siteName: "Analytica Lab",
    type: "website",
    locale: "en_IN",
  },

  twitter: {
    card: "summary_large_image",
    title: "Analytica Lab — The Intelligence Sandbox",
    description:
      "Explore the intersection of data engineering, autonomous AI and predictive analytics.",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}