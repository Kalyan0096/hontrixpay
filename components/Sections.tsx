'use client'
import {motion,useInView,animate,AnimatePresence} from 'framer-motion'
import {useEffect,useRef,useState} from 'react'
import dynamic from 'next/dynamic'
import Magnetic from './Magnetic'
const World=dynamic(()=>import('./World'),{ssr:false})
const E=[.16,1,.3,1] as const
const Words=({t}:{t:string})=><>{t.split(' ').map((w,i)=><span key={i} className="inline-block overflow-hidden pb-[.1em] align-bottom"><motion.span className="grad inline-block" initial={{y:'110%'}} whileInView={{y:0}} viewport={{once:true}} transition={{duration:.9,delay:i*.045,ease:E}}>{w}&nbsp;</motion.span></span>)}</>
export const Rev=({children,d=0,className=''}:{children:React.ReactNode;d?:number;className?:string})=><motion.div className={className} initial={{opacity:0,y:28}} whileInView={{opacity:1,y:0}} viewport={{once:true,margin:'-80px'}} transition={{duration:.8,delay:d,ease:E}}>{children}</motion.div>
export const Head=({k,t,s}:{k:string;t:string;s?:string})=><Rev className="mb-14 max-w-3xl"><p className="eyebrow">{k}</p><h2 className="display mt-4 text-4xl md:text-6xl"><Words t={t}/></h2>{s&&<p className="mt-5 text-lg text-mute">{s}</p>}</Rev>
export const Sec=({id,children}:{id:string;children:React.ReactNode})=><section id={id} className="rule relative mx-auto max-w-7xl px-5 py-28 md:px-8 md:py-44">{children}</section>
const CTA=({href='#book',children,ghost=false}:{href?:string;children:React.ReactNode;ghost?:boolean})=><Magnetic><a href={href} className={`inline-flex h-12 items-center rounded-full px-7 text-sm font-medium transition-colors ${ghost?'border border-line bg-card/40 text-fg backdrop-blur hover:bg-card':'bg-teal text-[var(--on)] shadow-[0_10px_30px_-10px_var(--teal)] hover:brightness-110'}`}>{children}</a></Magnetic>

export function Nav(){
const [l,setL]=useState(false),[m,setM]=useState(false)
const links=[['Checks','checks'],['Sample','sample'],['Demo','demo'],['Process','process'],['Deliverables','deliverables'],['Trust','trust']]
return <header className="fixed inset-x-0 top-0 z-40 border-b border-line bg-bg/70 backdrop-blur-xl"><nav className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5 md:px-8" aria-label="Primary">
<a href="#top" className="flex items-center gap-2 font-semibold tracking-tight"><img src="/hontrix-logo.svg" alt="" width={28} height={28} className="h-7 w-7 rounded-md"/>Hontrix Pay</a>
<div className="hidden gap-8 text-sm text-mute md:flex">{links.map(([a,b])=><a key={b} href={`#${b}`} className="transition-colors hover:text-fg">{a}</a>)}</div>
<div className="flex items-center gap-3"><button aria-label="Toggle light and dark theme" onClick={()=>{setL(!l);document.documentElement.classList.toggle('light')}} className="h-9 w-9 rounded-full border border-line text-sm text-mute hover:text-fg">{l?'☾':'☀'}</button><a href="#book" className="hidden h-9 items-center rounded-full bg-fg px-4 text-sm font-medium text-bg sm:inline-flex">Book Gap Check</a><button aria-label="Open menu" aria-expanded={m} onClick={()=>setM(!m)} className="grid h-9 w-9 place-items-center rounded-full border border-line text-mute md:hidden">{m?'✕':'☰'}</button></div></nav>
<AnimatePresence>{m&&<motion.div initial={{opacity:0,y:-8}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-8}} className="border-t border-line bg-bg/95 px-5 py-4 backdrop-blur-xl md:hidden"><div className="grid gap-1">{links.map(([a,b])=><a key={b} onClick={()=>setM(false)} href={`#${b}`} className="rounded-xl px-3 py-3 text-base text-fg hover:bg-card">{a}</a>)}<a onClick={()=>setM(false)} href="#book" className="mt-2 grid h-12 place-items-center rounded-full bg-teal text-sm font-medium text-[var(--on)]">Book the Gap Check</a></div></motion.div>}</AnimatePresence></header>}

