import json
import logging
from typing import Any, AsyncGenerator, Dict, List

import httpx

logger = logging.getLogger(__name__)


async def stream_agent_query(
    messages: List[Dict[str, str]],
    base_url: str,
    endpoint: str,
    timeout: int,
) -> AsyncGenerator[Dict[str, Any], None]:
    url = f"{base_url}{endpoint}"
    payload = {"messages": messages}

    try:
        async with httpx.AsyncClient() as client:
            async with client.stream(
                "POST",
                url,
                json=payload,
                timeout=httpx.Timeout(timeout, connect=5.0),
                headers={"Content-Type": "application/json"},
            ) as response:
                response.raise_for_status()

                event_name = "message"
                async for line in response.aiter_lines():
                    if line.startswith("event:"):
                        event_name = line[len("event:"):].strip()
                    elif line.startswith("data:"):
                        data_str = line[len("data:"):].strip()
                        try:
                            data = json.loads(data_str)
                        except json.JSONDecodeError:
                            data = {"raw": data_str}
                        yield {"event": event_name, "data": data}
                        event_name = "message"

    except httpx.ConnectError:
        logger.error("Failed to connect to AI agent at %s", url)
        yield {"event": "error", "data": {"type": "error", "message": "AI agent is unavailable"}}
    except httpx.TimeoutException:
        logger.error("AI agent timed out at %s", url)
        yield {"event": "error", "data": {"type": "error", "message": "AI agent timed out"}}
    except httpx.HTTPStatusError as exc:
        logger.error("AI agent returned HTTP %s", exc.response.status_code)
        yield {
            "event": "error",
            "data": {"type": "error", "message": f"AI agent returned HTTP {exc.response.status_code}"},
        }
    except Exception as exc:
        logger.exception("Unexpected error proxying to AI agent")
        yield {"event": "error", "data": {"type": "error", "message": "Internal proxy error"}}
