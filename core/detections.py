import pandas as pd

def run_m365_detections(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()

    # Map severity to numeric score
    sev_map = {"high": 90, "medium": 60, "low": 30}
    out["sev_score"] = out["severity"].str.lower().map(sev_map).fillna(40)

    # Simple flags
    out["is_mailbox_rule"] = out["alert_type"].str.contains("mailbox rule|inbox forwarding", case=False, na=False)
    out["is_impossible_travel"] = out["alert_type"].str.contains("impossible travel|atypical travel|new country", case=False, na=False)
    out["is_priv_escalation"] = out["alert_type"].str.contains("role|consent|admin", case=False, na=False)

    # Priority calculation
    out["priority"] = (
        out["sev_score"]
        + out["is_impossible_travel"].astype(int) * 15
        + out["is_priv_escalation"].astype(int) * 20
        + out["is_mailbox_rule"].astype(int) * 10
    )

    cols = [
        "time", "user", "alert_type", "severity", "category",
        "priority", "sev_score",
        "is_mailbox_rule", "is_impossible_travel", "is_priv_escalation",
        "raw"
    ]
    return out[cols]
