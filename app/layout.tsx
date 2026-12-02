import type {Metadata} from 'next'
import {GeistSans} from 'geist/font/sans'
import {GeistMono} from 'geist/font/mono'
import './globals.css'
const t='Hontrix Pay | Disbursement Control for NBFCs and lenders in India'
const d='Can you prove where every rupee of your last 90 days of payouts went? A 5-day, read-only, fixed-price Gap Check. Data processed locally.'
export const metadata:Metadata={metadataBase:new URL(process.env.NEXT_PUBLIC_SITE_URL||'https://hontrixpay.vercel.app'),title:t,description:d,openGraph:{title:t,description:d,type:'website',locale:'en_IN'},twitter:{card:'summary_large_image',title:t,description:d}}
export default function L({children}:{children:React.ReactNode}){return <html lang="en-IN" className={`${GeistSans.variable} ${GeistMono.variable}`}><body>{children}</body></html>}
