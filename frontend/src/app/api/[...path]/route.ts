
import { NextRequest, NextResponse } from "next/server";

export const maxDuration = 60;

const GET_ENDPOINTS = new Set([
  "health",
  "metrics",
  "dashboard",
]);

const POST_ENDPOINTS = new Set([
  "chat/sql",
  "chat/rag",
]);

type RouteContext = {
  params: Promise<{
    path: string[];
  }>;
};

async function proxyRequest(
  request: NextRequest,
  context: RouteContext
) {
  const { path } = await context.params;
  const endpoint = path.join("/");

  const method = request.method;

  const allowed =
    (method === "GET" && GET_ENDPOINTS.has(endpoint)) ||
    (method === "POST" && POST_ENDPOINTS.has(endpoint));

  if (!allowed) {
    return NextResponse.json(
      { detail: "Endpoint not available." },
      { status: 404 }
    );
  }

  const backendUrl = process.env.BACKEND_API_URL;
  const apiSecret = process.env.API_SECRET;

  if (!backendUrl || !apiSecret) {
    return NextResponse.json(
      { detail: "Backend configuration unavailable." },
      { status: 503 }
    );
  }

  try {
    let body: string | undefined;

    if (method === "POST") {
      const rawBody = await request.text();

      if (Buffer.byteLength(rawBody, "utf8") > 16384) {
        return NextResponse.json(
          { detail: "Request is too large." },
          { status: 413 }
        );
      }

      let payload;

      try {
        payload = JSON.parse(rawBody);
      } catch {
        return NextResponse.json(
          { detail: "Invalid JSON request." },
          { status: 400 }
        );
      }

      if (
        typeof payload?.question !== "string" ||
        !payload.question.trim() ||
        payload.question.length > 2000
      ) {
        return NextResponse.json(
          { detail: "Invalid question." },
          { status: 400 }
        );
      }

      body = JSON.stringify({
        question: payload.question.trim(),
      });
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

    const retryAfter = response.headers.get("Retry-After");

    if (retryAfter) {
      headers.set("Retry-After", retryAfter);
    }

    return new NextResponse(data, {
      status: response.status,
      headers,
    });
  } catch (error) {
    console.error("Backend proxy request failed:", error);

    return NextResponse.json(
      {
        detail:
          "Backend temporarily unavailable. Please try again.",
      },
      { status: 502 }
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
