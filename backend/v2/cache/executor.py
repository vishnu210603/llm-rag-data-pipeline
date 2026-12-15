import logging
import time

from backend.v2.cache.store import cache
from backend.v2.cache.version import get_data_version

logger = logging.getLogger(__name__)


class CachedToolExecutor:

    TTL = {
        "execute_sql": 86400,
        "search_reviews": 86400,
        "discover_schema": 300,
        "get_weather": 300,
        "business_weather": 300
    }

    def execute(self, tool_name, arguments, handler):

        start = time.perf_counter()

        ttl = self.TTL.get(tool_name)

        if ttl is None:
            return handler()

        key = None

        try:
            version = get_data_version()

            key = cache.make_key(
                namespace=tool_name,
                question=tool_name,
                context=arguments,
                data_version=version
            )

            cached = cache.get(key)

            if cached is not None:

                cached["cache"] = {
                    "hit": True,
                    "lookup_seconds": round(
                        time.perf_counter() - start, 6
                    )
                }

                return cached

        except Exception:
            logger.warning(
                "Cache lookup failed for %s",
                tool_name
            )

        result = handler()

        if not isinstance(result, dict):
            return result

        result = dict(result)

        status = result.get("status")

        cacheable = (
            status == "success"
            and not result.get("error")
            and not result.get("agent_error")
        )

        if tool_name == "execute_sql":
            cacheable = (
                cacheable
                and bool(result.get("sql"))
                and isinstance(result.get("rows"), list)
            )

        if tool_name == "search_reviews":
            cacheable = (
                cacheable
                and bool(result.get("sources"))
            )

        stored = False

        if cacheable and key:

            try:
                stored = cache.set(
                    cache_key=key,
                    namespace=tool_name,
                    payload=result,
                    ttl=ttl
                )

            except Exception:
                logger.warning(
                    "Cache write failed for %s",
                    tool_name
                )

        result["cache"] = {
            "hit": False,
            "stored": stored,
            "ttl_seconds": ttl,
            "execution_seconds": round(
                time.perf_counter() - start, 6
            )
        }

        return result


cached_executor = CachedToolExecutor()