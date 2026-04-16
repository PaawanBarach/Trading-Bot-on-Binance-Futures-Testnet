import hmac
import hashlib
import time
from typing import Any

import httpx


class BinanceAPIError(Exception):
    pass


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(timeout=30.0)

    def __del__(self):
        self._client.close()

    def _sign(self, params: dict) -> str:
        query_string = "&".join([f"{k}={v}" for k, v in sorted(params.items())])
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        params = params or {}
        url = f"{self.base_url}{endpoint}"

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._sign(params)

        headers = {"X-MBX-APIKEY": self.api_key}

        if method.upper() == "GET":
            if params:
                url = f"{url}?{'&'.join([f'{k}={v}' for k, v in sorted(params.items())])}"
            response = self._client.request(method=method, url=url, headers=headers)
        else:
            if signed:
                url = f"{url}?{'&'.join([f'{k}={v}' for k, v in sorted(params.items())])}"
                response = self._client.request(method=method, url=url, headers=headers)
            else:
                response = self._client.request(
                    method=method, url=url, json=params, headers=headers
                )

        if response.status_code >= 400:
            error_data = response.json()
            raise BinanceAPIError(error_data.get("msg", f"HTTP {response.status_code} error"))

        return response.json()