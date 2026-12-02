import {ImageResponse} from 'next/og'
export const size={width:1200,height:630};export const contentType='image/png'
export default function G(){return new ImageResponse(<div style={{width:'100%',height:'100%',background:'#070a10',color:'#ece9df',display:'flex',flexDirection:'column',justifyContent:'center',padding:80,fontFamily:'sans-serif'}}><div style={{color:'#4de2c5',fontSize:28,letterSpacing:4}}>HONTRIX PAY</div><div style={{fontSize:76,fontWeight:600,marginTop:24,lineHeight:1.02,letterSpacing:-3}}>Can you prove where every rupee of your last 90 days of payouts went?</div></div>,size)}
