const BASE = "/api/v2";

const REQUEST_TIMEOUT = 65000;
const MAX_ATTEMPTS = 3;
const MAX_CACHE_ENTRIES = 30;

const RETRYABLE_STATUS = new Set([
  429, 502, 503, 504,
]);

const CACHE_TTL: Record<string, number> = {
  health: 5000,
  overview: 30000,
  sources: 30000,
  freshness: 30000,
  tools: 300000,
  cities: 300000,
};

interface CacheEntry {
  data: unknown;
  expiresAt: number;
}

interface RequestOptions {
  force?: boolean;
}

const cache = new Map<string, CacheEntry>();

const inFlight = new Map<
  string,
  Promise<unknown>
>();

export class RequestError extends Error {
  status: number;
  retryAfter: number | null;

  constructor(
    message: string,
    status: number,
    retryAfter: number | null = null
  ) {
    super(message);

    this.name = "RequestError";
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

function sleep(ms: number) {
  return new Promise<void>(resolve =>
    setTimeout(resolve, ms)
  );
}

function parseRetryAfter(
  value: string | null
): number | null {
  if (!value) return null;

  const seconds = Number(value);

  if (
    Number.isFinite(seconds) &&
    seconds >= 0
  ) {
    return seconds;
  }

  const timestamp = Date.parse(value);

  if (Number.isFinite(timestamp)) {
    return Math.max(
      0,
      (timestamp - Date.now()) / 1000
    );
  }

  return null;
}

function getErrorMessage(
  data: unknown,
  status: number
) {
  if (
    data &&
    typeof data === "object" &&
    "detail" in data
  ) {
    const detail = data.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map(item =>
          typeof item?.msg === "string"
            ? item.msg
            : "Invalid request"
        )
        .join("; ");
    }
  }

  return `Request failed (${status})`;
}


/* SINGLE HTTP REQUEST */

async function executeRequest<T>(
  endpoint: string,
  body?: unknown
): Promise<T> {
  const controller = new AbortController();

  const timeout = setTimeout(
    () => controller.abort(),
    REQUEST_TIMEOUT
  );

  try {
    const response = await fetch(
      `${BASE}/${endpoint}`,
      {
        method:
          body === undefined ? "GET" : "POST",

        cache: "no-store",

        signal: controller.signal,

        ...(body === undefined
          ? {}
          : {
              headers: {
                "Content-Type": "application/json",
              },

              body: JSON.stringify(body),
            }),
      }
    );

    const data = await response
      .json()
      .catch(() => null);

    if (!response.ok) {
      throw new RequestError(
        getErrorMessage(data, response.status),
        response.status,
        parseRetryAfter(
          response.headers.get("Retry-After")
        )
      );
    }

    if (!data || typeof data !== "object") {
      throw new RequestError(
        "Invalid response from intelligence server.",
        502
      );
    }

    return data as T;

  } catch (error) {
    if (
      error instanceof Error &&
      error.name === "AbortError"
    ) {
      throw new RequestError(
        "The request timed out. Try again.",
        504
      );
    }

    throw error;

  } finally {
    clearTimeout(timeout);
  }
}


/* AUTOMATIC GET RETRIES */

async function executeWithRetry<T>(
  endpoint: string
): Promise<T> {
  for (
    let attempt = 0;
    attempt < MAX_ATTEMPTS;
    attempt++
  ) {
    try {
      return await executeRequest<T>(endpoint);

    } catch (error) {
      const retryable =
        (
          error instanceof RequestError &&
          RETRYABLE_STATUS.has(error.status)
        ) ||
        error instanceof TypeError;

      if (
        !retryable ||
        attempt === MAX_ATTEMPTS - 1
      ) {
        throw error;
      }

      const retryAfter =
        error instanceof RequestError
          ? error.retryAfter
          : null;

      const exponentialDelay =
        1000 * Math.pow(2, attempt);

      const serverDelay =
        retryAfter === null
          ? 0
          : retryAfter * 1000;

      const delay =
        Math.max(
          exponentialDelay,
          serverDelay
        ) + Math.random() * 300;

      if (delay > 30000) {
        throw error;
      }

      await sleep(delay);
    }
  }

  throw new RequestError(
    "The intelligence server is unavailable.",
    503
  );
}


/* SHORT-LIVED METADATA CACHE */

function storeCache(
  endpoint: string,
  data: unknown
) {
  const ttl = CACHE_TTL[endpoint];

  if (!ttl) return;

  if (
    data &&
    typeof data === "object" &&
    "status" in data &&
    (
      data.status === "error" ||
      data.status === "partial" ||
      data.status === "no_evidence" ||
      data.status === "unverified"
    )
  ) {
    return;
  }

  for (const [key, entry] of cache) {
    if (entry.expiresAt <= Date.now()) {
      cache.delete(key);
    }
  }

  cache.delete(endpoint);

  while (cache.size >= MAX_CACHE_ENTRIES) {
    const oldest = cache.keys().next().value;

    if (oldest === undefined) break;

    cache.delete(oldest);
  }

  cache.set(endpoint, {
    data,
    expiresAt: Date.now() + ttl,
  });
}


/* PUBLIC REQUEST FUNCTION */

export async function managedRequest<T>(
  endpoint: string,
  body?: unknown,
  options: RequestOptions = {}
): Promise<T> {

  // Never automatically retry POST requests.
  // Chat requests may consume LLM tokens
  // and modify conversation state.

  if (body !== undefined) {
    return executeRequest<T>(
      endpoint,
      body
    );
  }

  // Deduplicate identical active GET requests.

  const existing = inFlight.get(endpoint);

  if (existing) {
    return existing as Promise<T>;
  }

  if (!options.force) {
    const cached = cache.get(endpoint);

    if (
      cached &&
      cached.expiresAt > Date.now()
    ) {
      return cached.data as T;
    }
  }

  const request = executeWithRetry<T>(
    endpoint
  ).then(data => {
    storeCache(endpoint, data);
    return data;
  });

  inFlight.set(endpoint, request);

  try {
    return await request;

  } finally {
    if (inFlight.get(endpoint) === request) {
      inFlight.delete(endpoint);
    }
  }
}


/* CACHE INVALIDATION */

export function invalidateRequestCache(
  endpoint?: string
) {
  if (endpoint) {
    cache.delete(endpoint);
  } else {
    cache.clear();
  }
}