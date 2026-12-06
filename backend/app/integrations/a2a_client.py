from typing import Any
import httpx
from backend.app.core.config import settings


class A2APolicyClient:
    def __init__(self, base_url: str | None = None, timeout: int | None = None):
        self.base_url = (base_url or settings.policy_a2a_url).rstrip("/")
        self.timeout = timeout or settings.policy_a2a_timeout

    async def agent_card(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.get(f"{self.base_url}/.well-known/agent.json")
            r.raise_for_status()
            return r.json()

    async def health(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.get(f"{self.base_url}/health")
            r.raise_for_status()
            return r.json()

    async def review(self, *, event: dict[str, Any], proposal: dict[str, Any], task_id: str) -> dict[str, Any]:
        """Call the separate Policy Reviewer A2A service."""
        payload = {
            "jsonrpc": "2.0",
            "id": task_id,
            "method": "tasks/send",
            "params": {
                "id": task_id,
                "message": {
                    "role": "user",
                    "parts": [{"type": "text", "text": "Review this event proposal for policy compliance."}],
                    "metadata": {"event": event, "proposal": proposal},
                },
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(f"{self.base_url}/a2a/tasks/send", json=payload)
            r.raise_for_status()
            data = r.json()

        # Handle JSON-RPC error
        if isinstance(data, dict) and data.get("error"):
            err = data["error"]
            raise RuntimeError(f"A2A policy service error: {err.get('message') or err}")

        result = data.get("result", {}) if isinstance(data, dict) else {}
        artifacts = result.get("artifacts", [])
        # extract data part
        for art in artifacts:
            for part in art.get("parts", []):
                if part.get("type") == "data" and isinstance(part.get("data"), dict):
                    return {
                        "ok": True,
                        "task_id": result.get("id", task_id),
                        "agent_card_url": f"{self.base_url}/.well-known/agent.json",
                        "service_url": self.base_url,
                        "result": part["data"],
                        "raw": data,
                    }
        # fallback: maybe simple response
        raise RuntimeError("A2A policy service returned no structured review data")


a2a_policy_client = A2APolicyClient()
