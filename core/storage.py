import pandas as pd
from pathlib import Path
import random, datetime as dt

STORE = Path("data/alerts_store.csv")
SAMPLE = Path("data/sample_m365_alerts.csv")

def load_alerts() -> pd.DataFrame:
    if STORE.exists():
        return pd.read_csv(STORE)
    if SAMPLE.exists():
        return pd.read_csv(SAMPLE)
    return pd.DataFrame()

def save_alerts(df: pd.DataFrame):
    df.to_csv(STORE, index=False)

def load_sample_to_store():
    # copy SAMPLE into STORE
    if SAMPLE.exists():
        df = pd.read_csv(SAMPLE)
        df.to_csv(STORE, index=False)
