// 'use client';
// import {useEffect,useRef,useState} from 'react';
// import {Sparkles,ArrowUpRight,LoaderCircle,MessagesSquare} from 'lucide-react';
// import Sidebar,{type Section} from '@/components/Sidebar';
// import Header from '@/components/Header';
// import ChatInput from '@/components/ChatInput';
// import ChatMessage from '@/components/ChatMessage';
// import Dashboard from '@/components/Dashboard';
// import {askSQL,askRAG,getHealth} from '@/lib/api';
// import type {Chat,ChatMode,Message} from '@/lib/types';
// const prompts={sql:['Top 5 cities by delivered revenue','Top 5 cuisines by revenue','Show daily revenue trends','Cancellation rate by city'],rag:['What are the major customer complaints?','What do customers say about food quality?','Summarise delivery feedback','What do customers say about pricing?']};
// export default function Home(){const [dark,setDark]=useState(false);const [collapsed,setCollapsed]=useState(false);const [mobile,setMobile]=useState(false);const [section,setSection]=useState<Section>('AI Analyst');const [chats,setChats]=useState<Chat[]>([{id:'initial',title:'New chat',mode:'sql',messages:[]}]);const [active,setActive]=useState('initial');const [pending,setPending]=useState<string[]>([]);const [connected,setConnected]=useState<boolean|null>(null);const flight=useRef(new Set<string>());const scroll=useRef<HTMLDivElement>(null);const current=chats.find(c=>c.id===active);const mode:ChatMode=section==='Customer Intelligence'?'rag':'sql';const messages=current?.messages??[];const busy=pending.includes(active);
// useEffect(()=>{let alive=true;async function check(){try{await getHealth();if(alive)setConnected(true)}catch{if(alive)setConnected(false)}}void check();const t=setInterval(check,60000);return()=>{alive=false;clearInterval(t)}},[]);
// useEffect(()=>{if(scroll.current)scroll.current.scrollTop=scroll.current.scrollHeight},[active,messages.length,busy]);
// function create(m:ChatMode){const id=crypto.randomUUID();setChats(c=>[{id,title:'New chat',mode:m,messages:[]},...c]);setActive(id)}
// function newChat(){create(mode);setSection(mode==='rag'?'Customer Intelligence':'AI Analyst');setMobile(false)}
// function changeSection(s:Section){setSection(s);setMobile(false);if(s==='Business Dashboard')return;const m=s==='Customer Intelligence'?'rag':'sql';if(current?.mode===m)return;const found=chats.find(c=>c.mode===m);if(found)setActive(found.id);else create(m)}
// function openChat(id:string){const c=chats.find(x=>x.id===id);if(!c)return;setActive(id);setSection(c.mode==='rag'?'Customer Intelligence':'AI Analyst');setMobile(false)}
// function append(id:string,m:Message){setChats(cs=>cs.map(c=>c.id===id?{...c,title:c.messages.length?c.title:m.text.slice(0,48),messages:[...c.messages,m]}:c))}
// async function send(q:string){if(!current||!q.trim()||flight.current.has(current.id))return;const {id,mode:m}=current;flight.current.add(id);setPending(p=>[...p,id]);append(id,{role:'user',text:q});try{const response=await(m==='sql'?askSQL(q):askRAG(q));append(id,{role:'assistant',text:response.answer,response})}catch(e){append(id,{role:'assistant',text:e instanceof Error?e.message:'Request failed',error:true})}finally{flight.current.delete(id);setPending(p=>p.filter(x=>x!==id))}}
// return <div className={`shell ${dark?'dark':''} ${collapsed?'collapsed':''}`}>{mobile&&<button className="overlay" aria-label="Close sidebar" onClick={()=>setMobile(false)}/>}<div className={`sidebar-wrap ${mobile?'open':''}`}><Sidebar section={section} onSection={changeSection} onNew={newChat} chats={chats} active={active} onChat={openChat} onClose={()=>setMobile(false)}/></div><main><Header title={section} dark={dark} onTheme={()=>setDark(d=>!d)} onMenu={()=>window.innerWidth<=800?setMobile(v=>!v):setCollapsed(v=>!v)} connected={connected}/>{section==='Business Dashboard'?<div className="conversation"><Dashboard/></div>:<><div className="conversation" ref={scroll}><div className={`chat-inner ${!messages.length?'empty':''}`}>{!messages.length?<div className="welcome"><div className="hero-icon">{mode==='sql'?<Sparkles size={29}/>:<MessagesSquare size={29}/>}</div><h1>{mode==='sql'?'What would you like to explore?':'What are your customers saying?'}</h1><div className="suggestions">{prompts[mode].map(q=><button key={q} onClick={()=>void send(q)}>{q}<ArrowUpRight size={16}/></button>)}</div></div>:messages.map((m,i)=><ChatMessage key={`${active}-${i}`} message={m}/>)}{busy&&<div className="thinking" role="status"><LoaderCircle size={17} className="spin"/> {mode==='sql'?'Analysing data…':'Searching reviews…'}</div>}</div></div><ChatInput key={active} onSend={send} busy={busy} mode={mode}/></>}</main></div>}

import LandingPage from "@/components/landing/LandingPage";

export default function Home() {
  return <LandingPage />;
}
