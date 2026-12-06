from typing import Any
import httpx
from backend.app.core.config import settings


class N8NClient:
    def __init__(self):
        self.enabled = settings.n8n_enabled
        self.webhook_url = settings.n8n_webhook_url
        self.status_webhook_url = settings.n8n_status_webhook_url
        self.timeout = settings.n8n_timeout

    async def send_event(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "skipped": True, "reason": "n8n integration disabled by configuration"}
        url = self.webhook_url
        body = {"action": action, **payload}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(url, json=body)
                # n8n may return non-json
                try:
                    resp = r.json()
                except Exception:
                    resp = {"text": r.text[:1000]}
                if r.status_code >= 400:
                    return {"ok": False, "status_code": r.status_code, "response": resp, "url": url}
                return {"ok": True, "status_code": r.status_code, "response": resp, "url": url}
        except Exception as e:
            return {"ok": False, "error": str(e), "url": url}

    async def send_status(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "skipped": True, "reason": "n8n integration disabled by configuration"}
        url = self.status_webhook_url
        body = {"action": action, **payload}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(url, json=body)
                try:
                    resp = r.json()
                except Exception:
                    resp = {"text": r.text[:1000]}
                if r.status_code >= 400:
                    return {"ok": False, "status_code": r.status_code, "response": resp, "url": url}
                return {"ok": True, "status_code": r.status_code, "response": resp, "url": url}
        except Exception as e:
            return {"ok": False, "error": str(e), "url": url}


n8n_client = N8NClient()
