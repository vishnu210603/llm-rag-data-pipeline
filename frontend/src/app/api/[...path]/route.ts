import { NextRequest, NextResponse } from "next/server";

export const maxDuration = 60;

const GET_ENDPOINTS = new Set([
  "v2/health",
  "v2/overview",
  "v2/sources",
  "v2/freshness",
  "v2/tools",
  "v2/cities",
]);

const POST_ENDPOINTS = new Set([
  "v2/chat",
  "v2/alerts",
  "v2/forecast",
  "v2/anomalies",
  "v2/investigate",
  "v2/incoming",
]);

const CHAT_ENDPOINTS = new Set([
  "v2/chat",
]);

const MAX_BODY_BYTES = 16384;

type RouteContext = {
  params: Promise<{
    path: string[];
  }>;
};

function errorResponse(
  detail: string,
  status: number
) {
  return NextResponse.json(
    { detail },
    {
      status,
      headers: {
        "Cache-Control": "no-store",
      },
    }
  );
}

async function proxyRequest(
  request: NextRequest,
  context: RouteContext
) {
  const { path } = await context.params;

  const endpoint = path.join("/");
  const method = request.method;

  const allowed =
    (method === "GET" &&
      GET_ENDPOINTS.has(endpoint)) ||
    (method === "POST" &&
      POST_ENDPOINTS.has(endpoint));

  if (!allowed) {
    return errorResponse(
      "Endpoint not available.",
      404
    );
  }

  const backendUrl =
    process.env.BACKEND_API_URL;

  const apiSecret =
    process.env.API_SECRET;

  if (!backendUrl || !apiSecret) {
    return errorResponse(
      "Backend configuration unavailable.",
      503
    );
  }

  try {
    let body: string | undefined;

    if (method === "POST") {
      const contentType =
        request.headers.get("content-type") || "";

      if (
        !contentType
          .toLowerCase()
          .includes("application/json")
      ) {
        return errorResponse(
          "JSON content required.",
          415
        );
      }

      const contentLength = Number(
        request.headers.get("content-length") || 0
      );

      if (contentLength > MAX_BODY_BYTES) {
        return errorResponse(
          "Request is too large.",
          413
        );
      }

      const reader = request.body?.getReader();

      if (!reader) {
        return errorResponse(
          "Request body required.",
          400
        );
      }

      const chunks: Uint8Array[] = [];
      let received = 0;

      try {
        while (true) {
          const { done, value } =
            await reader.read();

          if (done) break;

          received += value.byteLength;

          if (received > MAX_BODY_BYTES) {
            await reader.cancel();

            return errorResponse(
              "Request is too large.",
              413
            );
          }

          chunks.push(value);
        }
      } finally {
        reader.releaseLock();
      }

      const rawBody = Buffer.concat(chunks)
        .toString("utf8");

      let payload: Record<string, unknown>;

      try {
        const parsed = JSON.parse(rawBody);

        if (
          !parsed ||
          typeof parsed !== "object" ||
          Array.isArray(parsed)
        ) {
          throw new Error("Invalid payload");
        }

        payload = parsed;
      } catch {
        return errorResponse(
          "Invalid JSON request.",
          400
        );
      }

      if (CHAT_ENDPOINTS.has(endpoint)) {
        const question = payload.question;

        if (
          typeof question !== "string" ||
          !question.trim() ||
          question.length > 2000
        ) {
          return errorResponse(
            "Invalid question.",
            400
          );
        }

        if (endpoint === "v2/chat") {
          const sessionId = payload.session_id;

          if (
            sessionId !== undefined &&
            sessionId !== null &&
            (
              typeof sessionId !== "string" ||
              !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
                sessionId
              )
            )
          ) {
            return errorResponse(
              "Invalid session identifier.",
              400
            );
          }

          body = JSON.stringify({
            question: question.trim(),
            ...(sessionId
              ? { session_id: sessionId }
              : {}),
          });
        } else {
          body = JSON.stringify({
            question: question.trim(),
          });
        }
      } else {
        // V2 analytical requests are validated
        // by their FastAPI Pydantic schemas.
        body = JSON.stringify(payload);
      }
    }

    const url =
      `${backendUrl.replace(/\/$/, "")}/api/${endpoint}`;

    const response = await fetch(url, {
      method,
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": apiSecret,
      },
      body,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(55000),
    });

    const data = await response.text();

    const headers = new Headers({
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
    });

    const retryAfter =
      response.headers.get("Retry-After");

    if (retryAfter) {
      headers.set("Retry-After", retryAfter);
    }

    return new NextResponse(data, {
      status: response.status,
      headers,
    });
  } catch (error) {
    console.error(
      "Backend proxy request failed:",
      error
    );

    if (
      error instanceof Error &&
      (
        error.name === "TimeoutError" ||
        error.name === "AbortError"
      )
    ) {
      return errorResponse(
        "Analysis timed out. Try a narrower question.",
        504
      );
    }

    return errorResponse(
      "Backend temporarily unavailable. Please try again.",
      502
    );
  }
}

export async function GET(
  request: NextRequest,
  context: RouteContext
) {
  return proxyRequest(request, context);
}

export async function POST(
  request: NextRequest,
  context: RouteContext
) {
  return proxyRequest(request, context);
}
