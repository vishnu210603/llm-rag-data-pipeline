
import type {
  ChatResponse,
  DashboardData,
  MetricsData,
} from "./types";

async function request<T>(
  path: string,
  body?: unknown
): Promise<T> {
  const response = await fetch(path, {
    cache: "no-store",

    signal: AbortSignal.timeout(180000),

    ...(body === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
        }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : `Request failed (${response.status})`
    );
  }

  return response.json();
}

export const getHealth = () =>
  request<{ status: string }>("/api/health");

export const getMetrics = () =>
  request<MetricsData>("/api/metrics");

export const getDashboard = () =>
  request<DashboardData>("/api/dashboard");

export const askSQL = (question: string) =>
  request<ChatResponse>("/api/chat/sql", {
    question,
  });

export const askRAG = (question: string) =>
  request<ChatResponse>("/api/chat/rag", {
    question,
  });
