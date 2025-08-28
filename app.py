import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, timezone

from core.config import settings
from core.m365 import GraphClient
from core.detections import run_m365_detections
from core.ai_notes import triage_note_for_alert
from core.risk import score_entities, risk_summary
from core.simulator import run_sim_tests
from core.actions import list_quick_actions, perform_action
from core.storage import load_alerts, save_alerts, load_sample_to_store

# ---------- Page config ----------
st.set_page_config(page_title="SOC-Lite for SaaS", layout="wide")

# ---------- Caching helpers ----------
@st.cache_resource
def get_client() -> GraphClient:
    """Cache the Graph client (objects are allowed in cache_resource)."""
    return GraphClient.from_env()

@st.cache_data(ttl=300)
def fetch_alerts_cached() -> pd.DataFrame:
    """Fetch alerts from Graph; fallback to stored/sample data; no unhashable args."""
    client = get_client()
    df = client.fetch_recent_alerts()
    if df is None or df.empty:
        df = load_alerts()
    return df

# ---------- UI utilities ----------
def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Global sidebar filters applied to an alerts dataframe (timezone-safe)."""
    st.sidebar.header("Filters")

    severities = sorted(df["severity"].dropna().unique().tolist()) if "severity" in df.columns else []
    categories = sorted(df["category"].dropna().unique().tolist()) if "category" in df.columns else []
    sel_sev = st.sidebar.multiselect("Severity", severities, default=severities)
    sel_cat = st.sidebar.multiselect("Category", categories, default=categories)
    kw = st.sidebar.text_input("Keyword (user or alert type)")

    q = df.copy()

    # Parse times as UTC-aware
    q["_t"] = pd.to_datetime(q.get("time"), errors="coerce", utc=True)

    # Default date range based on data (UTC)
    if q["_t"].notna().any():
        min_d = q["_t"].min().to_pydatetime().date()
        max_d = q["_t"].max().to_pydatetime().date()
    else:
        min_d = (datetime.utcnow() - timedelta(days=30)).date()
        max_d = datetime.utcnow().date()

    # Date picker → build UTC-aware start/end datetimes
    dr = st.sidebar.date_input("Date range", (min_d, max_d))
    if isinstance(dr, tuple) and len(dr) == 2:
        start_dt = datetime.combine(dr[0], datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt   = datetime.combine(dr[1], datetime.max.time()).replace(tzinfo=timezone.utc)
    else:
        start_dt = datetime.combine(min_d, datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt   = datetime.combine(max_d, datetime.max.time()).replace(tzinfo=timezone.utc)

    # Apply categorical filters
    if "severity" in q.columns and sel_sev:
        q = q[q["severity"].isin(sel_sev)]
    if "category" in q.columns and sel_cat:
        q = q[q["category"].isin(sel_cat)]

    # Time filter (both sides UTC-aware)
    mask_time = (q["_t"] >= pd.Timestamp(start_dt)) & (q["_t"] <= pd.Timestamp(end_dt))
    q = q[mask_time]

    # Keyword filter
    if kw:
        user_s = q.get("user", pd.Series("", index=q.index)).astype(str)
        type_s = q.get("alert_type", pd.Series("", index=q.index)).astype(str)
        q = q[user_s.str.contains(kw, case=False, na=False) | type_s.str.contains(kw, case=False, na=False)]

    return q.drop(columns=["_t"], errors="ignore")

def incidents_from_alerts(df: pd.DataFrame) -> pd.DataFrame:
    """Group alerts into simple incidents: per user + alert_type + day."""
    needed = {"time", "user", "alert_type", "severity"}
    if df.empty or not needed.issubset(set(df.columns)):
        return pd.DataFrame(columns=["incident_id", "start_time", "user", "alert_type", "severity", "count"])

    d = df.copy()
    d["date"] = pd.to_datetime(d["time"], errors="coerce", utc=True).dt.date
    grp = d.groupby(["user", "alert_type", "severity", "date"]).size().reset_index(name="count")
    grp["start_time"] = grp["date"].astype(str)
    grp["incident_id"] = (grp["user"] + "|" + grp["alert_type"] + "|" + grp["start_time"]).str.replace(" ", "_")
    return grp[["incident_id", "start_time", "user", "alert_type", "severity", "count"]]

# ---------- Main ----------
def main():
    st.title("SOC-Lite for SaaS — MS365 MVP (Expanded)")

    tabs = st.tabs([
        "📣 Alerts",
        "📁 Incidents",
        "🤖 AI SOC Notes",
        "📊 Risk Dashboard",
        "🧪 Attack Simulator",
        "🛠️ Mini-SOAR",
        "⚙️ Settings"
    ])

    # ----- Alerts -----
    with tabs[0]:
        st.subheader("Recent Alerts (filterable)")
        alerts_raw = fetch_alerts_cached()

        if alerts_raw.empty:
            st.info("No alerts available. Go to Settings → Load rich sample dataset.")
        else:
            filtered = sidebar_filters(alerts_raw)
            enriched = run_m365_detections(filtered) if not filtered.empty else filtered

            st.caption(f"{len(enriched)} alerts (after filters)")
            st.dataframe(enriched, use_container_width=True)

            st.download_button(
                "Download filtered alerts (CSV)",
                enriched.to_csv(index=False),
                "alerts_filtered.csv",
                "text/csv"
            )

            if st.button("Save current filtered snapshot"):
                save_alerts(enriched)
                st.success("Saved snapshot to local store (data/alerts_store.csv).")

    # ----- Incidents -----
    with tabs[1]:
        st.subheader("Incidents (grouped alerts) + visuals")
        cur = load_alerts()
        if cur.empty:
            st.warning("No saved snapshot yet. Go to Alerts → Save snapshot first.")
        else:
            inc = incidents_from_alerts(cur)
            st.dataframe(
                inc.sort_values(["start_time", "count"], ascending=[False, False]),
                use_container_width=True
            )

            col1, col2, col3 = st.columns(3)
            with col1:
                if "severity" in cur.columns:
                    s = cur["severity"].value_counts().rename_axis("severity").reset_index(name="count")
                    st.bar_chart(s.set_index("severity"))
                    st.caption("Alerts by Severity")
            with col2:
                if "user" in cur.columns:
                    u = cur["user"].value_counts().head(10).rename_axis("user").reset_index(name="count")
                    st.bar_chart(u.set_index("user"))
                    st.caption("Top Users by Alert Volume")
            with col3:
                if "alert_type" in cur.columns:
                    t = cur["alert_type"].value_counts().head(10).rename_axis("type").reset_index(name="count")
                    st.bar_chart(t.set_index("type"))
                    st.caption("Top Alert Types")

    # ----- AI SOC Notes -----
    with tabs[2]:
        st.subheader("AI-Powered SOC Notes")
        cur = load_alerts()
        if cur.empty:
            st.warning("No saved snapshot yet. Go to Alerts → Save snapshot first.")
        else:
            idx = st.selectbox(
                "Select an alert",
                cur.index,
                format_func=lambda i: f"{cur.loc[i,'alert_type']} — {cur.loc[i,'user']} — {cur.loc[i,'time']}"
            )
            note = triage_note_for_alert(cur.loc[idx].to_dict())
            st.text_area("Triage Note", note, height=260)

    # ----- Risk Dashboard -----
    with tabs[3]:
        st.subheader("Entity Risk (UEBA-lite)")
        cur = load_alerts()
        if cur.empty:
            st.warning("No saved snapshot yet. Go to Alerts → Save snapshot first.")
        else:
            scores = score_entities(cur)
            c1, c2 = st.columns([2, 1])
            with c1:
                st.dataframe(scores.sort_values("score", ascending=False), use_container_width=True)
            with c2:
                summary = risk_summary(scores)
                st.metric("Average Risk", f"{summary['avg']:.1f}")
                st.metric("High-Risk Entities (≥75)", summary["high_count"])
                st.metric("Trend (7d)", summary["trend"])

    # ----- Attack Simulator -----
    with tabs[4]:
        st.subheader("Validation — Attack Simulator (SafeBreach-lite)")
        test = st.selectbox("Choose a simulation", [
            "Mailbox Auto-Forward Rule",
            "Impossible Travel Sign-in",
            "Excessive Consent Grants"
        ])
        dry_run = st.checkbox("Dry-run (don’t change tenant)", value=True)
        if st.button("Run Simulation"):
            result = run_sim_tests(get_client(), test_name=test, dry_run=dry_run)
            st.json(result)

    # ----- Mini-SOAR -----
    with tabs[5]:
        st.subheader("One-Click Actions (stubs)")
        cur = load_alerts()
        if cur.empty:
            st.info("Save a snapshot in Alerts, then return here.")
        else:
            actions = list_quick_actions()
            a = st.selectbox("Action", actions)
            user = st.text_input("Target user (UPN/email)")
            extra = st.text_input("Extra (e.g., rule ID / domain)")
            confirm = st.checkbox("I understand this may affect my tenant if wired to Graph.")
            if st.button("Execute") and confirm:
                out = perform_action(get_client(), action=a, user=user, extra=extra)
                st.json(out)

    # ----- Settings -----
    with tabs[6]:
        st.subheader("Settings & Sample Data")
        if st.button("Load rich sample dataset"):
            load_sample_to_store()
            st.success("Loaded sample dataset into local store. Now visit Alerts → (optional filters) → Save snapshot → explore other tabs.")
        st.code(
            f"Tenant: {settings.tenant_id}\nClient ID: {settings.client_id}\nLLM: {'ON' if settings.openai_api_key else 'OFF'}"
        )

if __name__ == "__main__":
    main()
