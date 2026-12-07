import type {ChatResponse,DashboardData,MetricsData} from './types';
const base=(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/,'');
async function request<T>(path:string,body?:unknown):Promise<T>{const r=await fetch(base+path,{cache:'no-store',signal:AbortSignal.timeout(180000),...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});if(!r.ok){const e=await r.json().catch(()=>null);throw new Error(typeof e?.detail==='string'?e.detail:`Request failed (${r.status})`)}return r.json()}
export const getHealth=()=>request<{status:string}>('/api/health');
export const getMetrics=()=>request<MetricsData>('/api/metrics');
export const getDashboard=()=>request<DashboardData>('/api/dashboard');
export const askSQL=(question:string)=>request<ChatResponse>('/api/chat/sql',{question});
export const askRAG=(question:string)=>request<ChatResponse>('/api/chat/rag',{question});
