"""
dashboard.py -- NetScan SOC Command Center
===========================================
Author: Mohamed Reda QIYAOUI
Network Intrusion Detection & Analysis System (NIDS/NIPS)

Interactive front-end for the dual-layer network anomaly detection pipeline.
SOC-style security dashboard with:
  - Dark cyber glassmorphic design (teal/cyan accents, no emojis)
  - Modular UI components & Plotly dark charts
  - 5-metric SOC KPI Command Row
  - Time series of SYN rate (flood spikes in red)
  - Donut chart of attack types (SYN Scan vs SYN Flood vs Normal)
  - Top 10 source IPs bar chart
  - Anomaly score distribution histogram
  - Filterable & sortable alerts table with colored severity badges
  - Live auto-refreshing monitor with pulse animations
  - Kernel firewall rule generation (Windows / Linux)
  - Multilingual internationalisation (FR / EN / ES)
"""

import asyncio
import base64
import json
import logging
import os
import tempfile
import time
from datetime import datetime

import pandas as pd
import streamlit as st

# Windows asyncio fix -- must be set before importing pyshark
if os.name == "nt":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

# Import core detection & alerting infrastructure
from alerting import (
    generate_firewall_rule,
    load_config as load_alert_config,
    load_security_events,
    log_security_event,
    save_config as save_alert_config,
)
from config_loader import get as cfg, load_config as load_app_config, setup_logging
from detection_engine import (
    ALERTS_FILE,
    AUDIT_LOG_FILE,
    PACKET_COLUMNS,
    WINDOW_FEATURE_COLS,
    add_alert,
    aggregate_windows,
    calibrate_baseline,
    capture_live_packets,
    clear_alerts,
    create_alert_record,
    detect_anomalies,
    detect_window_anomalies,
    extract_features,
    filter_local_packets,
    get_available_interfaces,
    get_local_ip,
    load_alerts,
    save_alerts,
    score_monitoring_window,
)
from geoip_resolver import resolve_ip_geo
from i18n import get_supported_languages, load_locale, t
from report_generator import generate_html_incident_report
from ui_charts import (
    create_anomaly_score_histogram,
    create_attack_distribution_donut,
    create_layer1_scatter,
    create_syn_timeseries_chart,
    create_top_sources_bar,
)
from ui_components import (
    compute_threat_level,
    render_alerts_table,
    render_empty_state,
    render_header,
    render_kpi_row,
    render_section_header,
    render_skeleton_chart,
    render_skeleton_kpis,
)

# ------------------------------------------------------------------------------
# SYSTEM INITIALISATION & LOGGING
# ------------------------------------------------------------------------------
_app_cfg = load_app_config()
setup_logging()
logger = logging.getLogger(__name__)

LOGO_PNG = os.path.join(os.path.dirname(__file__), "assets", "netscan_logo.png")
LOGO_SVG = os.path.join(os.path.dirname(__file__), "assets", "netscan_logo.svg")
CSS_FILE = os.path.join(os.path.dirname(__file__), "assets", "css", "dashboard.css")

# ------------------------------------------------------------------------------
# INTERNATIONALISATION
# ------------------------------------------------------------------------------
_LANG_DICT = get_supported_languages()
_LANGS = list(_LANG_DICT.keys())
_DEFAULT_LANG = cfg("app.default_language", "fr")

if "lang" not in st.session_state:
    st.session_state["lang"] = _DEFAULT_LANG


def _t(key: str, **kwargs) -> str:
    """Helper for localized strings with fallback."""
    return t(key, lang=st.session_state.get("lang", _DEFAULT_LANG), **kwargs)


def get_logo_data_uri() -> str:
    """Return data URI of NetScan logo for inline HTML."""
    if os.path.exists(LOGO_SVG):
        with open(LOGO_SVG, "rb") as f:
            return f"data:image/svg+xml;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    elif os.path.exists(LOGO_PNG):
        with open(LOGO_PNG, "rb") as f:
            return f"data:image/png;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    return ""


# ------------------------------------------------------------------------------
# PAGE CONFIGURATION & STYLES
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title=cfg("dashboard.page_title", "NetScan -- NIDS/IPS Console"),
    page_icon=LOGO_PNG if os.path.exists(LOGO_PNG) else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Hide Streamlit default chrome
