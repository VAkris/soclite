import requests
import pandas as pd
from .config import settings

AUTH_URL = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
GRAPH = "https://graph.microsoft.com/v1.0"

class GraphClient:
    def __init__(self, tenant, client_id, client_secret):
        self.tenant = tenant
        self.client_id = client_id
        self.client_secret = client_secret
        self.token = None

    @classmethod
    def from_env(cls):
        return cls(settings.tenant_id, settings.client_id, settings.client_secret)

    def _token(self):
        if self.token:
            return self.token
        if not (self.tenant and self.client_id and self.client_secret):
            return None  # offline demo
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        }
        r = requests.post(AUTH_URL.format(tenant=self.tenant), data=data, timeout=20)
        r.raise_for_status()
        self.token = r.json()["access_token"]
        return self.token

    def _get(self, path, params=None):
        tok = self._token()
        if not tok:
            raise RuntimeError("No token; offline mode")
        hdr = {"Authorization": f"Bearer {tok}"}
        r = requests.get(GRAPH + path, headers=hdr, params=params or {}, timeout=20)
        r.raise_for_status()
        return r.json()

    def fetch_recent_alerts(self) -> pd.DataFrame:
        # Try Graph; else return empty for offline mode (use sample store)
        try:
            js = self._get("/security/alerts_v2?$top=100")
            rows = []
            for a in js.get("value", []):
                rows.append({
                    "time": a.get("createdDateTime"),
                    "user": a.get("userStates",[{}])[0].get("userPrincipalName","unknown"),
                    "alert_type": a.get("title"),
                    "severity": a.get("severity","medium"),
                    "category": a.get("category",""),
                    "raw": a,
                })
            return pd.DataFrame(rows)
        except Exception:
            return pd.DataFrame()