export function Hero(){return <div id="top" className="relative flex min-h-[100svh] flex-col justify-between overflow-hidden pt-28">
<div className="relative z-10 mx-auto w-full max-w-7xl px-5 md:px-8">
<p className="eyebrow inline-flex items-center gap-2"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-teal"/>Chapter 00 · The gap</p>
<h1 className="display mt-6 max-w-[20ch] text-3xl sm:text-5xl md:text-6xl"><Words t="Approved on paper. Paid to someone else?"/></h1>
<p className="mt-6 max-w-lg text-lg text-mute">Payout fraud now bypasses the LMS and goes straight to the bank. Send three exports and in 5 days see every debit with no approval, every payee that looks wrong, and which controls to add first.</p>
<ol className="mt-7 flex flex-wrap gap-3 text-sm">{[['1','Gap Check'],['2','We review offline'],['3','Get your report']].map(([n,t])=><li key={n} className="flex items-center gap-2 rounded-full border border-line bg-card px-4 py-2 backdrop-blur"><span className="coin grid h-6 w-6 place-items-center rounded-full bg-teal font-mono text-xs text-[var(--on)]">{n}</span>{t}</li>)}</ol>
<ul className="mt-4 flex flex-wrap gap-2">{['No integration','Nothing to install','Data processed locally','Fixed price'].map(c=><li key={c} className="rounded-full border border-line px-3.5 py-1.5 font-mono text-xs text-mute">{c}</li>)}</ul>
<div className="mt-9 flex flex-wrap gap-3"><CTA>Book the Gap Check</CTA><CTA href="#demo" ghost>See live demo</CTA></div></div>
<div className="relative mt-12" aria-hidden><div className="select-none whitespace-nowrap text-center font-medium leading-[.78] tracking-[-.06em] text-fg/90 [font-size:clamp(4.5rem,21.5vw,22rem)] [mask-image:linear-gradient(180deg,#000_50%,transparent_96%)]">HONTRIX</div>
<div className="mx-auto mt-4 flex max-w-7xl items-center justify-between px-5 pb-6 font-mono text-[10px] uppercase tracking-[.2em] text-mute md:px-8"><span>Scroll to explore</span><span className="hidden sm:inline">Disbursement Control · India</span><span>01 — 08</span></div></div></div>}

export function Problem(){
const P=({d,c}:{d:string;c:string})=><motion.path d={d} fill="none" stroke={c} strokeWidth="1.5" initial={{pathLength:0} as any} whileInView={{pathLength:1} as any} viewport={{once:true}} transition={{duration:1.4,ease:E}}/>
return <Sec id="problem"><Head k="The problem" t="Two systems. Nobody checks them against each other." s="Your LMS shows what was approved. Your bank shows what was paid. Attackers, and honest mistakes, both live in the gap between them. We reconcile in both directions."/>
<Rev className="panel p-6 md:p-10"><svg viewBox="0 0 800 300" className="w-full" role="img" aria-label="Two-way reconciliation between the LMS and the bank statement">
<rect x="20" y="90" width="220" height="120" rx="14" fill="none" stroke="var(--ind)"/><text x="130" y="140" textAnchor="middle" fill="var(--fg)" fontSize="18" fontWeight="600">LMS</text><text x="130" y="168" textAnchor="middle" fill="var(--mute)" fontSize="13">what was approved</text>
<rect x="560" y="90" width="220" height="120" rx="14" fill="none" stroke="var(--teal)"/><text x="670" y="140" textAnchor="middle" fill="var(--fg)" fontSize="18" fontWeight="600">Bank</text><text x="670" y="168" textAnchor="middle" fill="var(--mute)" fontSize="13">what was paid</text>
<P d="M240 125 C340 60 460 60 560 125" c="var(--teal)"/><P d="M560 175 C460 240 340 240 240 175" c="var(--red)"/>
<text x="400" y="52" textAnchor="middle" fill="var(--teal)" fontSize="13" fontFamily="var(--font-geist-mono)">approved → paid ?</text><text x="400" y="262" textAnchor="middle" fill="var(--red)" fontSize="13" fontFamily="var(--font-geist-mono)">paid → approved ?</text></svg>
<div className="mt-4 grid gap-4 text-sm text-mute md:grid-cols-2"><p><span className="text-teal">Approved but never paid</span>: sanctions with no matching debit.</p><p><span className="text-red">Paid with no approval</span>: bank debits with no matching sanction.</p></div></Rev></Sec>}

