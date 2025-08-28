# SOC-Lite for SaaS — MS365 MVP (Expanded)

Features:
- **Alerts** with filters (severity, category, keyword, date range) and save snapshot
- **Incidents** page with simple visuals (counts by severity, top users, top alert types)
- **AI SOC Notes** (rule-based notes now; swap to LLM anytime)
- **Risk Dashboard** (UEBA-lite entity scoring)
- **Attack Simulator** (dry-run stubs)
- **Mini-SOAR** (1-click actions — stubs; wire Graph API later)
- **Settings** page with sample data loader

## Quickstart
```bash
cd soclite_full
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
