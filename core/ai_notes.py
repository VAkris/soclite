from .config import settings

def rule_based_note(alert: dict) -> str:
    at = alert.get("alert_type","Alert")
    usr = alert.get("user","(unknown)")
    sev = alert.get("severity","medium")
    tips = []
    if "mailbox" in at.lower() or "forward" in at.lower():
        tips = ["Remove malicious rules", "Reset password + enforce MFA", "Audit recent forwarding"]
    elif "consent" in at.lower() or "role" in at.lower() or "admin" in at.lower():
        tips = ["Review role/consent change", "Validate change ticket", "Revoke excess permissions"]
    elif "travel" in at.lower() or "new country" in at.lower():
        tips = ["Verify user location", "Investigate IP/device", "Reset credentials if unrecognized"]
    else:
        tips = ["Review sign-in history", "Check device health/EPP", "Consider password reset"]
    return (f"{at} involving {usr} (severity: {sev}). "
            f"Potential account compromise or risky change. "
            f"Next steps: 1) {tips[0]} 2) {tips[1]} 3) {tips[2]}.")

def triage_note_for_alert(alert: dict) -> str:
    # LLM optional — use rule-based to keep costs low initially
    return rule_based_note(alert)