const CH=[['Unapproved bank debits','Bank debits with no matching approval in your records.',true],['Account mismatch','Paid account differs from the approved account.'],['Beneficiary name match','Matches names across Indian name variants.'],['Shared payee accounts','One account receiving payouts for unrelated loans.'],['Sanction validation','Payouts tested against the sanction record.'],['Duplicate payouts','The same payout made more than once.'],['Velocity and timing','Unusual frequency and timing of payouts.'],['Approved but never paid','Approvals with no payout in the bank statement.']] as [string,string,boolean?][]
export function Checks(){return <Sec id="checks"><Head k="Eight checks" t="Every payout, tested from both sides."/>
<div className="grid gap-px overflow-hidden rounded-3xl border border-line bg-line md:grid-cols-4">{CH.map(([t,d,r],i)=><motion.div key={t} initial={{opacity:0,y:20}} whileInView={{opacity:1,y:0}} viewport={{once:true}} transition={{delay:(i%4)*.07,duration:.7,ease:E}} tabIndex={0} className={`spot group relative min-h-[200px] bg-bg p-6 outline-none transition-colors hover:bg-card focus-visible:bg-card ${i===0||i===7?'md:col-span-2':''}`}>
<span className="font-mono text-xs text-mute">0{i+1}</span><h3 className={`mt-8 text-xl font-medium tracking-tight ${r?'group-hover:text-red':''}`}>{t}</h3>
<p className="mt-3 max-w-xs text-sm text-mute">{d}</p>
<span className="absolute right-5 top-5 h-1.5 w-1.5 rounded-full" style={{background:r?'var(--red)':'var(--teal)'}}/></motion.div>)}</div></Sec>}

