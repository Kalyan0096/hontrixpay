'use client'
import {useEffect} from 'react'
import Lenis from 'lenis'
import gsap from 'gsap'
import {ScrollTrigger} from 'gsap/ScrollTrigger'
import {prog} from './prog'
export default function Smooth(){
useEffect(()=>{
gsap.registerPlugin(ScrollTrigger)
const rm=matchMedia('(prefers-reduced-motion: reduce)').matches
let lenis:Lenis|undefined
if(!rm){lenis=new Lenis({lerp:.1});lenis.on('scroll',ScrollTrigger.update);gsap.ticker.add(t=>lenis!.raf(t*1000));gsap.ticker.lagSmoothing(0)}
const st=ScrollTrigger.create({trigger:document.body,start:'top top',end:'bottom bottom',scrub:true,onUpdate:s=>{prog.p=s.progress;document.documentElement.style.setProperty('--hp',String(s.progress))}})
const mm=(e:MouseEvent)=>{prog.mx=e.clientX/innerWidth-.5;prog.my=e.clientY/innerHeight-.5}
addEventListener('mousemove',mm)
const sp=(e:PointerEvent)=>{const t=(e.target as HTMLElement).closest?.('.spot,.panel') as HTMLElement|null;if(t){const b=t.getBoundingClientRect();t.style.setProperty('--x',e.clientX-b.left+'px');t.style.setProperty('--y',e.clientY-b.top+'px')}}
addEventListener('pointermove',sp)
const tl=(e:PointerEvent)=>{const t=(e.target as HTMLElement).closest?.('.tilt') as HTMLElement|null;if(t){const b=t.getBoundingClientRect();t.style.setProperty('--ry',((e.clientX-b.left)/b.width-.5)*8+'deg');t.style.setProperty('--rx',-((e.clientY-b.top)/b.height-.5)*8+'deg')}}
const tr=(e:PointerEvent)=>{const t=(e.target as HTMLElement).closest?.('.tilt') as HTMLElement|null;if(t&&!t.contains(e.relatedTarget as Node)){t.style.setProperty('--rx','0deg');t.style.setProperty('--ry','0deg')}}
addEventListener('pointermove',tl);addEventListener('pointerout',tr)
return()=>{removeEventListener('pointermove',tl);removeEventListener('pointerout',tr);st.kill();lenis?.destroy();removeEventListener('mousemove',mm);removeEventListener('pointermove',sp)}
},[])
return null}
