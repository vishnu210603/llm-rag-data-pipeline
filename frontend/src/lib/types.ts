export type DataRow = Record<string,string|number|boolean|null>;
export type ChatMode = 'sql'|'rag';
export interface MetricsData {total_orders:number;gmv:number;aov:number;cancellation_rate:number}
export interface ChartConfig {type:'bar'|'line'|'table'|'metric';x_key?:string|null;y_key?:string|null}
export interface ReviewSource {review_id:string|number;city:string|null;rating:number|null;comment:string;similarity:number}
export interface ComplaintStatistics {total_reviews:number;enriched_reviews:number;negative_reviews:number;topics:{topic:string;complaint_count:number;percentage:number}[]}
export interface ChatResponse {type:ChatMode;question:string;answer:string;title?:string;sql?:string;data?:DataRow[];row_count?:number;chart?:ChartConfig;sources?:ReviewSource[];statistics?:ComplaintStatistics|null;retrieved_count?:number;model?:string}
export interface Message {role:'user'|'assistant';text:string;response?:ChatResponse;error?:boolean}
export interface Chat {id:string;title:string;mode:ChatMode;messages:Message[]}
export interface DashboardData {metrics:MetricsData;cities:DataRow[];revenue_trend:DataRow[];cuisines:DataRow[]}