function Count({to,pre='',dec=0,suf=''}:{to:number;pre?:string;dec?:number;suf?:string}){
const r=useRef<HTMLSpanElement>(null),v=useInView(r,{once:true}),[n,setN]=useState<number>(0)
useEffect(()=>{if(v){const c=animate(0,to,{duration:1.6,ease:[.16,1,.3,1],onUpdate:(x:number)=>setN(x)} as any) as {stop:()=>void};return()=>c.stop()}},[v,to])
return <span ref={r}>{pre}{n.toLocaleString('en-IN',{minimumFractionDigits:dec,maximumFractionDigits:dec})}{suf}</span>}
const F=['All','Unapproved debit','Account mismatch','Name match','Duplicate','Never paid','Other']
const ROWS=[
['P-20418','Unapproved debit','4,25,000','Bank debit with no matching sanction ID in the loan master.','Pending'],
['P-20771','Unapproved debit','1,80,000','Debit present in the bank statement, absent from the payout register.','Confirmed'],
['P-19302','Account mismatch','3,10,000','Paid account differs from the account on the sanction record.','Pending'],
['P-18847','Name match','95,000','Beneficiary name differs from the sanction record beyond accepted name variants.','Cleared'],
['P-21190','Duplicate','2,40,000','Same sanction, amount and account paid twice.','Confirmed'],
['P-17653','Never paid','6,00,000','Approved in the loan master with no debit in the bank statement.','Pending'],
['P-20056','Other','1,25,000','Shared payee account across unrelated sanctions.','Pending'],
['P-19988','Other','75,000','Burst of payouts to one account in a short window.','Cleared']] as const
export function Sample(){
const [f,setF]=useState('All'),[o,setO]=useState<string|null>(null)
const rows=ROWS.filter(r=>f==='All'||r[1]===f)
return <Sec id="sample"><Head k="Sample findings" t="What the review surfaces." s="Illustrative sample, not client data."/>
<Rev className="grid gap-px overflow-hidden rounded-3xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">{[[<Count key=""to={4812}/>,'payouts analysed',0],[<Count key="" to={37}/>,'flagged',0],[<Count key="" pre="Rs " to={1.84} dec={2} suf=" cr"/>,'exposure',0],[<Count key="" to={6}/>,'debits with no approval',1]].map(([v,l,r],i)=><div key={i} className="bg-bg p-7"><div className={`font-mono text-4xl tracking-tight md:text-5xl ${r?'text-red':'text-fg'}`}>{v as React.ReactNode}</div><div className="mt-2 text-sm text-mute">{l as string}</div></div>)}</Rev>
<div className="mt-10 flex flex-wrap gap-2" role="group" aria-label="Filter findings">{F.map(x=><button key={x} onClick={()=>{setF(x);setO(null)}} aria-pressed={f===x} className={`rounded-full border px-3.5 py-1.5 text-xs transition-colors ${f===x?'border-teal text-teal':'border-line text-mute hover:text-fg'}`}>{x}</button>)}</div>
<div className="panel mt-4 overflow-x-auto"><table className="w-full min-w-[640px] text-left text-sm"><thead className="font-mono text-xs uppercase tracking-wider text-mute"><tr><th className="p-4">Payout</th><th>Check</th><th className="text-right">Amount (Rs)</th><th className="pl-8">Reviewer</th></tr></thead><tbody>
{rows.map(r=><><tr key={r[0]} onClick={()=>setO(o===r[0]?null:r[0])} onKeyDown={e=>e.key==='Enter'&&setO(o===r[0]?null:r[0])} tabIndex={0} aria-expanded={o===r[0]} className="cursor-pointer border-t border-line transition-colors hover:bg-card"><td className="p-4 font-mono">{r[0]}</td><td><span className="mr-2 inline-block h-1.5 w-1.5 rounded-full" style={{background:r[1]==='Unapproved debit'?'var(--red)':'var(--ind)'}}/>{r[1]}</td><td className="text-right font-mono">{r[2]}</td><td className="pl-8 text-mute">{r[4]}</td></tr>
<AnimatePresence initial={false}>{o===r[0]&&<tr key={r[0]+'x'}><td colSpan={4} className="p-0"><motion.div initial={{height:0,opacity:0}} animate={{height:'auto',opacity:1}} exit={{height:0,opacity:0}} transition={{duration:.4,ease:E}} className="overflow-hidden"><div className="grid gap-4 border-t border-line bg-card p-5 md:grid-cols-2"><div><p className="eyebrow">Evidence</p><p className="mt-2">{r[3]}</p></div><div className="font-mono text-xs leading-6 text-mute">Bank statement line<br/>Payout register line<br/>Loan master record<br/>Run ID and file hashes in method appendix</div></div></motion.div></td></tr>}</AnimatePresence></>)}
</tbody></table></div><p className="mt-3 text-xs text-mute">Showing {rows.length} of 37 flagged. Illustrative sample, not client data.</p></Sec>}

const ST=[['Find','Gap Check','Sanction or loan master, payout register and bank statement for the last 90 days. NDA first.'],['Watch','Monitor the same checks on every month of payouts, with an exceptions report','Files are hashed on receipt and processed on a secured workstation. Never uploaded to cloud. Read-only.'],['Fix','Control design: beneficiary lock, maker-checker, payout limits','Executive summary PDF, findings workbook XLSX, method appendix and a walkthrough call.']]
export function How(){return <Sec id="process"><div className="grid gap-12 md:grid-cols-[1fr_1.2fr]"><div className="md:sticky md:top-32 md:h-fit"><p className="eyebrow">How it works</p><h2 className="display mt-4 text-4xl md:text-6xl"><Words t="Find it. Watch it. Fix it."/></h2><p className="mt-5 text-lg text-mute">Start with the Gap Check: a read-only review of your last 90 days of payouts, done in 5 working days.</p></div>
<ol className="space-y-6">{ST.map(([d,t,b],i)=><Rev key={t}><li className="panel tilt flex min-h-[260px] flex-col justify-between p-8"><span className="font-mono text-sm text-teal">0{i+1} · {d}</span><div><h3 className="text-3xl font-medium tracking-tight">{t}</h3><p className="mt-3 text-mute">{b}</p></div></li></Rev>)}</ol></div></Sec>}

