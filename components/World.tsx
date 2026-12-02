'use client'
import {Canvas,useFrame} from '@react-three/fiber'
import {AdaptiveDpr} from '@react-three/drei'
import * as THREE from 'three'
import {useEffect,useMemo,useRef,useState} from 'react'
import {prog} from './prog'
const N=44,Z0=8,DZ=2,RED=17,NC=80,SPAN=84
const V=(a:number[][])=>new THREE.CatmullRomCurve3(a.map(p=>new THREE.Vector3(p[0],p[1],p[2])))
const cam=V([[0,1.3,12],[0,1.1,0],[-1.2,1.8,-16],[.8,3.2,-28],[0,7,-38],[0,4.5,-56]])
const look=V([[0,3.2,-30],[0,3,-30],[0,3,-40],[0,3,-50],[0,4,-60],[0,10,-70]])
const sm=(a:number,b:number,x:number)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)}
const glow=()=>{const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d')!;const g=x.createRadialGradient(32,32,0,32,32,32);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.3,'rgba(255,255,255,.35)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,64,64);return new THREE.CanvasTexture(c)}
function Scene(){
const L=useRef<THREE.InstancedMesh>(null),R=useRef<THREE.InstancedMesh>(null),SL=useRef<THREE.InstancedMesh>(null),SR=useRef<THREE.InstancedMesh>(null),red=useRef<THREE.Group>(null),coins=useRef<THREE.InstancedMesh>(null),rig=useRef<THREE.PointLight>(null),dust=useRef<THREE.Points>(null),cur=useRef(0)
const tex=useMemo(glow,[])
const hs=useMemo(()=>Array.from({length:N},(_,i)=>({l:2.5+((i*37)%11)*.7,r:2.5+((i*53)%11)*.7})),[])
const lines=useMemo(()=>{const a:number[]=[];for(let i=0;i<N;i+=2){if(i===RED||i===RED-1)continue;const z=Z0-i*DZ;a.push(-3.55,1.2,z,3.55,1.2,z)}return new Float32Array(a)},[])
const dp=useMemo(()=>{const a=new Float32Array(450*3);for(let i=0;i<450;i++){a[i*3]=(Math.random()-.5)*18;a[i*3+1]=Math.random()*8-1;a[i*3+2]=12-Math.random()*84}return a},[])
useEffect(()=>{const o=new THREE.Object3D();hs.forEach((h,i)=>{const z=Z0-i*DZ
const set=(m:THREE.InstancedMesh|null,x:number,hh:number,w:number,y:number,zero=false)=>{if(!m)return;o.position.set(x,y,z);o.scale.set(w,zero?0:hh,w===.05?.05:1.2);o.updateMatrix();m.setMatrixAt(i,o.matrix)}
set(L.current,-4.2,h.l,1.2,h.l/2-1.6);set(R.current,4.2,h.r,1.2,h.r/2-1.6,i===RED);set(SL.current,-3.55,h.l*.8,.05,h.l*.4-1.6);set(SR.current,3.55,h.r*.8,.05,h.r*.4-1.6,i===RED)})
;[L,R,SL,SR].forEach(m=>m.current&&(m.current.instanceMatrix.needsUpdate=true))},[hs])
useFrame(({camera},dt)=>{
cur.current+=(prog.p-cur.current)*(1-Math.exp(-dt*3.5));const c=cur.current,p=cam.getPoint(c),l=look.getPoint(c)
camera.position.set(p.x+prog.mx*.9,p.y-prog.my*.4,p.z);camera.lookAt(l)
const f=sm(.3,.7,c);red.current!.position.set(4.2+f*7,f*5,Z0-RED*DZ)
dust.current!.position.y=Math.sin(performance.now()/5000)*.3
const t=performance.now()/1000,o=new THREE.Object3D()
rig.current?.position.set(camera.position.x,camera.position.y+2,camera.position.z-5)
if(coins.current){for(let i=0;i<NC;i++){const sd=i*12.9898,z=Z0-((t*2.2+i*SPAN/NC)%SPAN)
o.position.set(Math.sin(sd)*3,.4+((Math.sin(sd*3.1)+1)/2)*3.4+Math.sin(t*1.3+sd)*.18,z)
o.rotation.set(0,0,t*1.6+sd);o.scale.setScalar(i%9===0?1.35:1);o.updateMatrix();coins.current.setMatrixAt(i,o.matrix)}
coins.current.instanceMatrix.needsUpdate=true}})
const box=<boxGeometry args={[1,1,1]}/>
return <>
<ambientLight intensity={.55}/><hemisphereLight args={['#8f9bf0','#04100d',.9]}/>
<pointLight ref={rig} color="#4de2c5" intensity={260} distance={46} decay={1.6}/>
<mesh rotation={[-Math.PI/2,0,0]} position={[0,-1.62,-30]}><planeGeometry args={[160,160]}/><meshStandardMaterial color="#0a1018" metalness={.9} roughness={.22}/></mesh>
<gridHelper args={[160,160,'#1d4a52','#0e1a22']} position={[0,-1.59,-30]}/>
<instancedMesh ref={coins} args={[undefined,undefined,NC]} frustumCulled={false}><cylinderGeometry args={[.32,.32,.07,32]}/><meshStandardMaterial color="#4de2c5" emissive="#4de2c5" emissiveIntensity={.9} metalness={.8} roughness={.25}/></instancedMesh>
<instancedMesh ref={L} args={[undefined,undefined,N]} frustumCulled={false}>{box}<meshStandardMaterial color="#1b2656" metalness={.55} roughness={.35}/></instancedMesh>
<instancedMesh ref={R} args={[undefined,undefined,N]} frustumCulled={false}>{box}<meshStandardMaterial color="#0e3433" metalness={.55} roughness={.35}/></instancedMesh>
<instancedMesh ref={SL} args={[undefined,undefined,N]} frustumCulled={false}>{box}<meshBasicMaterial color="#8f9bf0"/></instancedMesh>
<instancedMesh ref={SR} args={[undefined,undefined,N]} frustumCulled={false}>{box}<meshBasicMaterial color="#4de2c5"/></instancedMesh>
<lineSegments frustumCulled={false}><bufferGeometry><bufferAttribute attach="attributes-position" array={lines} count={lines.length/3} itemSize={3}/></bufferGeometry><lineBasicMaterial color="#4de2c5" transparent opacity={.2}/></lineSegments>
<group ref={red}><pointLight color="#ff5a4d" intensity={160} distance={16} position={[-3,3,3]}/><mesh position={[0,hs[RED].r/2-1.6,0]} scale={[1.2,hs[RED].r,1.2]}>{box}<meshBasicMaterial color="#ff5a4d"/></mesh><sprite scale={[7,7,1]} position={[0,hs[RED].r/2-1.6,0]}><spriteMaterial map={tex} color="#ff5a4d" transparent opacity={.5} blending={THREE.AdditiveBlending} depthWrite={false}/></sprite></group>
<mesh position={[0,12,-72]}><circleGeometry args={[5,64]}/><meshBasicMaterial color="#ece9df" fog={false}/></mesh>
<sprite scale={[38,38,1]} position={[0,12,-71]}><spriteMaterial map={tex} color="#4de2c5" transparent opacity={.3} blending={THREE.AdditiveBlending} depthWrite={false} fog={false}/></sprite>
<points ref={dust}><bufferGeometry><bufferAttribute attach="attributes-position" array={dp} count={450} itemSize={3}/></bufferGeometry><pointsMaterial map={tex} size={.14} color="#bfeee4" transparent opacity={.45} depthWrite={false} blending={THREE.AdditiveBlending}/></points></>}
export default function World(){
const [ok,setOk]=useState<boolean|null>(null)
useEffect(()=>{const c=document.createElement('canvas');const gl=!!(c.getContext('webgl2')||c.getContext('webgl'))
const rm=matchMedia('(prefers-reduced-motion: reduce)').matches,low=(navigator.hardwareConcurrency||8)<=2||((navigator as any).deviceMemory||8)<=2
setOk(gl&&!rm&&!low)},[])
if(ok===null)return null
return <div id="world" aria-hidden className="fixed inset-0 -z-10">{ok?<Canvas dpr={[1,1.75]} camera={{position:[0,1.3,12],fov:50,far:220}} gl={{antialias:true,alpha:true,powerPreference:'high-performance'}}><fog attach="fog" args={['#070a10',10,56]}/><AdaptiveDpr pixelated/><Scene/></Canvas>:<div className="h-full w-full" style={{background:'radial-gradient(60% 50% at 50% 30%,rgba(77,226,197,.14),transparent)'}}/>}</div>}
