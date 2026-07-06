import streamlit as st
import pandas as pd
import requests
import time

st.set_page_config(
    page_title="Financial Reconciliation Agent",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.stApp { background: linear-gradient(145deg, #0A0F1E 0%, #0D1528 50%, #0A1020 100%); min-height: 100vh; }
.main-header { background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0F2027 100%); border: 1px solid rgba(99,179,237,0.2); border-radius: 20px; padding: 36px 40px; margin-bottom: 28px; position: relative; overflow: hidden; animation: fadeSlideDown 0.6s ease both; }
.main-header::before { content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px; background: linear-gradient(90deg, #3B82F6, #06B6D4, #F59E0B, #EF4444); animation: shimmer 3s infinite linear; background-size: 200% 100%; }
@keyframes shimmer { 0% { background-position: -200% 0; } 100% { background-position: 200% 0; } }
.main-header h1 { font-size: 30px; font-weight: 800; color: #FFFFFF; margin: 0 0 6px 0; }
.main-header p { font-size: 14px; color: #94A3B8; margin: 0; }
.header-badge { display: inline-block; background: rgba(16,185,129,0.15); border: 1px solid rgba(16,185,129,0.4); color: #10B981; font-size: 11px; font-weight: 600; padding: 3px 12px; border-radius: 20px; margin-bottom: 12px; text-transform: uppercase; animation: pulse-green 2s infinite; }
@keyframes pulse-green { 0%, 100% { box-shadow: 0 0 0 0 rgba(16,185,129,0.3); } 50% { box-shadow: 0 0 0 6px rgba(16,185,129,0); } }
.upload-zone { background: rgba(15,23,42,0.8); border: 1.5px dashed rgba(99,179,237,0.3); border-radius: 16px; padding: 24px; text-align: center; transition: all 0.3s ease; }
.upload-zone:hover { border-color: rgba(59,130,246,0.7); background: rgba(59,130,246,0.05); transform: translateY(-3px); }
.upload-icon { font-size: 36px; margin-bottom: 8px; display: block; }
.upload-label { font-size: 14px; font-weight: 600; color: #CBD5E1; margin-bottom: 4px; }
.upload-sub { font-size: 12px; color: #64748B; }
.stButton > button { background: linear-gradient(135deg, #3B82F6 0%, #2563EB 50%, #1D4ED8 100%) !important; color: white !important; border: none !important; border-radius: 12px !important; font-weight: 700 !important; font-size: 15px !important; padding: 14px 28px !important; width: 100% !important; transition: all 0.3s ease !important; box-shadow: 0 4px 20px rgba(59,130,246,0.4) !important; }
.stButton > button:hover { transform: translateY(-2px) !important; box-shadow: 0 8px 30px rgba(59,130,246,0.6) !important; }
.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 24px 0; }
.kpi-card { background: rgba(15,23,42,0.9); border: 1px solid rgba(255,255,255,0.07); border-radius: 16px; padding: 20px 16px; text-align: center; transition: all 0.35s cubic-bezier(0.34, 1.56, 0.64, 1); animation: fadeScaleIn 0.5s ease both; }
.kpi-card:hover { transform: translateY(-8px) scale(1.02); box-shadow: 0 20px 40px rgba(0,0,0,0.4); }
.kpi-mismatched { border-top: 3px solid #F59E0B; }
.kpi-matched    { border-top: 3px solid #64748B; }
.kpi-added      { border-top: 3px solid #3B82F6; }
.kpi-removed    { border-top: 3px solid #EF4444; }
.kpi-icon { font-size: 26px; margin-bottom: 10px; display: block; }
.kpi-value { font-family: 'JetBrains Mono', monospace; font-size: 36px; font-weight: 700; line-height: 1; margin-bottom: 6px; }
.kpi-label { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em; color: #64748B; }
.kpi-mismatched .kpi-value { color: #F59E0B; }
.kpi-matched    .kpi-value { color: #94A3B8; }
.kpi-added      .kpi-value { color: #3B82F6; }
.kpi-removed    .kpi-value { color: #EF4444; }
.rate-card { background: rgba(15,23,42,0.9); border: 1px solid rgba(255,255,255,0.07); border-radius: 16px; padding: 20px 24px; margin-bottom: 20px; }
.rate-label { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.rate-title { font-size: 13px; font-weight: 600; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.06em; }
.rate-pct { font-size: 20px; font-weight: 700; font-family: 'JetBrains Mono', monospace; }
.rate-track { background: rgba(255,255,255,0.06); border-radius: 8px; height: 10px; overflow: hidden; }
.rate-fill { height: 10px; border-radius: 8px; animation: growBar 1.2s cubic-bezier(0.34, 1.2, 0.64, 1) both; animation-delay: 0.3s; }
@keyframes growBar { from { width: 0 !important; } }
.section-title { font-size: 18px; font-weight: 700; color: #F1F5F9; margin: 28px 0 14px 0; display: flex; align-items: center; gap: 10px; }
.section-title::after { content: ''; flex: 1; height: 1px; background: linear-gradient(90deg, rgba(99,179,237,0.3), transparent); }
.summary-box { background: rgba(15,23,42,0.9); border: 1px solid rgba(255,255,255,0.07); border-radius: 16px; padding: 24px 28px; }
.stDownloadButton > button { background: linear-gradient(135deg, #0F2027, #1E3A5F) !important; color: #60A5FA !important; border: 1px solid rgba(59,130,246,0.4) !important; border-radius: 10px !important; font-weight: 600 !important; }
.stDownloadButton > button:hover { background: linear-gradient(135deg, #1E3A5F, #2563EB) !important; color: #FFFFFF !important; }
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-thumb { background: rgba(99,179,237,0.3); border-radius: 4px; }
@keyframes fadeSlideDown { from { opacity: 0; transform: translateY(-20px); } to { opacity: 1; transform: translateY(0); } }
@keyframes fadeScaleIn { from { opacity: 0; transform: scale(0.92); } to { opacity: 1; transform: scale(1); } }
</style>
""", unsafe_allow_html=True)


# ── Constants ─────────────────────────────────────────────────────────────────

REMARKS_MAP = {
    "Mismatched": "Value updated - verify with source",
    "Matched":    "No difference detected",
    "Added":      "Only in Statement 2 - new entry",
    "Removed":    "Only in Statement 1 - missing now",
}

# Columns to HIDE from table (internal/technical)
HIDE_COLS = {"original", "differences", "changed_fields", "matched_by", "source", "status"}

# Display column order
COL_ORDER = ["S.No", "Status", "date", "account_number", "debit", "credit",
             "balance", "description", "What Changed", "Remarks"]


# ── Styling ───────────────────────────────────────────────────────────────────

def style_row(row):
    tints = {
        "Mismatched": "background-color: rgba(245,158,11,0.05);",
        "Matched":    "background-color: rgba(100,116,139,0.03);",
        "Added":      "background-color: rgba(59,130,246,0.05);",
        "Removed":    "background-color: rgba(239,68,68,0.06);",
    }
    return [tints.get(row.get("Status", ""), "")] * len(row)


def color_status(val):
    return {
        "Mismatched": "background-color:#431407;color:#F59E0B;font-weight:700;border-radius:4px;",
        "Matched":    "background-color:#0F172A;color:#94A3B8;font-weight:700;border-radius:4px;",
        "Added":      "background-color:#082F49;color:#3B82F6;font-weight:700;border-radius:4px;",
        "Removed":    "background-color:#450A0A;color:#EF4444;font-weight:700;border-radius:4px;",
    }.get(val, "")


def color_what_changed(val):
    """Highlight the What Changed column amber if it has content."""
    if val and val != "—":
        return "color:#FCD34D;font-size:11px;"
    return "color:#475569;font-size:11px;"


# ── Row flattener ─────────────────────────────────────────────────────────────

def _flatten_changed_fields(changed_fields: dict) -> str:
    """
    Convert changed_fields dict → readable string for table.
    e.g. {"_credit": {"json_a": 5000, "json_b": 4500}}
       → "credit: 5000 → 4500"

    Shows WHAT changed and the before/after values.
    """
    if not changed_fields or not isinstance(changed_fields, dict):
        return "—"

    parts = []
    field_labels = {
        "_date":        "Date",
        "_account":     "Account",
        "_debit":       "Debit",
        "_credit":      "Credit",
        "_balance":     "Balance",
        "_description": "Description",
        "Date":         "Date",
        "Account Number": "Account",
        "Debit":        "Debit",
        "Credit":       "Credit",
        "Balance":      "Balance",
        "Description":  "Description",
    }
    for field, vals in changed_fields.items():
        label = field_labels.get(field, field.replace("_", "").title())
        if isinstance(vals, dict):
            # get values regardless of key names (json_a/json_b or label names)
            values = list(vals.values())
            v_a = values[0] if len(values) > 0 else "?"
            v_b = values[1] if len(values) > 1 else "?"
            parts.append(f"{label}: {v_a} → {v_b}")
        else:
            parts.append(f"{label}: {vals}")

    return " | ".join(parts) if parts else "—"


def build_dataframe(result: dict) -> pd.DataFrame:
    """
    Flatten all 4 buckets into one DataFrame.

    Key fix: mismatched rows get a readable "What Changed" column
    showing exactly which fields differ and before/after values.
    """
    all_rows = []

    for items, status in [
        (result.get("mismatched", []), "Mismatched"),
        (result.get("matched",    []), "Matched"),
        (result.get("added",      []), "Added"),
        (result.get("removed",    []), "Removed"),
    ]:
        for item in items:
            row = {}

            # Flatten changed_fields → human readable string
            cf = item.get("changed_fields", {})
            row["What Changed"] = _flatten_changed_fields(cf) if status == "Mismatched" else "—"

            # Copy all scalar fields except hidden ones
            for k, v in item.items():
                if k.lower() in HIDE_COLS:
                    continue
                if isinstance(v, (dict, list)):
                    continue
                row[k] = v

            row["Status"]  = status
            row["Remarks"] = REMARKS_MAP.get(status, "—")
            all_rows.append(row)

    df = pd.DataFrame(all_rows)
    if df.empty:
        return df

    df.reset_index(drop=True, inplace=True)
    df.index += 1
    df.insert(0, "S.No", df.index)

    # Reorder columns — only include cols that exist
    ordered = [c for c in COL_ORDER if c in df.columns]
    rest    = [c for c in df.columns if c not in COL_ORDER]
    df = df[ordered + rest]

    return df


# ── HEADER ────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="main-header">
    <div class="header-badge">🤖 AI Powered</div>
    <h1>💰 Financial Reconciliation Agent</h1>
    <p>Upload any two JSON files — tracks what changed, what stayed, what was added or removed</p>
</div>
""", unsafe_allow_html=True)


# ── UPLOAD ────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">📂 Upload Files</div>', unsafe_allow_html=True)
col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    <div class="upload-zone">
        <span class="upload-icon">🏦</span>
        <div class="upload-label">Statement 1 — JSON A</div>
        <div class="upload-sub">Any JSON format — bank, BOM, invoice...</div>
    </div>
    """, unsafe_allow_html=True)
    file1 = st.file_uploader("Statement 1", type=["json"], key="stmt1", label_visibility="collapsed")

with col2:
    st.markdown("""
    <div class="upload-zone">
        <span class="upload-icon">📘</span>
        <div class="upload-label">Statement 2 — JSON B</div>
        <div class="upload-sub">Any JSON format — bank, BOM, invoice...</div>
    </div>
    """, unsafe_allow_html=True)
    file2 = st.file_uploader("Statement 2", type=["json"], key="stmt2", label_visibility="collapsed")

st.markdown("<br>", unsafe_allow_html=True)
run = st.button("🚀 Run Reconciliation", use_container_width=True)


# ── RUN ───────────────────────────────────────────────────────────────────────

if run:
    if not file1 or not file2:
        st.warning("⚠️ Please upload **both** JSON files before running.")
        st.stop()

    progress = st.progress(0)
    msg      = st.empty()

    for text, pct in [
        ("📂 Loading Statement 1...",  20),
        ("📘 Loading Statement 2...",  40),
        ("🔍 Comparing Records...",    60),
        ("📊 Building Results...",     80),
        ("✅ Finalizing Dashboard...", 100),
    ]:
        msg.info(text)
        progress.progress(pct)
        time.sleep(0.4)

    msg.empty()
    progress.empty()

    try:
        response = requests.post(
            "http://localhost:8000/reconcile",
            files={
                "statement1": (file1.name, file1, "application/json"),
                "statement2": (file2.name, file2, "application/json"),
            },
            timeout=60,
        )
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend at `localhost:8000`. Start FastAPI first:\n```\nuvicorn app:app --reload\n```")
        st.stop()

    if response.status_code != 200:
        st.error(f"❌ Backend error {response.status_code}: {response.text}")
        st.stop()

    # ── Parse backend response ────────────────────────────────────────────────
    # Backend: { "status": "success", "sources": {...}, "result": { matched, mismatched, added, removed, summary } }
    data    = response.json()
    result  = data["result"]
    summary = result["summary"]

    mismatched = summary.get("mismatched_count", 0)
    matched    = summary.get("matched_count",    0)
    added      = summary.get("added_count",      0)
    removed    = summary.get("removed_count",    0)
    # Build flat DataFrame — row count must exactly match summary counts
    df = build_dataframe(result)
    if df.empty:
        st.warning("No transactions returned from backend.")
        st.stop()

    # Total always comes from backend summary — never recalculated from df
    total = mismatched + matched + added + removed

    st.session_state.recon_df      = df
    st.session_state.recon_summary = {
        "mismatched": mismatched,
        "matched":    matched,
        "added":      added,
        "removed":    removed,
        "total":      total,   # from summary, not len(df)
    }
    st.session_state.active_filter = "All"
    st.session_state.has_results   = True


# ── RENDER RESULTS ────────────────────────────────────────────────────────────

if st.session_state.get("has_results"):

    df         = st.session_state.recon_df
    s          = st.session_state.recon_summary
    mismatched = s["mismatched"]
    matched    = s["matched"]
    added      = s["added"]
    removed    = s["removed"]
    total      = s["total"]
    stable_pct = round(matched / max(total, 1) * 100, 1)

    st.success("✅ Reconciliation completed successfully!")

    # ── KPI Cards ─────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-card kpi-mismatched">
            <span class="kpi-icon">🔄</span>
            <div class="kpi-value">{mismatched}</div>
            <div class="kpi-label">Mismatched</div>
        </div>
        <div class="kpi-card kpi-matched">
            <span class="kpi-icon">⚪</span>
            <div class="kpi-value">{matched}</div>
            <div class="kpi-label">Matched</div>
        </div>
        <div class="kpi-card kpi-added">
            <span class="kpi-icon">➕</span>
            <div class="kpi-value">{added}</div>
            <div class="kpi-label">Added</div>
        </div>
        <div class="kpi-card kpi-removed">
            <span class="kpi-icon">🗑</span>
            <div class="kpi-value">{removed}</div>
            <div class="kpi-label">Removed</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Stability Rate ─────────────────────────────────────────────────────────
    bar_color = "#10B981" if stable_pct >= 70 else "#F59E0B" if stable_pct >= 40 else "#EF4444"
    st.markdown(f"""
    <div class="rate-card">
        <div class="rate-label">
            <span class="rate-title">Overall Stability Rate (Matched)</span>
            <span class="rate-pct" style="color:{bar_color}">{stable_pct}%</span>
        </div>
        <div class="rate-track">
            <div class="rate-fill" style="width:{stable_pct}%;background:linear-gradient(90deg,{bar_color}CC,{bar_color})"></div>
        </div>
        <div style="margin-top:8px;font-size:12px;color:#64748B">
            {matched} of {total} transactions remained matched
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Filter Buttons ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">🔍 Transaction Explorer</div>', unsafe_allow_html=True)

    if "active_filter" not in st.session_state:
        st.session_state.active_filter = "All"

    filter_btns = [
        ("All",        "⬜", "#94A3B8", total),
        ("Mismatched", "🔄", "#F59E0B", mismatched),
        ("Matched",    "⚪", "#64748B", matched),
        ("Added",      "➕", "#3B82F6", added),
        ("Removed",    "🗑", "#EF4444", removed),
    ]

    btn_cols = st.columns(5)
    for i, (label, icon, color, count) in enumerate(filter_btns):
        with btn_cols[i]:
            if st.button(f"{icon} {label}\n{count}", key=f"btn_{label}", use_container_width=True):
                st.session_state.active_filter = label
                st.rerun()

    # ── Search ────────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    search = st.text_input("🔎 Search by date / account / amount / description",
                           placeholder="Type to filter...")

    filtered = df.copy()
    if st.session_state.active_filter != "All":
        filtered = filtered[filtered["Status"] == st.session_state.active_filter]
    if search:
        mask = filtered.astype(str).apply(
            lambda col: col.str.contains(search, case=False, na=False)
        ).any(axis=1)
        filtered = filtered[mask]

    # ── Active filter badge ───────────────────────────────────────────────────
    active_meta = {
        "All":        ("⬜", "#94A3B8", "Showing all transactions"),
        "Mismatched": ("🔄", "#F59E0B", "Showing only Mismatched"),
        "Matched":    ("⚪", "#64748B", "Showing only Matched"),
        "Added":      ("➕", "#3B82F6", "Showing only Added"),
        "Removed":    ("🗑", "#EF4444", "Showing only Removed"),
    }
    a_icon, a_color, a_text = active_meta.get(st.session_state.active_filter,
                                               ("⬜", "#94A3B8", ""))
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;padding:10px 16px;
                background:rgba(15,23,42,0.7);border-radius:10px;border:1px solid {a_color}33">
        <span style="font-size:16px">{a_icon}</span>
        <span style="font-size:13px;font-weight:600;color:{a_color}">{a_text}</span>
        <span style="margin-left:auto;font-size:12px;color:#64748B;
                     font-family:'JetBrains Mono',monospace">{len(filtered)} records</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Results Table ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📋 Reconciliation Results</div>',
                unsafe_allow_html=True)

    style_map = {}
    if "Status" in filtered.columns:
        style_map["Status"] = color_status
    if "What Changed" in filtered.columns:
        style_map["What Changed"] = color_what_changed

    styled = filtered.style.apply(style_row, axis=1)
    for col, fn in style_map.items():
        styled = styled.map(fn, subset=[col])

    styled = styled.set_properties(**{
        "font-size":   "12px",
        "font-family": "Inter, sans-serif",
    })

    st.dataframe(styled, use_container_width=True, height=560, hide_index=True)

    st.markdown(f"""
    <div style="text-align:right;font-size:12px;color:#64748B;
                margin-top:-8px;margin-bottom:16px">
        Showing <b style="color:#94A3B8">{len(filtered)}</b> of
        <b style="color:#94A3B8">{total}</b> transactions
    </div>
    """, unsafe_allow_html=True)

    # ── Downloads ─────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">⬇️ Export</div>', unsafe_allow_html=True)

    dl1, dl2, dl3, dl4 = st.columns(4)

    for col, status, label, fname in [
        (dl1, "Mismatched", "🔄 Mismatched", "mismatched"),
        (dl2, "Matched",    "⚪ Matched",    "matched"),
        (dl3, "Added",      "➕ Added",      "added"),
        (dl4, "Removed",    "🗑 Removed",    "removed"),
    ]:
        with col:
            section_df = df[df["Status"] == status]
            st.download_button(
                label=f"⬇️ {label} ({len(section_df)})",
                data=section_df.replace("—", "-").replace("🔄", "Mismatched").replace("📌", "Added").replace("🗑", "Removed").to_csv(index=False).encode("utf-8-sig"),
                file_name=f"reconciliation_{fname}.csv",
                mime="text/csv",
                use_container_width=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)
    st.download_button(
        label="⬇️ Download Full Report (CSV)",
        data=df.replace("—", "-").replace("🔄", "Mismatched").replace("📌", "Added").replace("🗑", "Removed").to_csv(index=False).encode("utf-8-sig"),
        file_name="reconciliation_full_report.csv",
        mime="text/csv",
        use_container_width=True,
    )

    # ── Summary ───────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📊 Summary</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="summary-box">
        <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 0;">
            <span style="font-size:14px;font-weight:600;color:#94A3B8;
                         text-transform:uppercase;letter-spacing:0.08em;">
                🧾 Total Processed
            </span>
            <span style="font-family:'JetBrains Mono',monospace;font-size:32px;
                         font-weight:800;color:#F1F5F9;">{total}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)