export function Deliverables(){return <Sec id="deliverables"><Head k="Deliverables" t="Four things you can hand to an auditor."/>
<div className="grid gap-6 lg:grid-cols-2"><Rev className="panel tilt p-8"><div className="mx-auto aspect-[3/4] max-w-xs rounded-md bg-[#f4f5f8] p-6 text-[#0b1220] shadow-2xl"><p className="font-mono text-[9px] uppercase tracking-widest text-[#087565]">Executive summary</p><p className="mt-2 text-lg font-semibold leading-tight">Disbursement Control Gap Check</p><div className="mt-4 grid grid-cols-2 gap-2 text-[9px]">{['4,812 analysed','37 flagged','Rs 1.84 cr','6 no approval'].map((x,i)=><div key={x} className={`rounded border p-2 font-mono ${i===3?'border-[#c8203a] text-[#c8203a]':'border-[#0b122022]'}`}>{x}</div>)}</div>{[90,70,80,55,75].map((w,i)=><div key={i} className="mt-2 h-1.5 rounded bg-[#0b122018]" style={{width:w+'%'}}/>)}<p className="mt-6 text-[8px] text-[#4a5468]">Illustrative sample, not client data</p></div><p className="mt-6 text-center text-sm text-mute">Executive summary PDF</p></Rev>
<Rev d={.1} className="panel tilt p-8"><div className="mx-auto max-w-md overflow-hidden rounded-md border border-line font-mono text-[10px]"><div className="bg-teal/15 px-3 py-1.5 text-teal">findings.xlsx</div>{ROWS.slice(0,6).map(r=><div key={r[0]} className="grid grid-cols-[70px_1fr_70px] gap-2 border-t border-line px-3 py-2 text-mute"><span>{r[0]}</span><span className="truncate">{r[1]}</span><span className="text-right">{r[2]}</span></div>)}</div><p className="mt-6 text-center text-sm text-mute">Findings workbook XLSX</p>
<div className="mt-8 grid grid-cols-2 gap-3 text-sm"><div className="rounded-xl border border-line p-4">Method appendix</div><div className="rounded-xl border border-line p-4">Walkthrough call</div></div></Rev></div></Sec>}

export function Trust(){return <Sec id="trust"><Head k="Trust" t="Built to be defensible."/><div className="grid gap-4 md:grid-cols-4">{[['Read-only','We never write to your systems. No integration, nothing to install.'],['Local processing','Files are hashed on receipt and analysed inside your network on a machine you provide. Nothing is uploaded to a cloud'],['NDA first','Signed before any file is shared.'],['Defensible','Hashes and run IDs let you reproduce every result.']].map(([t,b],i)=><Rev key={t} d={i*.08}><div className="panel tilt h-full p-6"><span className="font-mono text-xs text-teal">0{i+1}</span><h3 className="mt-8 text-xl font-medium">{t}</h3><p className="mt-2 text-sm text-mute">{b}</p></div></Rev>)}</div></Sec>}

export function Book(){
const [s,setS]=useState<'idle'|'busy'|'ok'|'err'>('idle')
async function go(e:React.FormEvent<HTMLFormElement>){e.preventDefault();setS('busy');const b=Object.fromEntries(new FormData(e.currentTarget))
try{const r=await fetch('/api/book',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});setS(r.ok?'ok':'err')}catch{setS('err')}}
const I='h-12 w-full rounded-xl border border-line bg-card px-4 text-sm outline-none transition-colors placeholder:text-mute focus:border-teal'
return <Sec id="book"><div className="panel relative overflow-hidden p-8 md:p-14">
<div className="relative grid gap-12 md:grid-cols-2"><div><p className="eyebrow">Book the Gap Check</p><h2 className="display mt-4 text-4xl md:text-6xl"><Words t="The gap closes here."/></h2><p className="mt-5 text-mute">Tell us who you are. We will reply to arrange the NDA and confirm the fixed price.</p>
<dl className="mt-10 space-y-2 text-sm"><div><dt className="inline text-mute">Contact: </dt><dd className="inline">S Kalyan</dd></div><div><dt className="inline text-mute">Email: </dt><dd className="inline"><a className="text-teal underline-offset-4 hover:underline" href="mailto:kalyansomalaraju@hontrix-ai.com">kalyansomalaraju@hontrix-ai.com</a></dd></div><div><dt className="inline text-mute">Phone: </dt><dd className="inline"><a className="font-mono" href="tel:+919963771174">+91 99637 71174</a></dd></div></dl></div>
{s==='ok'?<p role="status" className="self-center text-xl">Thank you. We will be in touch shortly.</p>:<form onSubmit={go} className="space-y-3">
<label className="sr-only" htmlFor="n">Name</label><input id="n" name="name" required placeholder="Your name" className={I}/>
<label className="sr-only" htmlFor="o">Organisation</label><input id="o" name="org" required placeholder="NBFC or lender" className={I}/>
<label className="sr-only" htmlFor="e">Email</label><input id="e" name="email" type="email" required placeholder="Work email" className={I}/>
<label className="sr-only" htmlFor="p">Phone</label><input id="p" name="phone" type="tel" placeholder="Phone (optional)" className={I}/>
<label className="sr-only" htmlFor="m">Message</label><textarea id="m" name="message" rows={3} placeholder="Anything we should know" className={I+' h-auto py-3'}/>
<button disabled={s==='busy'} className="h-12 w-full rounded-full bg-teal text-sm font-medium text-[var(--on)] transition hover:brightness-110 disabled:opacity-60">{s==='busy'?'Sending…':'Request the fixed-price Gap Check'}</button>
{s==='err'&&<p role="alert" className="text-sm text-red">Could not send. Please email kalyansomalaraju@hontrix-ai.com directly.</p>}</form>}</div></div>
<footer className="mt-16 flex flex-wrap justify-between gap-4 border-t border-line pt-8 text-xs text-mute"><span>© Hontrix Finance Technology</span><span>Hontrix Pay · Disbursement Control</span></footer></Sec>}

