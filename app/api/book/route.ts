import {NextResponse} from 'next/server'
export async function POST(req:Request){
const b=await req.json().catch(()=>null)
if(!b?.name||!b?.email||!b?.org)return NextResponse.json({error:'Missing fields'},{status:400})
const text=`Name: ${b.name}\nOrganisation: ${b.org}\nEmail: ${b.email}\nPhone: ${b.phone||'-'}\nMessage: ${b.message||'-'}`
try{
if(process.env.RESEND_API_KEY){
const r=await fetch('https://api.resend.com/emails',{method:'POST',headers:{Authorization:`Bearer ${process.env.RESEND_API_KEY}`,'Content-Type':'application/json'},body:JSON.stringify({from:process.env.RESEND_FROM||'Hontrix Pay <onboarding@resend.dev>',to:[process.env.CONTACT_EMAIL||'kalyansomalaraju@hontrix-ai.com'],reply_to:b.email,subject:`Gap Check request: ${b.org}`,text})})
if(!r.ok)throw new Error('resend')
}else if(process.env.FORMSPREE_ID){
const r=await fetch(`https://formspree.io/f/${process.env.FORMSPREE_ID}`,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(b)})
if(!r.ok)throw new Error('formspree')
}else return NextResponse.json({error:'Mail provider not configured'},{status:503})
return NextResponse.json({ok:true})
}catch{return NextResponse.json({error:'Send failed'},{status:502})}}
