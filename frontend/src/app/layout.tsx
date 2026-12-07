import type {Metadata} from 'next';
import './globals.css';
export const metadata:Metadata={title:'Intelligence | AI Analytics',description:'Business data and customer intelligence'};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
