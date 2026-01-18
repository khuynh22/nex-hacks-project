import { Inter, ABeeZee, Space_Grotesk } from 'next/font/google';
import '../styles/globals.css';
import type { AppProps } from 'next/app';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter'
});

const abeezee = ABeeZee({
  weight: '400',
  subsets: ['latin'],
  variable: '--font-abeezee'
});

const spaceGrotesk = Space_Grotesk({
  subsets: ['latin'],
  variable: '--font-space-grotesk'
});

export default function App({ Component, pageProps }: AppProps) {
  return (
    <main className={`${inter.variable} ${abeezee.variable} ${spaceGrotesk.variable}`}>
      <Component {...pageProps} />
    </main>
  );
}