st.markdown(
    """
    <style>
    header[data-testid="stHeader"] { background: transparent !important; height: auto !important; }
    .stDeployButton, [data-testid="stDeployButton"] { display: none !important; }
    #MainMenu, [data-testid="stHeaderActionElements"] { display: none !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Load external SOC CSS
if os.path.exists(CSS_FILE):
    with open(CSS_FILE, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)





# ------------------------------------------------------------------------------
# CACHED FORENSIC PCAP PIPELINE
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_and_detect_packets(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Parse PCAP file and run Layer 1 Isolation Forest detection (cached)."""
    with tempfile.NamedTemporaryFile(suffix=".pcap", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        raw_df = extract_features(tmp_path)
        analyzed_df = detect_anomalies(raw_df)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return analyzed_df


# ------------------------------------------------------------------------------
# SIDEBAR NAVIGATION
# ------------------------------------------------------------------------------
with st.sidebar:
    # Hero header in sidebar
    _logo_uri = get_logo_data_uri()
    _logo_html = f'<img src="{_logo_uri}" style="width:56px; margin-bottom:0.6rem;" />' if _logo_uri else ''
    st.markdown(
        f'''
        <div class="sidebar-hero">
            {_logo_html}
            <div class="sidebar-hero-title">NetScan<br/>Field Console</div>
            <div class="sidebar-hero-author">{_t("app_author", default="Mohamed Reda QIYAOUI")}</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    _curr_lang = st.session_state.get('lang', _DEFAULT_LANG)

    _nav_labels = [
        _t('mode_pcap', default='Analyse Forensique PCAP'),
        _t('mode_live', default='Surveillance Live'),
        _t('mode_alerts', default='Centre SOC'),
        _t('mode_audit', default='Audit & IPS'),
        _t('mode_settings', default='Parametres & Langues'),
    ]
    _nav_keys = ['pcap', 'live', 'alerts', 'audit', 'settings']

    _nav_idx = st.radio(
        'Navigation',
        options=range(len(_nav_labels)),
        format_func=lambda i: _nav_labels[i],
        label_visibility='collapsed',
        key='sidebar_nav',
    )
    _active_page = _nav_keys[_nav_idx]


# ==============================================================================
# PAGE 1 : PCAP CAPTURE FORENSICS
# ==============================================================================
if _active_page == 'pcap':
    render_section_header(_t("sec_forensic_title", default="Analyse Forensique de Fichier de Capture (.pcap / .pcapng)"), "FORENSIC ENGINE")
    st.caption(_t("sec_forensic_caption", default="Deposez une capture reseau pour executer l'analyse microscopique par paquet et l'agregation comportementale par fenetres."))

    uploaded_file = st.file_uploader(
        _t("upload_prompt", default="Glissez-deposez ou selectionnez un fichier .pcap / .pcapng"),
        type=["pcap", "pcapng"],
        help=_t("upload_help", default="Formats supportes: .pcap, .pcapng"),
        key="pcap_file_uploader",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        filename = uploaded_file.name

        with st.spinner(_t("spin_analyzing", filename=filename)):
            packet_df = load_and_detect_packets(file_bytes, filename)

        window_size = int(cfg("layer2.window_size_seconds", 5))
        with st.spinner(_t("spin_aggregating", seconds=window_size)):
            window_df = aggregate_windows(packet_df, window_size=window_size)
            window_df = detect_window_anomalies(window_df)

        # ----------------------------------------------------------------------
        # KPI COMPUTATIONS (5 METRICS)
        # ----------------------------------------------------------------------
        total_packets = len(packet_df)
        
        # Calculate duration in seconds for SYN packets/sec
        if "Timestamp" in packet_df.columns and len(packet_df) > 1:
            t_min = float(packet_df["Timestamp"].min())
            t_max = float(packet_df["Timestamp"].max())
            duration_sec = max(1.0, t_max - t_min)
        else:
            duration_sec = max(1.0, len(window_df) * window_size)

        total_syn_pkts = int(packet_df.get("SYN_Flag", 0).sum()) if "SYN_Flag" in packet_df.columns else int(window_df.get("syn_count", 0).sum())
        syn_per_sec = float(total_syn_pkts) / duration_sec

        # Active anomalies/alerts in this capture
        active_anom_windows = window_df[window_df.get("Anomaly", 1) == -1]
        active_alerts_count = len(active_anom_windows)

        # Top attacker IP
        top_attacker = "None"
        if not active_anom_windows.empty and "Src_Address" in active_anom_windows.columns:
            top_attacker = active_anom_windows["Src_Address"].value_counts().index[0]
        elif not packet_df.empty and "Src_Address" in packet_df.columns:
            anom_pkts = packet_df[packet_df.get("Anomaly", 1) == -1]
            if not anom_pkts.empty and "Src_Address" in anom_pkts.columns:
                valid_src = anom_pkts[anom_pkts["Src_Address"] != "N/A"]["Src_Address"]
                if not valid_src.empty:
                    top_attacker = valid_src.value_counts().index[0]

        # Threat Level
        port_scans = int((window_df["Anomaly_Type"] == "Port Scan").sum())
        floods = int((window_df["Anomaly_Type"] == "Flood / DDoS").sum())
        capture_threat = compute_threat_level(critical=floods, high=port_scans, lang=_curr_lang)

        # 1. Render 5-card SOC KPI Row
        render_kpi_row(
            total_packets=total_packets,
            syn_per_sec=syn_per_sec,
            active_alerts=active_alerts_count,
            top_attacker=top_attacker,
            threat_tuple=capture_threat,
            lang=_curr_lang,
        )

        st.write("")

        # ----------------------------------------------------------------------
        # 2. MAIN CHARTS (2x2 GRID)
        # ----------------------------------------------------------------------
        c_row1_left, c_row1_right = st.columns([1.5, 1])
        with c_row1_left:
            fig_syn = create_syn_timeseries_chart(window_df, lang=_curr_lang)
            st.plotly_chart(fig_syn, use_container_width=True, config={"displayModeBar": False})
        with c_row1_right:
            fig_donut = create_attack_distribution_donut(window_df, lang=_curr_lang)
            st.plotly_chart(fig_donut, use_container_width=True, config={"displayModeBar": False})

        c_row2_left, c_row2_right = st.columns([1, 1])
        with c_row2_left:
            fig_top_ips = create_top_sources_bar(packet_df, window_df, top_n=10, lang=_curr_lang)
            st.plotly_chart(fig_top_ips, use_container_width=True, config={"displayModeBar": False})
        with c_row2_right:
            scores_series = packet_df.get("anomaly_score", window_df.get("anomaly_score"))
            fig_hist = create_anomaly_score_histogram(scores_series, lang=_curr_lang)
            st.plotly_chart(fig_hist, use_container_width=True, config={"displayModeBar": False})

        # Microscopic Packet Scatter (Expandable)
        with st.expander(_t("chart_l1_expander", default="Inspection Microscopique par Paquet (Isolation Forest Niveau 1)"), expanded=False):
            fig_l1 = create_layer1_scatter(packet_df, lang=_curr_lang)
            st.plotly_chart(fig_l1, use_container_width=True, config={"displayModeBar": False})

        st.write("")

        # ----------------------------------------------------------------------
        # 3. ALERTS TABLE & REPORT EXPORT
        # ----------------------------------------------------------------------
        render_section_header(_t("sec_alerts_title", default="Registre des Alertes Detectees"), "ALERT DISPATCH")

        # Prepare alerts records from anomalous windows
        pcap_alerts = []
        for _, w in active_anom_windows.iterrows():
            src_addr = str(w.get("Src_Address", "-"))
            geo_info = resolve_ip_geo(src_addr)
            rec = {
                "time": str(w.get("time_window", "-")),
                "source_ip": src_addr,
                "geo_origin": geo_info["display"],
                "target_ip": _t("targets_count", count=int(w.get('unique_dst_ips', 1))),
                "attack_type": str(w.get("Anomaly_Type", "Anomalie")),
                "severity": "CRITICAL" if w.get("Anomaly_Type") == "Flood / DDoS" else "HIGH",
                "anomaly_score": round(float(w.get("anomaly_score", -0.85)), 4),
            }
            pcap_alerts.append(rec)

        # Render filterable, sortable alerts table with colored badges
        render_alerts_table(pcap_alerts, key_prefix="pcap_alerts", lang=_curr_lang)

        # Action Buttons: Export Report CSV & Transmit to SOC
        col_btn1, col_btn2, _ = st.columns([1.5, 1.8, 2])
        with col_btn1:
            csv_report = active_anom_windows.to_csv(index=False, sep=";").encode("utf-8-sig")
            st.download_button(
                label=_t("btn_export_csv", default="Exporter Rapport Alertes (CSV)"),
                data=csv_report,
                file_name=f"rapport_alertes_{filename}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with col_btn2:
            if not active_anom_windows.empty:
                if st.button(_t("btn_send_soc"), type="primary", use_container_width=True):
                    added_count = 0
                    for _, a_row in active_anom_windows.iterrows():
                        rec = create_alert_record(
                            src_address=a_row["Src_Address"],
                            anomaly_type=a_row["Anomaly_Type"],
                            packet_count=a_row.get("packet_count", 0),
                            unique_dst_ports=a_row.get("unique_dst_ports", 0),
                            unique_dst_ips=a_row.get("unique_dst_ips", 1),
                            syn_count=a_row.get("syn_count", 0),
                            avg_packet_length=a_row.get("avg_packet_length", 0.0),
                            time_window=a_row.get("time_window"),
                            origin=f"PCAP: {filename}",
                        )
                        add_alert(rec)
                        added_count += 1
                    st.success(_t("toast_sent_soc", count=added_count))
                    time.sleep(0.5)
                    st.rerun()

    else:
        # Empty state — no file uploaded yet, show message only
        render_empty_state(
            _t("empty_capture_title", default="En attente d'un fichier de capture"),
            _t("empty_capture_desc", default="Selectionnez ou glissez un fichier .pcap ou .pcapng ci-dessus pour lancer la detection SOC en temps reel."),
        )


# ==============================================================================
# PAGE 2 : LIVE NETWORK SURVEILLANCE
# ==============================================================================
if _active_page == 'live':
    render_section_header(_t("sec_live_title", default="Surveillance Reseau en Temps Reel (Sniffing Continu)"), "REAL-TIME MONITOR")
    st.caption(_t("live_journal", default="Calibration automatique du profil baseline puis inference continue avec rafraichissement automatique (2-3s)."))

    # State tracking
    if "live_monitoring_active" not in st.session_state:
        st.session_state.live_monitoring_active = False
    if "live_baseline_calibrated" not in st.session_state:
        st.session_state.live_baseline_calibrated = False
    if "live_scaler" not in st.session_state:
        st.session_state.live_scaler = None
    if "live_model" not in st.session_state:
        st.session_state.live_model = None
    if "live_flagged_rows" not in st.session_state:
        st.session_state.live_flagged_rows = []
    if "live_total_windows" not in st.session_state:
        st.session_state.live_total_windows = 0
    if "live_total_packets" not in st.session_state:
        st.session_state.live_total_packets = 0

    c_iface, c_dur, c_win = st.columns([2, 1, 1])
    with c_iface:
        avail_ifaces = get_available_interfaces()
        _iface_default = _t("live_iface_default")
        _iface_custom = _t("live_iface_custom")
        iface_opts = [_iface_default] + avail_ifaces + [_iface_custom]
        chosen_opt = st.selectbox(_t("live_interface"), options=iface_opts)
        if chosen_opt == _iface_custom:
            live_iface = st.text_input(_t("live_iface_name"), value="eth0")
        elif chosen_opt == _iface_default:
            live_iface = None
        else:
            live_iface = chosen_opt

    with c_dur:
        calib_dur = st.slider(_t("live_calib_slider"), min_value=5, max_value=60, value=min(60, max(5, int(cfg("live.calibration_seconds", 15)))), step=5)

    with c_win:
        win_sz = st.slider(_t("live_win_slider"), min_value=1, max_value=15, value=min(15, max(1, int(cfg("live.monitor_window_seconds", 5)))), step=1)

    btn_col1, btn_col2, _ = st.columns([1.2, 1.2, 3])
    with btn_col1:
        if not st.session_state.live_monitoring_active:
            if st.button(_t("live_start", default="Demarrer la Surveillance"), type="primary", use_container_width=True):
                st.session_state.live_monitoring_active = True
                st.session_state.live_baseline_calibrated = False
                st.session_state.live_flagged_rows = []
                st.session_state.live_total_windows = 0
                st.session_state.live_total_packets = 0
                st.rerun()

    with btn_col2:
        if st.session_state.live_monitoring_active:
            if st.button(_t("live_stop", default="Interrompre"), use_container_width=True):
                st.session_state.live_monitoring_active = False
                st.rerun()

    status_box = st.empty()
    prog_box = st.empty()
    live_kpi_box = st.empty()
    live_feed_box = st.empty()

    if st.session_state.live_monitoring_active:
        # Phase 1: Baseline Calibration
        if not st.session_state.live_baseline_calibrated:
            status_box.info(_t("live_phase1_start", seconds=calib_dur))
            pb = prog_box.progress(0.0)

            calib_start = time.time()
            calib_chunks = []
            _local_ip = get_local_ip() if cfg("live.exclude_local_ip", True) else None

            try:
                while (time.time() - calib_start) < calib_dur:
                    if not st.session_state.live_monitoring_active:
                        st.rerun()
                    elapsed = time.time() - calib_start
                    pb.progress(min(1.0, elapsed / calib_dur))
                    status_box.info(_t("live_phase1_progress", seconds=int(calib_dur - elapsed)))
                    chunk = filter_local_packets(capture_live_packets(interface=live_iface, timeout=1.5), _local_ip)
                    if not chunk.empty:
                        calib_chunks.append(chunk)

                calib_df = pd.concat(calib_chunks, ignore_index=True) if calib_chunks else pd.DataFrame(columns=PACKET_COLUMNS)
                status_box.info(_t("live_training"))

                scaler, model, _ = calibrate_baseline(
                    calib_df,
                    window_size=win_sz,
                    contamination=float(cfg("layer2.contamination", 0.02)),
                )
                st.session_state.live_scaler = scaler
                st.session_state.live_model = model
                st.session_state.live_baseline_calibrated = True
                prog_box.empty()
                status_box.success(_t("live_calib_done"))
                time.sleep(0.8)
                st.rerun()
            except (PermissionError, RuntimeError) as pe:
                st.session_state.live_monitoring_active = False
                prog_box.empty()
                status_box.error(str(pe))
            except Exception as e_cal:
                st.session_state.live_monitoring_active = False
                prog_box.empty()
                status_box.error(_t("live_calib_error", error=e_cal))

        # Phase 2: Active Monitoring Loop
        else:
            status_box.success(_t("live_active"))
            try:
                _local_ip = get_local_ip() if cfg("live.exclude_local_ip", True) else None
                window_raw = filter_local_packets(
                    capture_live_packets(interface=live_iface, timeout=float(win_sz)),
                    _local_ip,
                )
                st.session_state.live_total_windows += 1
                st.session_state.live_total_packets += len(window_raw)

                if not window_raw.empty:
                    scored_df = score_monitoring_window(
                        window_raw,
                        st.session_state.live_scaler,
                        st.session_state.live_model,
                        window_size=win_sz,
                    )
                    anomalies = scored_df[scored_df["Anomaly"] == -1]

                    for _, row in anomalies.iterrows():
                        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        row_dict = row.to_dict()
                        row_dict["timestamp_str"] = now_str
                        st.session_state.live_flagged_rows.append(row_dict)

                        # Create alert record & audit log
                        alt = create_alert_record(
                            src_address=row["Src_Address"],
                            anomaly_type=row["Anomaly_Type"],
                            packet_count=row.get("packet_count", 0),
                            unique_dst_ports=row.get("unique_dst_ports", 0),
                            unique_dst_ips=row.get("unique_dst_ips", 1),
                            syn_count=row.get("syn_count", 0),
                            avg_packet_length=row.get("avg_packet_length", 0.0),
                            time_window=row.get("time_window"),
                            origin=_t("live_origin", iface=live_iface or _t("live_iface_default_name")),
                        )
                        add_alert(alt)
                        log_security_event({
                            "anomaly_type": row["Anomaly_Type"],
                            "src_ip": row["Src_Address"],
                            "packet_count": int(row.get("packet_count", 0)),
                            "unique_ports": int(row.get("unique_dst_ports", 0)),
                            "timestamp": now_str,
                            "severity": "CRITICAL" if row["Anomaly_Type"] in ("Port Scan", "Flood / DDoS") else "HIGH",
                        })

            except Exception as e_mon:
                st.session_state.live_monitoring_active = False
                status_box.error(_t("live_stopped_error", error=e_mon))

    # Display Live KPIs & Incident Feed
    if st.session_state.live_baseline_calibrated or st.session_state.live_flagged_rows:
        flagged_df = pd.DataFrame(st.session_state.live_flagged_rows)
        scans_count = int((flagged_df["Anomaly_Type"] == "Port Scan").sum()) if not flagged_df.empty else 0
        floods_count = int((flagged_df["Anomaly_Type"] == "Flood / DDoS").sum()) if not flagged_df.empty else 0
        live_threat = compute_threat_level(critical=floods_count, high=scans_count, lang=_curr_lang)

        with live_kpi_box.container():
            render_kpi_row(
                total_packets=st.session_state.live_total_packets,
                syn_per_sec=float(len(st.session_state.live_flagged_rows)),
                active_alerts=len(st.session_state.live_flagged_rows),
                top_attacker=flagged_df["Src_Address"].value_counts().index[0] if not flagged_df.empty else "None",
                threat_tuple=live_threat,
                lang=_curr_lang,
            )

        with live_feed_box.container():
            render_section_header(_t("sec_live_stream_title", default="Flux des Incidents en Direct (Pulsation Active)"), "LIVE STREAM")
            if flagged_df.empty:
                st.info(_t("live_no_anomaly", default="Trafic nominal. Aucune anomalie detectee dans les fenetres d'analyse."))
            else:
                # Render the latest alerts with pulse animation
                for idx, al in enumerate(reversed(st.session_state.live_flagged_rows[-8:])):
                    is_new = (idx == 0)
                    pulse_class = "live-alert-pulse" if is_new else ""
                    src_ip = al.get('Src_Address', '-')
                    geo_info = resolve_ip_geo(src_ip)
                    st.markdown(
                        f"""
                        <div class="threat-card threat-critical {pulse_class}">
                            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.8rem; flex-wrap:wrap;">
                                <div>
                                    <span class="threat-level-pill threat-level-critical">{_t("severity_critical")}</span>
                                    <span class="ns-card-title">{al.get('Anomaly_Type', _t("live_anomaly_fallback"))}</span>
                                    <span class="ns-ip" style="margin-left:0.7rem;">{src_ip}</span>
                                    <span class="ns-info" style="margin-left:0.7rem; font-size:0.95rem;">{geo_info['display']}</span>
                                </div>
                                <div class="ns-card-time">{al.get('timestamp_str', '')}</div>
                            </div>
                            <div class="ns-card-meta" style="margin-top:0.45rem; margin-bottom:0;">
                                {_t("field_packets")}: <span class="ns-warn">{al.get('packet_count', 0)}</span> &nbsp;/&nbsp;
                                {_t("field_target_ports")}: <span class="ns-alert">{al.get('unique_dst_ports', 0)}</span> &nbsp;/&nbsp;
                                {_t("field_syn_flags")}: <span class="ns-amber">{al.get('syn_count', 0)}</span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    elif not st.session_state.live_monitoring_active:
        render_empty_state(
            _t("empty_live_title", default="Surveillance Inactive"),
            _t("empty_live_desc", default="Selectionnez une interface et cliquez sur 'Demarrer la Surveillance' pour activer le monitoring temps reel."),
        )

    # Auto-refresh cycle (every 2-3s) when monitoring is active
    if st.session_state.live_monitoring_active and st.session_state.live_baseline_calibrated:
        time.sleep(2.0)
        st.rerun()


# ==============================================================================
# PAGE 3 : SOC INCIDENT & ALERT NOTIFICATION CENTER
# ==============================================================================
if _active_page == 'alerts':
    render_section_header(_t("sec_soc_title", default="Centre de Gestion des Incidents SOC"), "INCIDENT REGISTRY")
    st.caption(_t("sec_soc_caption", default="Registre consolide des attaques analysees avec regles de mitigation pare-feu et rapports d'incident."))

    alerts_list = load_alerts()
    tot_alerts = len(alerts_list)
    crit_alerts = sum(1 for a in alerts_list if a.get("severity") == "CRITICAL")
    high_alerts = sum(1 for a in alerts_list if a.get("severity") == "HIGH")
    soc_threat = compute_threat_level(crit_alerts, high_alerts, lang=_curr_lang)

    # Render SOC KPI Command Bar
    render_kpi_row(
        total_packets=sum(a.get("packet_count", 0) for a in alerts_list),
        syn_per_sec=float(sum(a.get("syn_count", 0) for a in alerts_list) / max(1, tot_alerts)),
        active_alerts=tot_alerts,
        top_attacker=alerts_list[0].get("src_address", "None") if alerts_list else "None",
        threat_tuple=soc_threat,
        lang=_curr_lang,
    )

    st.write("")

    # Actions Toolbar
    col_s1, col_s2, col_act = st.columns([1.5, 2.5, 1.2])
    all_label_f = _t("filter_all_f", default="Toutes")
    with col_s1:
        _sev_names = {
            "CRITICAL": _t("severity_critical"),
            "HIGH": _t("severity_high"),
            "MEDIUM": _t("severity_medium"),
        }
        sev_choice = st.selectbox(
            _t("filter_sev_label"),
            [all_label_f, "CRITICAL", "HIGH", "MEDIUM"],
            format_func=lambda v: _sev_names.get(v, v),
            key="soc_sev_choice",
        )
    with col_s2:
        ip_filter = st.text_input(_t("filter_ip", default="Filtrer par IP Source"), placeholder=_t("filter_ip_placeholder", default="ex. 10.0.2.15"), key="soc_ip_filter").strip()

    with col_act:
        st.write("")
        st.write("")
        if st.button(_t("btn_clear_log", default="Vider le Registre"), use_container_width=True):
            clear_alerts()
            st.warning(_t("toast_log_cleared"))
            time.sleep(0.5)
            st.rerun()

    # Apply filters
    disp_alerts = alerts_list
    if sev_choice != all_label_f:
        disp_alerts = [a for a in disp_alerts if a.get("severity") == sev_choice]
    if ip_filter:
        disp_alerts = [a for a in disp_alerts if ip_filter.lower() in str(a.get("src_address", "")).lower()]

    # Export Buttons
    if disp_alerts:
        df_exp = pd.DataFrame(disp_alerts)
        csv_data = df_exp.to_csv(index=False, sep=";").encode("utf-8-sig")
        json_data = json.dumps(disp_alerts, indent=2).encode("utf-8")

        exp_c1, exp_c2, exp_c3 = st.columns([1, 1, 1.8])
        with exp_c1:
            st.download_button(_t("btn_export_csv", default="Exporter CSV"), csv_data, "rapport_soc.csv", "text/csv", use_container_width=True)
        with exp_c2:
            st.download_button(_t("btn_export_json"), json_data, "rapport_soc.json", "application/json", use_container_width=True)
        with exp_c3:
            report_html = generate_html_incident_report(
                session_stats={
                    "total_packets": sum(a.get("packet_count", 0) for a in alerts_list),
                    "total_windows": len(alerts_list),
                    "port_scan_count": sum(1 for a in alerts_list if a.get("anomaly_type") == "Port Scan"),
                    "flood_count": sum(1 for a in alerts_list if a.get("anomaly_type") == "Flood / DDoS"),
                    "packet_anomaly_count": len(alerts_list),
                    "source_target": "Registre SOC NetScan",
                },
                anomalous_windows=alerts_list,
            )
            st.download_button(
                _t("btn_download_report", default="Telecharger Rapport Executif (PDF/HTML)"),
                report_html.encode("utf-8"),
                "rapport_incident_netscan.html",
                "text/html",
                use_container_width=True,
            )

    # Render Incident Cards
    st.write("")
    if not disp_alerts:
        render_empty_state(
            _t("empty_alerts_title", default="Aucun incident dans le registre"),
            _t("empty_alerts_desc", default="Importez un fichier PCAP ou lancez la surveillance pour enregistrer de nouvelles alertes."),
        )
    else:
        _sev_labels = {
            "CRITICAL": _t("severity_critical"),
            "HIGH": _t("severity_high"),
            "MEDIUM": _t("severity_medium"),
            "LOW": _t("severity_low"),
        }
        for al in disp_alerts:
            sev = al.get("severity", "MEDIUM")
            sev_label = _sev_labels.get(str(sev).upper(), str(sev))
            card_class = "threat-critical" if sev == "CRITICAL" else ("threat-high" if sev == "HIGH" else "threat-medium")
            src_ip = al.get("src_address", "-")
            geo_info = resolve_ip_geo(src_ip)
            fw_rule = generate_firewall_rule(src_ip)

            st.markdown(
                f"""
                <div class="threat-card {card_class}">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:0.8rem; flex-wrap:wrap; margin-bottom:0.45rem;">
                        <div>
                            <span class="threat-level-pill threat-level-{sev.lower()}">{sev_label}</span>
                            <span class="ns-card-title">{al.get('anomaly_type', _t("unknown_threat"))}</span>
                            <span class="ns-card-id">ID: {al.get('id', 'ALT')}</span>
                        </div>
                        <div class="ns-card-time">
                            {al.get('timestamp', '')} &nbsp;/&nbsp; <i>{al.get('origin', _t("origin_system"))}</i>
                        </div>
                    </div>
                    <div class="ns-card-meta">
                        <b>{_t("field_source_ip")}:</b> <span class="ns-ip">{src_ip}</span>
                        &nbsp;/&nbsp;
                        <b>{_t("field_geo_origin")}:</b> <span class="ns-info">{geo_info['display']}</span>
                        &nbsp;/&nbsp;
                        <b>{_t("field_packets")}:</b> <span class="ns-warn">{al.get('packet_count', 0):,}</span>
                        &nbsp;/&nbsp;
                        <b>{_t("field_target_ports")}:</b> <span class="ns-alert">{al.get('unique_dst_ports', 0):,}</span>
                        &nbsp;/&nbsp;
                        <b>{_t("field_syn_flags")}:</b> <span class="ns-amber">{al.get('syn_count', 0):,}</span>
                    </div>
                    <div class="ns-card-desc">
                        {al.get('description', '')}
                    </div>
                    <div class="mitigation-code">
                        <span><b>{_t("field_ips_mitigation")}:</b> <code>{fw_rule}</code></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ==============================================================================
# PAGE 4 : AUDIT LOG & IPS FIREWALL AUTOMATION
# ==============================================================================
if _active_page == 'audit':
    render_section_header(_t("sec_audit_title", default="Journal d'Audit & Blocage Pare-Feu Automatise (IPS)"), "ACTIVE DEFENSE")
    st.caption(_t("sec_audit_caption", default="Generation immediate de regles d'isolation au niveau du noyau pour Windows (netsh) et Linux (iptables)."))

    col_ips1, col_ips2 = st.columns(2)
    with col_ips1:
        st.markdown(
            f"""
            <div class="glass-panel-title">
                <span class="dot-indicator"></span>
                {_t("panel_fw")}
            </div>
            """,
            unsafe_allow_html=True,
        )
        test_ip = st.text_input(_t("audit_ip_label"), value="10.0.2.15")
        os_target = st.selectbox(_t("audit_os_label"), ["windows", "linux"])

        if test_ip:
            fw_cmd = generate_firewall_rule(test_ip, os_type=os_target)
            st.code(fw_cmd, language="bash" if os_target == "linux" else "powershell")
            st.caption(_t("audit_copy_hint"))

    with col_ips2:
        st.markdown(
            f"""
            <div class="glass-panel-title">
                <span class="dot-indicator"></span>
                {_t("panel_alert_cfg")}
            </div>
            """,
            unsafe_allow_html=True,
        )
        cur_cfg = load_alert_config()
        auto_block = st.checkbox(_t("audit_auto_block"), value=cur_cfg.get("auto_firewall_rule", True))
        if st.button(_t("btn_save_prefs"), use_container_width=True):
            cur_cfg["auto_firewall_rule"] = auto_block
            save_alert_config(cur_cfg)
            st.success(_t("toast_prefs_saved"))

    st.write("")
    render_section_header(_t("sec_audit_trail"))
    audit_records = load_security_events()
    if audit_records:
        st.dataframe(pd.DataFrame(audit_records), use_container_width=True, height=260)
    else:
        render_empty_state(
            _t("audit_no_events"),
            _t("audit_empty_desc"),
        )


# ==============================================================================
# PAGE 5 : SETTINGS & LANGUAGES
# ==============================================================================
if _active_page == 'settings':
    render_section_header(_t("sec_settings_title", default="Parametres & Langues"), "CONFIG")

    c_cfg1, c_cfg2 = st.columns([1.2, 1.8])
    with c_cfg1:
        st.markdown(
            f"""
            <div class="glass-panel-title">
                <span class="dot-indicator"></span>
                {_t("panel_lang")}
            </div>
            """,
            unsafe_allow_html=True,
        )
        _lang_names = {'fr': 'Français (FR)', 'en': 'English (EN)', 'es': 'Español (ES)'}
        _curr_lang = st.session_state.get('lang', _DEFAULT_LANG)
        _sel_lang = st.selectbox(
            _t("lang_selector"),
            _LANGS,
            format_func=lambda x: _lang_names.get(x, x.upper()),
            index=_LANGS.index(_curr_lang) if _curr_lang in _LANGS else 0,
            key='settings_lang_selector',
        )
        if _sel_lang != _curr_lang:
            st.session_state['lang'] = _sel_lang
            st.rerun()

    with c_cfg2:
        st.markdown(
            f"""
            <div class="glass-panel-title">
                <span class="dot-indicator"></span>
                {_t("panel_engines")}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="ns-card-meta" style="line-height:1.9;">
                {_t("engines_l1")} <span class="ns-ok">{_t("engines_active")} (Isolation Forest)</span><br>
                {_t("engines_l2")} <span class="ns-ok">{_t("engines_active")} ({_t("engines_l2_value")})</span><br>
                {_t("engines_capture")} <span class="ns-info">{_t("engines_capture_value")}</span><br>
                {_t("engines_fw")} <span class="ns-ip">{_t("engines_fw_value")}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