const CHAP=[['top','00 Gap'],['problem','01 Problem'],['checks','02 Checks'],['sample','03 Sample'],['demo','04 Demo'],['process','05 Process'],['deliverables','06 Pack'],['trust','07 Trust'],['book','08 Book']]
function Rail(){const [a,setA]=useState('top')
useEffect(()=>{const io=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting&&setA(e.target.id)),{rootMargin:'-45% 0px -50% 0px'});CHAP.forEach(([i])=>{const el=document.getElementById(i);el&&io.observe(el)});return()=>io.disconnect()},[])
return <nav aria-label="Chapters" className="fixed right-6 top-1/2 z-30 hidden -translate-y-1/2 flex-col items-end gap-3 xl:flex">{CHAP.map(([i,l])=><a key={i} href={`#${i}`} className={`group flex items-center gap-3 font-mono text-[10px] uppercase tracking-widest transition-colors ${a===i?'text-teal':'text-mute hover:text-fg'}`}><span className="opacity-0 transition-opacity group-hover:opacity-100">{l}</span><span className={`h-px transition-all ${a===i?'w-8 bg-teal':'w-4 bg-current'}`}/></a>)}</nav>}
function Cursor(){const r=useRef<HTMLDivElement>(null)
useEffect(()=>{if(!matchMedia('(pointer:fine)').matches)return;let x=0,y=0,cx=0,cy=0,id=0
const mv=(e:PointerEvent)=>{x=e.clientX;y=e.clientY;r.current!.style.opacity='1';r.current!.dataset.h=(e.target as HTMLElement).closest('a,button,input,textarea,tr')?'1':'0'}
const tick=()=>{cx+=(x-cx)*.18;cy+=(y-cy)*.18;r.current!.style.transform=`translate(${cx}px,${cy}px)`;id=requestAnimationFrame(tick)}
addEventListener('pointermove',mv);tick();return()=>{removeEventListener('pointermove',mv);cancelAnimationFrame(id)}},[])
return <div ref={r} aria-hidden className="group pointer-events-none fixed left-0 top-0 z-[60] opacity-0"><div className="-ml-3 -mt-3 h-6 w-6 rounded-full border border-teal/80 transition-transform duration-300 group-data-[h='1']:scale-[2]"/></div>}
export function Shell(){return <><World/><div aria-hidden className="pointer-events-none fixed inset-0 -z-[9]" style={{background:'var(--scrim)'}}/><Rail/><div aria-hidden className="fixed inset-x-0 top-0 z-50 h-0.5 origin-left bg-teal" style={{transform:'scaleX(var(--hp))'}}/><a href="#book" className="fixed inset-x-4 bottom-4 z-40 grid h-12 place-items-center rounded-full bg-teal text-sm font-medium text-[var(--on)] shadow-[0_10px_30px_-8px_var(--teal)] md:hidden">Book the Gap Check</a></>}
