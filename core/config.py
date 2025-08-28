import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()

@dataclass
class Settings:
    tenant_id: str = os.getenv("M365_TENANT_ID", "")
    client_id: str = os.getenv("M365_CLIENT_ID", "")
    client_secret: str = os.getenv("M365_CLIENT_SECRET", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

settings = Settings()
