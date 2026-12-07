'use client';
import {useState} from 'react';
import {Sparkles,Copy,Check,Code2,Table2} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import DynamicChart from './DynamicChart';
import DataTable from './DataTable';
import ReviewSources from './ReviewSources';
import type {Message} from '@/lib/types';
export default function ChatMessage({message:m}:{message:Message}){const [copied,setCopied]=useState(false);const r=m.response;if(m.role==='user')return <article className="user-message"><div>{m.text}</div></article>;return <article className="assistant-message"><div className="assistant-icon"><Sparkles size={17}/></div><div className="message-body"><div className={m.error?'markdown error':'markdown'}><ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml>{m.text}</ReactMarkdown></div>{r?.type==='sql'&&<div className="result">{r.chart&&r.data&&['bar','line'].includes(r.chart.type)&&<><h3>{r.title||'Results'}</h3><DynamicChart data={r.data} config={r.chart}/></>}{r.data&&<details><summary><Table2 size={15}/> Data <span>{r.data.length} rows</span></summary><DataTable data={r.data}/></details>}{r.sql&&<details><summary><Code2 size={15}/> SQL</summary><div className="sql-box"><button className="quiet-button" onClick={async()=>{try{await navigator.clipboard.writeText(r.sql!);setCopied(true);setTimeout(()=>setCopied(false),1800)}catch{setCopied(false)}}}>{copied?<Check size={14}/>:<Copy size={14}/>} {copied?'Copied':'Copy'}</button><pre>{r.sql}</pre></div></details>}</div>}{r?.type==='rag'&&<ReviewSources sources={r.sources??[]} statistics={r.statistics}/>}</div></article>}
