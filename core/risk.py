import pandas as pd

def _ensure_priority(df: pd.DataFrame) -> pd.DataFrame:
    """Guarantee df has a 'priority' column; derive it if missing."""
    out = df.copy()
    if "priority" in out.columns:
        return out

    # Derive severity score from text if not present
    sev_map = {"high": 90, "medium": 60, "low": 30}
    out["sev_score"] = (
        out.get("severity", pd.Series("", index=out.index))
          .astype(str).str.lower().map(sev_map).fillna(40)
    )

    # Derive flags from alert_type text
    at = out.get("alert_type", pd.Series("", index=out.index)).astype(str)
    out["is_mailbox_rule"] = at.str.contains("mailbox rule|inbox forwarding", case=False, na=False)
    out["is_impossible_travel"] = at.str.contains("impossible travel|atypical travel|new country", case=False, na=False)
    out["is_priv_escalation"] = at.str.contains("role|consent|admin", case=False, na=False)

    # Priority formula (same shape as detections.py)
    out["priority"] = (
        out["sev_score"]
        + out["is_impossible_travel"].astype(int) * 15
        + out["is_priv_escalation"].astype(int) * 20
        + out["is_mailbox_rule"].astype(int) * 10
    )
    return out

def score_entities(alerts: pd.DataFrame) -> pd.DataFrame:
    if alerts.empty:
        return pd.DataFrame(columns=["entity", "score", "reasons"])

    df = _ensure_priority(alerts)

    # Group by user principal name as the "entity"
    g = df.groupby(df.get("user", pd.Series("(unknown)", index=df.index)))
    rows = []
    for user, sub in g:
        base = sub["priority"].mean()

        # If flags don't exist (edge case), derive boolean sums safely
        def has(col): return col in sub.columns and sub[col].any()

        priv_sum = int(sub.get("is_priv_escalation", pd.Series(False, index=sub.index)).sum())
        travel_sum = int(sub.get("is_impossible_travel", pd.Series(False, index=sub.index)).sum())
        mailbox_sum = int(sub.get("is_mailbox_rule", pd.Series(False, index=sub.index)).sum())

        score = min(100, round((base / 1.5) + priv_sum * 8 + travel_sum * 6 + mailbox_sum * 4, 1))

        reasons = []
        if has("is_priv_escalation") and sub["is_priv_escalation"].any():
            reasons.append("Privileged change events")
        if has("is_impossible_travel") and sub["is_impossible_travel"].any():
            reasons.append("Atypical geo sign-ins")
        if has("is_mailbox_rule") and sub["is_mailbox_rule"].any():
            reasons.append("Mailbox rule activity")
        if not reasons:
            reasons.append("General alert volume")

        rows.append({"entity": user or "(unknown)", "score": score, "reasons": ", ".join(reasons)})

    return pd.DataFrame(rows)

def risk_summary(df: pd.DataFrame):
    if df.empty:
        return {"avg": 0, "high_count": 0, "trend": "n/a"}
    return {"avg": df["score"].mean(), "high_count": int((df["score"] >= 75).sum()), "trend": "↔︎"}
