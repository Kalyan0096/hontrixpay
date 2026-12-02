'use client'
import {motion,MotionConfig} from 'framer-motion'
export default function T({children}:{children:React.ReactNode}){return <MotionConfig reducedMotion="user"><motion.div initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} transition={{duration:.6,ease:[.16,1,.3,1]}}>{children}</motion.div></MotionConfig>}
