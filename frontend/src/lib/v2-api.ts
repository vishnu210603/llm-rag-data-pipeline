import {
  managedRequest,
  RequestError,
} from "./request-manager";

import type {
  V2Health,
  V2Overview,
  DataSourcesResult,
  FreshnessResult,
  V2ChatResponse,
  AlertsResult,
  ForecastResult,
  AnomalyResult,
  InvestigationResult,
  IncomingResult,
  ToolsResult,
  AlertRequest,
  ForecastRequest,
  AnomalyRequest,
  InvestigationRequest,
  IncomingRequest,
} from "./v2-types";

export { RequestError as V2ApiError };

async function request<T>(
  endpoint: string,
  body?: unknown
): Promise<T> {
  return managedRequest<T>(
    endpoint,
    body
  );
}

export const v2Api = {
  health: () =>
    request<V2Health>("health"),

  overview: () =>
    request<V2Overview>("overview"),

  sources: () =>
    request<DataSourcesResult>("sources"),

  freshness: () =>
    request<FreshnessResult>("freshness"),

  tools: () =>
    request<ToolsResult>("tools"),

  chat: (
    question: string,
    sessionId?: string
  ) =>
    request<V2ChatResponse>("chat", {
      question,
      ...(sessionId
        ? { session_id: sessionId }
        : {}),
    }),

  alerts: (params: AlertRequest = {}) =>
    request<AlertsResult>(
      "alerts",
      params
    ),

  forecast: (params: ForecastRequest) =>
    request<ForecastResult>(
      "forecast",
      params
    ),

  anomalies: (params: AnomalyRequest) =>
    request<AnomalyResult>(
      "anomalies",
      params
    ),

  investigate: (
    params: InvestigationRequest
  ) =>
    request<InvestigationResult>(
      "investigate",
      params
    ),

  incoming: (params: IncomingRequest) =>
    request<IncomingResult>(
      "incoming",
      params
    ),
};