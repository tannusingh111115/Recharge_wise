import csv
import io
import os
from typing import Any, Dict, List, Optional
import httpx


class SourceConfigurationError(Exception):
    """Raised when an external authorised API or feed is not configured."""


class SourceFetchError(Exception):
    """Raised when an external source fails to respond cleanly."""


class BaseSourceAdapter:
    adapter_key = "base"

    def fetch_plans(self, payload: Optional[Any] = None) -> List[Dict[str, Any]]:
        raise NotImplementedError


class AuthorisedFeedAdapter(BaseSourceAdapter):
    """Generic adapter for authorised operator/TRAI/subscription JSON feeds.
    Does not bypass CAPTCHAs, auth walls, or anti-bot protections.
    """

    def __init__(self, adapter_key: str, env_url_var: str = "", env_key_var: str = ""):
        self.adapter_key = adapter_key
        self.env_url_var = env_url_var
        self.env_key_var = env_key_var

    def fetch_plans(self, payload: Optional[Any] = None) -> List[Dict[str, Any]]:
        if payload and isinstance(payload, list):
            return payload

        url = os.environ.get(self.env_url_var, "").strip() if self.env_url_var else ""
        if not url:
            raise SourceConfigurationError(
                f"Adapter '{self.adapter_key}' requires an authorised feed URL "
                f"({self.env_url_var or 'configure via Admin or .env'}). "
                "Use Admin CSV/JSON import for manual verified updates."
            )

        headers = {}
        token = os.environ.get(self.env_key_var, "").strip() if self.env_key_var else ""
        if token:
            headers["Authorization"] = f"Bearer {token}"

        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.get(url, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                return data if isinstance(data, list) else data.get("plans", [])
        except Exception as exc:
            raise SourceFetchError(f"Failed to fetch {self.adapter_key}: {exc}") from exc


class CSVImportAdapter(BaseSourceAdapter):
    adapter_key = "csv_import"

    def fetch_plans(self, payload: Optional[Any] = None) -> List[Dict[str, Any]]:
        if not payload:
            return []
        if isinstance(payload, list):
            return payload
        if isinstance(payload, str):
            reader = csv.DictReader(io.StringIO(payload))
            return [dict(row) for row in reader]
        return []


ADAPTER_REGISTRY: Dict[str, BaseSourceAdapter] = {
    "jio_official": AuthorisedFeedAdapter("jio_official", "JIO_FEED_URL", "JIO_FEED_TOKEN"),
    "airtel_official": AuthorisedFeedAdapter("airtel_official", "AIRTEL_FEED_URL", "AIRTEL_FEED_TOKEN"),
    "vi_official": AuthorisedFeedAdapter("vi_official", "VI_FEED_URL", "VI_FEED_TOKEN"),
    "bsnl_official": AuthorisedFeedAdapter("bsnl_official", "BSNL_FEED_URL", "BSNL_FEED_TOKEN"),
    "trai_tariffs": AuthorisedFeedAdapter("trai_tariffs", "TRAI_API_ENDPOINT", "TRAI_API_KEY"),
    "ott_providers": AuthorisedFeedAdapter("ott_providers", "OTT_FEED_URL", "OTT_FEED_TOKEN"),
    "ai_providers": AuthorisedFeedAdapter("ai_providers", "AI_FEED_URL", "AI_FEED_TOKEN"),
    "productivity_providers": AuthorisedFeedAdapter("productivity_providers", "PRODUCTIVITY_FEED_URL", "PRODUCTIVITY_FEED_TOKEN"),
    "partner_feed": AuthorisedFeedAdapter("partner_feed", "PARTNER_FEED_URL", "PARTNER_FEED_TOKEN"),
    "csv_import": CSVImportAdapter(),
}
