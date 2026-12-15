export type Metric =
  | "revenue"
  | "orders"
  | "cancellation_rate"
  | "delivery_time"
  | "aov";

export type ResultStatus =
  | "success"
  | "partial"
  | "error"
  | "no_evidence"
  | "unverified";

export type Numeric = number | string;

export interface BaseResult {
  status: ResultStatus;
  total_seconds?: number;
  limitations?: string[];
  reason?: string;
}

export interface V2Health extends BaseResult {
  version: string;
  database: string;
  database_connected: boolean;
  intelligence_tools: number;
  checked_at: string;
}

export interface BusinessMetrics {
  total_orders: number;
  delivered_orders: number;
  cancelled_orders: number;
  revenue: Numeric;
  aov: Numeric | null;
  cancellation_rate_pct: number | null;
  avg_delivery_minutes: number | null;
  earliest_date: string;
  latest_date: string;
  total_reviews: number;
  total_restaurants: number;
}

export interface CityPerformance {
  city: string;
  total_orders: number;
  revenue: Numeric;
  cancellation_rate_pct: number | null;
}

export interface DailyPerformance {
  order_date: string;
  total_orders: number;
  revenue: Numeric;
  cancellation_rate_pct: number | null;
}

export interface V2Overview extends BaseResult {
  source: string;
  database: string;
  metrics: BusinessMetrics;
  top_cities: CityPerformance[];
  daily_trend: DailyPerformance[];
  generated_at: string;
}

export interface DataSource {
  source_id: string;
  type: string;
  warehouse: string;
  total_orders: number;
  earliest_date: string;
  latest_date: string;
  freshness?: string;
  last_ingestion?: string;
  query_tool: string;
  continuous_ingestion_verified: boolean;
}

export interface ExternalSource {
  source_id: string;
  type: string;
  query_tool: string;
  retrieval: string;
}

export interface DataSourcesResult extends BaseResult {
  source_count: number;
  sources: DataSource[];
  external_sources: ExternalSource[];
  checked_at: string;
}

export interface FreshnessResult extends BaseResult {
  source: string;

  business_data: {
    earliest_date: string;
    latest_date: string;
    total_orders: number;
    age_days: number;
    freshness: string;
    continuous_ingestion_verified: boolean;
  };

  customer_intelligence: {
    total_reviews: number;
    enriched_review_records: number;
    enrichment_coverage_pct: number;
    review_date_available: boolean;
  };

  external_sources: Record<string, unknown>;
  data_version: string;
  checked_at: string;
}

export interface Evidence {
  source_id?: string;
  status?: string;
  tool?: string;
  source?: string;
  sql?: string;
  columns?: string[];
  rows?: Record<string, unknown>[];
  sources?: Record<string, unknown>[];
  evidence?: Evidence[];

  [key: string]: unknown;
}

export interface ToolTrace {
  tool?: string;
  source_id?: string;
  status?: string;
  step?: number;

  [key: string]: unknown;
}

export interface V2ChatResponse extends BaseResult {
  question: string;
  answer: string;
  session_id?: string;
  model?: string;
  execution_mode?: string;
  planning_rounds?: number;
  tool_calls?: number;
  failed_tools?: number;
  execution_trace?: ToolTrace[];
  evidence?: Evidence[];
  fallback_used?: boolean;
  budget_exhausted?: boolean;
  agent_error?: string | null;

  citation_validation?: Record<string, unknown>;

  llm_usage?: {
    llm_requests?: number;
    prompt_tokens?: number;
    completion_tokens?: number;
    total_tokens?: number;
    rate_limit_errors?: number;
  };

  memory?: Record<string, unknown>;
  conversation_total_seconds?: number;
}

export interface BusinessAlert {
  alert_id: string;
  metric: Metric;
  unit: string;
  city: string;
  title: string;
  date: string;
  observed_value: number;
  baseline_value: number;
  absolute_deviation: number;
  relative_deviation_pct: number;
  anomaly_score: number;
  order_count: number;
  priority_score: number;
  priority: string;
  age_at_snapshot_days: number;
  recommended_investigation: string;
  recommended_actions: string[];
  causal_status: string;
}

export interface AlertsResult extends BaseResult {
  scope: string;
  metrics_requested: number;
  metrics_scanned: number;
  candidate_alerts: number;
  returned_alerts: number;
  alerts: BusinessAlert[];
  scan_results: unknown[];
  failures: unknown[];
}

export interface AnomalyPoint {
  date: string;
  observed_value: number;
  baseline_value: number;
  absolute_deviation: number;
  deviation_pct: number;
  anomaly_score: number;
  order_count: number;
  direction: string;
  business_risk: string;
  method: string;
}

export interface AnomalyResult extends BaseResult {
  metric: Metric;
  unit: string;
  city: string;
  method: string;
  window: number;
  threshold: number;
  observations: number;
  evaluated_observations: number;
  anomaly_count: number;
  adverse_anomaly_count: number;

  date_range: {
    start: string;
    end: string;
  };

  anomalies: AnomalyPoint[];
  series: Record<string, unknown>[];
}

export interface ForecastPoint {
  date: string;
  predicted: number;
  lower_estimate: number;
  upper_estimate: number;
}
export interface HistoricalPoint {
  date: string;
  value: number;
  order_count: number;
}
export interface ModelPerformance {
  method: string;
  mae: number;
  rmse: number;
  wape_pct: number | null;
}
export interface ForecastResult extends BaseResult {
  metric: Metric;
  unit: string;
  city: string;
  selected_model: string;
  training_observations: number;
  training_end: string;
  forecast_horizon: number;
  backtest_folds: number;
  backtest_horizon: number;
  model_comparison: ModelPerformance[];
  forecast: ForecastPoint[];
  historical_series: HistoricalPoint[];
}
export interface InvestigationResult extends BaseResult {
  metric: Metric;
  unit: string;
  event_date: string;
  city: string;
  event_metrics: Record<string, unknown>;
  comparable_days: string[];
  comparison: Record<string, unknown>[];
  segments: Record<string, unknown>[];
  segment_selection: string;
}

export interface IncomingResult extends BaseResult {
  source: string;
  data_kind: "demo" | "authorized";
  warehouse: string;
  city: string;
  is_demo: boolean;
  continuous_ingestion_verified: boolean;
  metrics: Record<string, unknown>;
  city_breakdown: Record<string, unknown>[];
  daily_trend: Record<string, unknown>[];
  checked_at: string;
}

export interface ToolsResult extends BaseResult {
  total_tools: number;

  tools: {
    type: string;
    function: {
      name: string;
      description: string;
      parameters: Record<string, unknown>;
    };
  }[];
}

export interface AlertRequest {
  city?: string;
  days?: number;
  max_alerts?: number;
}

export interface ForecastRequest {
  metric: Metric;
  city?: string;
  horizon?: number;
  days?: number;
}

export interface AnomalyRequest {
  metric: Metric;
  city?: string;
  days?: number;
  window?: number;
  threshold?: number;
}

export interface InvestigationRequest {
  metric: Metric;
  event_date: string;
  city?: string;
}

export interface IncomingRequest {
  source: string;
  data_kind: "demo" | "authorized";
  city?: string;
}