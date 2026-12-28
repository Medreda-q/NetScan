<p align="center">
  <img src="assets/netscan_logo.svg" alt="NetScan Official Logo" width="140" height="140" />
</p>

<h1 align="center">NetScan — Network Anomaly Detection & Intrusion Prevention System</h1>

<p align="center">
  <b>Autonomous AI Network Intrusion Detection & Analysis System (NIDS/NIPS)</b><br>
  <i>Real-Time Multi-Tier Behavioral Threat Hunting & Microscopic Anomaly Scoring</i>
</p>

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.9%2B-blue.svg?logo=python&logoColor=white" alt="Python Version" /></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
  <a href="https://github.com/Medreda-q/NetScan"><img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey.svg" alt="Platform" /></a>
  <a href="https://scikit-learn.org/"><img src="https://img.shields.io/badge/Algorithm-Isolation%20Forest-orange.svg?logo=scikitlearn&logoColor=white" alt="Machine Learning" /></a>
  <a href="https://scapy.net/"><img src="https://img.shields.io/badge/Packet%20Engine-Scapy%20%2F%20PyShark-red.svg" alt="Network Engine" /></a>
  <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B.svg?logo=streamlit&logoColor=white" alt="Interface" /></a>
</p>

<p align="center">
  <img src="assets/netscan_soc_hero.jpg" alt="NetScan AI SOC Command Center" width="100%" />
</p>

**NetScan** is an advanced, unsupervised machine learning **Network Intrusion Detection & Analysis System (NIDS/NIPS)** designed to uncover both microscopic packet anomalies and macroscopic, multi-host attack behaviors in real time. 

Operating independently of traditional signature databases, NetScan detects novel zero-day threats, stealth port scans, volumetric floods, and malformed frames by establishing dynamic behavioral baselines with **Isolation Forest** algorithms across both live network streams and offline forensic packet captures (`.pcap`).

---

## Table of Contents

- [Key Highlights & Capabilities](#key-highlights--capabilities)
- [Why Unsupervised Detection?](#why-unsupervised-detection)
- [Architecture & Detection Tiers](#architecture--detection-tiers)
  - [Layer 1 — Microscopic Per-Packet Anomaly Detection](#layer-1--microscopic-per-packet-anomaly-detection)
  - [Layer 2 — Macroscopic Time-Windowed Behavioral Detection](#layer-2--macroscopic-time-windowed-behavioral-detection)
  - [Layer 3 — Real-Time Calibrate-Then-Monitor Engine](#layer-3--real-time-calibrate-then-monitor-engine)
- [SOC Response, Remediation & Reporting](#soc-response-remediation--reporting)
- [System Architecture Flow](#system-architecture-flow)
- [Prerequisites & Environment Setup](#prerequisites--environment-setup)
  - [Driver & Packet Capture Requirements](#driver--packet-capture-requirements)
  - [Installation](#installation)
- [Usage Guide](#usage-guide)
  - [1. Unified Kali-Style Terminal Launcher (Recommended)](#1-unified-kali-style-terminal-launcher-recommended)
  - [2. Interactive Web SOC Dashboard (Streamlit)](#2-interactive-web-soc-dashboard-streamlit)
  - [3. Standalone Core Engine](#3-standalone-core-engine)
- [Forensic Artifacts & Data Exports](#forensic-artifacts--data-exports)
- [Validation & Test Suites](#validation--test-suites)
- [Repository Structure](#repository-structure)
- [Legal & Security Disclaimer](#legal--security-disclaimer)
- [Author & License](#author--license)

---

## Key Highlights & Capabilities

- **Zero-Day & Anomaly-Centric**: Detects abnormal behaviors without requiring predefined signature rules or signature update subscriptions.
- **Dual-Layer ML Pipeline**: Combines per-frame forensic inspection (Layer 1) with time-windowed behavioral clustering (Layer 2).
- **Calibrate-Then-Monitor Paradigm**: Learns the target network's specific operational baseline dynamically before transitioning into live monitoring mode.
- **Interactive SOC Dashboard**: Dark-mode web console with live threat counters, scatter plots, packet inspectors, and filterable audit logs. It has five pages: PCAP analysis, live monitoring, SOC incident center, audit & IPS, and settings.
- **Multilingual Interface**: Full French, English, and Spanish translation. Change the language from the sidebar or the Settings page without a restart.
- **Defensive Remediation**: Generates firewall mitigation command syntax (`iptables` for Linux, `netsh advfirewall` for Windows) for identified attacker IPs. NetScan never applies the rules automatically.
- **Executive Forensic Report Export**: One-click generation of standalone HTML and printable PDF incident reports complete with KPIs, threat classifications, and NIST SP 800-61 / CIS Controls remediation guidelines.
- **Safe Environment Checks**: The launcher verifies Python packages, capture drivers (Npcap on Windows, TShark for PyShark), and permissions, then shows clear manual fix instructions. It never installs packages or drivers automatically.
- **Configurable**: All thresholds, timings, paths, and UI options live in `config.yaml`. No need to edit Python files.

---

## Why Unsupervised Detection?

Traditional signature-based Network Intrusion Detection Systems (such as Snort or Suricata) evaluate network traffic against a static library of known exploit signatures. While highly effective against known payloads, they exhibit significant blind spots:

| Challenge | Traditional Signature-Based IDS | NetScan (Unsupervised ML) |
| :--- | :--- | :--- |
| **Zero-Day Exploits** | Blind until signatures are written and published | Flags behavioral outliers immediately |
| **Stealth SYN Port Scans** | Can bypass if scan rate is below static thresholds | Identified via high destination port diversity ratio |
| **Volumetric Floods & DDoS** | Requires hardcoded rate limits per IP | Flags sudden multi-dimensional distribution shifts |
| **Network Baseline Adaptation** | Requires manual threshold tuning per network | Calibrates automatically to each network's unique profile |
| **Maintenance Burden** | Constant signature updates required | Self-contained, lightweight model execution |

By employing **Isolation Forest** algorithms, NetScan isolates anomalies instead of profiling normal points. Because anomalies are few and structurally distinct, they are isolated closer to the root of the decision trees, enabling fast and lightweight detection without labelled training data.

---

## Architecture & Detection Tiers

```
                          [ Incoming Traffic ]
                                   │
                 ┌─────────────────┴─────────────────┐
                 ▼                                   ▼
        [ Offline PCAP Files ]             [ Live NIC Sniffing ]
                 │                                   │
                 │                        Phase 1: Calibrate (Baseline)
                 │                        Phase 2: Monitor (Live Windows)
                 │                                   │
                 └─────────────────┬─────────────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    ▼                             ▼
       [ Layer 1: Per-Packet ]       [ Layer 2: Behavioral Window ]
       • Inter-arrival Timing        • Source IP Grouping
       • Length / Frame Size         • Port Diversity Ratio
       • TCP Flags (RST, SYN)        • Volume & SYN Rates
       • Retransmissions             • Anomaly Categorization
                    │                             │
                    └──────────────┬──────────────┘
                                   │
                 ┌─────────────────┴─────────────────┐
                 ▼                                   ▼
      [ SOC Incident Dashboard ]          [ Automated Defense ]
      • Interactive Visualizations        • Linux iptables Drop Rules
      • Executive PDF/HTML Reports        • Windows Netsh Block Rules
      • Persistent JSON Audit Trail       • Manual firewall command copy
```

### Layer 1 — Microscopic Per-Packet Anomaly Detection

Layer 1 operates at the individual frame level, parsing packet headers to detect protocol irregularities and single-packet outliers.

- **Algorithm**: Isolation Forest (`contamination=0.05`, `random_state=42`)
- **Normalized Vector**: `Length` (packet size in bytes) + `Timestamp` (epoch arrival time), standardized via `StandardScaler`.
- **Heuristic & Signature Classifications**:
  - **Retransmission**: Identified TCP packet retransmissions indicating packet loss, network congestion, or man-in-the-middle conditions.
  - **Reset Flag (RST)**: Abrupt session tear-downs, port rejections, or connection resets.
  - **High Packet Length**: Frames exceeding standard MTU thresholds (e.g. jumbo frames, buffer manipulation probes).
  - **High Latency**: Abnormally delayed packets falling into the >95th percentile of inter-arrival delay.
  - **Unexpected Protocol**: Rare or unauthorized transport/network protocols.
  - **Malformed Packet**: Frames with missing or corrupted IP/MAC address headers.

<p align="center">
  <img src="assets/anomaly_score_distribution.png" alt="Isolation Forest Decision Score Distribution" width="85%" />
</p>

### Layer 2 — Macroscopic Time-Windowed Behavioral Detection

A stealth TCP SYN port scan (e.g., `nmap -sS`) transmits regular 40-to-60 byte SYN packets that look completely benign to Layer 1. Layer 2 aggregates traffic over sliding time windows (default: **5 seconds**) grouped by `(Src_Address, time_window)` to detect multi-packet behavioral patterns.

- **Algorithm**: Isolation Forest (`contamination=0.02`, `random_state=42`)
- **Behavioral Feature Vector (5 Metrics)**:
  1. `packet_count`: Total packets transmitted by the source IP during the window.
  2. `avg_packet_length`: Mean frame size across the window.
  3. `unique_dst_ports`: Port diversity (number of distinct destination ports targeted).
  4. `unique_dst_ips`: Host diversity (number of distinct target destination IPs).
  5. `syn_count`: Total count of TCP SYN packets transmitted without ACK confirmation.
- **Threat Classification** (thresholds live in `config.yaml` under `layer2.scan` and `layer2.flood`):
  - **Port Scan**: The window is flagged as an anomaly AND meets one port-scan rule (for example: at least 15 unique ports, or at least 8 ports with diversity ratio ≥ 0.60, or at least 5 ports with at least 5 SYN packets and ratio ≥ 0.35).
  - **Flood / DDoS**: The window is flagged as an anomaly with a concentrated target profile (at most 5 unique ports) AND meets a flood rule (for example: at least 15 SYN packets, or at least 400 packets on at most 3 ports with large frames).
  - Deterministic guard rules also flag clear scans (≥ 25 ports) and high-volume floods, even if the model misses them.

<p align="center">
  <img src="assets/port_diversity_ratio.png" alt="Port Diversity Ratio Signature" width="70%" />
</p>

### Layer 3 — Real-Time Calibrate-Then-Monitor Engine

For live network surveillance, NetScan introduces a **two-phase adaptive stream analysis**:

1. **Phase 1 — Live Calibration (Default: 120s, configurable)**:
   NetScan sniffs live traffic on the chosen network interface to observe normal operational traffic patterns. It trains a localized session `StandardScaler` and `IsolationForest` without modifying the global baseline. The console and dashboard display a live countdown: `"Learning normal traffic... X seconds remaining"`.
2. **Phase 2 — Continuous Surveillance (Default: 5s sliding windows)**:
   Traffic is continuously aggregated into discrete temporal windows, transformed against the Phase 1 calibration model, and scored in real time. Anomalies immediately trigger SOC alerts and incident records.

<p align="center">
  <img src="assets/threat_lifecycle_timeline.png" alt="Calibrate-Then-Monitor Engine Lifecycle" width="85%" />
</p>

---

## SOC Response, Remediation & Reporting

### 1. Defensive Firewall Command Generation
Whenever an anomalous host or port scan is confirmed, NetScan generates tailored kernel-level firewall commands. NetScan only generates text: it does not apply these rules automatically. An administrator must run the command:
- **Linux (`iptables`)**:
  ```bash
  iptables -A INPUT -s <OFFENDING_IP> -j DROP
  ```
- **Windows (`netsh`)**:
  ```cmd
  netsh advfirewall firewall add rule name="NetScan-Block-<OFFENDING_IP>" dir=in action=block remoteip=<OFFENDING_IP>
  ```

### 2. Executive Incident Forensic Reports (HTML / PDF)
NetScan includes an integrated reporting engine ([report_generator.py](report_generator.py)) that produces publication-grade incident documentation:
- Executive summary metrics (analyzed frames, flagged windows, severity ratios).
- Threat actor inventory (source IPs, target port counts, attack signatures).
- Aligned containment and remediation recommendations adhering to **NIST SP 800-61 Rev. 2** (Computer Security Incident Handling Guide) and **CIS Critical Security Controls v8**.
- Built-in print styling allowing direct 1-click **"Print to PDF"** from any standard web browser.

### 3. Persistent SOC Audit Trail
All detections are permanently recorded in `alerts_history.json`. The dashboard also exports them as JSON, and the terminal export writes CSV:
- Preserves timestamp, source IP, classified attack type, severity (`CRITICAL`, `HIGH`, `MEDIUM`), port count, and recommended firewall rule.
- Searchable and filterable by severity and IP directly within both the CLI and web dashboard.
- The size of the log is capped by `alerting.max_entries` in `config.yaml` (default: 1000 entries).
- Alert preferences are saved in `state/alerting_prefs.json`. Application logs go to `logs/netscan.log`.

---

## System Architecture Flow

```mermaid
flowchart TD
    subgraph Data Acquisition
        A[Network Interface / PCAP] --> B[PyShark / Scapy Parser]
        B --> C[Feature Extractor]
    end

    subgraph Layer 1: Packet Forensics
        C --> D[StandardScaler: Length + Timestamp]
        D --> E[Isolation Forest Contamination: 0.05]
        E --> F{Score == -1?}
        F -- Yes --> G[Flag: Retransmission, RST, Latency, MTU]
        F -- No --> H[Normal Frame]
    end

    subgraph Layer 2: Behavioral Windows
        C --> I[Window Aggregator 5s Buckets]
        I --> J[5D Behavioral Vector Extraction]
        J --> K[Isolation Forest Contamination: 0.02]
        K --> L{Score == -1?}
        L -- Yes --> M{Port Dispersion Ratio > 0.5?}
        M -- Yes --> N[Classified: Port Scan]
        M -- No --> O[Classified: Flood / DDoS]
        L -- No --> P[Normal Window]
    end

    subgraph SOC Action & Reporting
        N --> Q[Incident Management Center]
        O --> Q
        G --> Q
        Q --> R[Firewall Rule Generator iptables / netsh]
        Q --> S[Executive HTML/PDF Report]
        Q --> T[Persistent JSON Audit Log]
    end
```

---

## Prerequisites & Environment Setup

### System Requirements
- **Python**: Version 3.9 or higher.
- **Operating System**: Linux (Kali, Ubuntu, Debian, CentOS), Windows 10/11, or macOS.

### Driver & Packet Capture Requirements
Live packet capture requires access to raw network sockets or specialized capture drivers:
- **Windows**: Install [Npcap](https://npcap.com/#download). During installation, select **"Install Npcap in WinPcap API-compatible Mode"**. Run your terminal or IDE as **Administrator** (`net start npcap`).
- **Windows (PyShark)**: Install Wireshark or TShark so the `tshark` command is in your PATH. Without it, PyShark cannot capture and NetScan automatically falls back to Scapy.
- **Linux / macOS**: Requires raw socket capabilities. Execute capture commands with `sudo` or grant `cap_net_raw,cap_net_admin` capabilities to your Python binary.

The installation steps above are manual by design. NetScan checks what is missing and tells you what to install, but it does not download or install drivers for you.

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Medreda-q/NetScan.git
   cd NetScan
   ```

2. **(Optional) Create and activate a virtual environment**:
   ```bash
   # Linux / macOS
   python3 -m venv venv
   source venv/bin/activate

   # Windows
   python -m venv venv
   .\venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

   `requirements.txt` installs the Python packages only. Install Npcap and TShark separately when you need live capture on Windows.

---

## Usage Guide

### 1. Unified Kali-Style Terminal Launcher (Recommended)

NetScan includes an interactive terminal launcher ([netscan.py](netscan.py)) with environment checks and clear error messages for missing packages or capture drivers:

```bash
# Windows
netscan.bat
# or
python netscan.py

# Linux / Kali
chmod +x netscan.sh
sudo ./netscan.sh
```

<p align="center">
  <img src="assets/nmap_attack_terminal.jpg" alt="Authentic Nmap Attack Terminal Execution" width="75%" />
</p>

#### Command-Line Flags
You can bypass the interactive menu by supplying command-line flags:

```bash
# Launch interactive mode
python netscan.py

# Start live network capture directly
python netscan.py --live

# Inspect an offline PCAP forensic file
python netscan.py --pcap sample_nmap_attack.pcap

# Launch the Streamlit web dashboard directly
python netscan.py --dashboard

# Run driver and environment health diagnostics
python netscan.py --check
```

---

### 2. Interactive Web SOC Dashboard (Streamlit)

Launch the modern web console:

```bash
# Windows
python -m streamlit run dashboard.py

# Linux / macOS
python3 -m streamlit run dashboard.py

# Or via the unified launcher (handles this automatically)
python netscan.py --dashboard
```

> **Windows Tip**: If you see `'streamlit' is not recognized`, always use `python -m streamlit run dashboard.py` instead of `streamlit run dashboard.py` directly. The `-m` flag invokes it through your Python environment, bypassing the PATH issue.

<p align="center">
  <img src="assets/netscan_dashboard.png" alt="NetScan Real-Time Web Console & Anomaly Detector" width="100%" />
</p>

The interface is translated into French, English, and Spanish. The sidebar has a language selector, and the Settings page shows the same option. You can change the language at any time without a restart.

The web console has five pages:

1. **PCAP Forensic Analysis** (`Analyse Forensique PCAP`):
   - Drag-and-drop `.pcap` or `.pcapng` files for deep analysis.
   - Microscopic Layer 1 inspection (retransmissions, RST spikes, packet size distribution).
   - Macroscopic Layer 2 behavioral charts (interactive 2D scatter plots of port diversity vs. packet counts).
   - Send alerts to the SOC incident register.
   - Export the executive incident report.
2. **Live Monitoring** (`Surveillance Live`):
   - Select a detected network interface, the default interface, or type a custom name.
   - Configure calibration time and analysis window duration.
   - Real-time stream scoring with live anomaly cards and incident logging.
   - Shows short, exact errors when Npcap or TShark is missing.
3. **SOC Incident Center** (`Centre de Notifications`):
   - View all recorded incidents in cards.
   - Filter incidents by severity (`CRITICAL`, `HIGH`, `MEDIUM`) or IP address.
   - View recommended firewall isolation commands.
   - Export incidents to JSON, send incidents to the SOC register, or clear the log.
4. **Audit & IPS** (`Audit & IPS`):
   - Generate a firewall block rule for an IP and target OS (`windows` or `linux`).
   - Enable or disable automatic firewall rule generation in alert preferences.
   - View the persistent audit trail from `alerts_history.json`.
5. **Settings & Languages** (`Paramètres & Langues`):
   - Choose the interface language (`Français`, `English`, `Español`).
   - View the status of Layer 1, Layer 2, the capture backend, and firewall command generation.

The visual theme uses a dark GitHub-style palette. The `.streamlit/config.toml` file sets the theme, and `assets/css/dashboard.css` holds the layout and font rules.

---

### 3. Standalone Core Engine

Run the detection pipeline directly from Python:

```bash
python detection_engine.py
```

Or import NetScan's modular detection primitives in your own scripts:

```python
from detection_engine import (
    extract_features,
    detect_anomalies,
    aggregate_windows,
    detect_window_anomalies,
    run_live_detection,
)

# 1. Parse offline capture
df = extract_features("sample_nmap_attack.pcap")

# 2. Execute Layer 1 packet anomaly detection
l1_df = detect_anomalies(df)

# 3. Aggregate into 5-second behavioral windows
win_df = aggregate_windows(l1_df, window_size=5)

# 4. Execute Layer 2 macroscopic detection
l2_results = detect_window_anomalies(win_df)

print(l2_results[["Src_Address", "Anomaly_Type", "packet_count", "unique_dst_ports"]].head())
```

---

## Forensic Artifacts & Data Exports

When executing analyses, NetScan generates structured forensic outputs for downstream SIEM ingestion:

| Artifact | Detection Level | Description |
| :--- | :--- | :--- |
| `analyzed_capture_packets.csv` | Layer 1 (Per-Packet) | Frame-by-frame breakdown including timestamp, length, IP/port pairings, flags, anomaly score (`-1`/`1`), and anomaly type label. |
| `fenetres_comportementales.csv` | Layer 2 (Behavioral) | Aggregated window metrics: packet counts, unique destination ports/IPs, SYN rates, average frame size, and classified threat tags. |
| `alerts_history.json` | SOC Incident Store | Persistent JSON repository containing confirmed attacks, timestamps, severity tags, and remediation commands. |
| `incident_audit_report.csv` | SOC Audit Trail | Tabular export of historical incidents for SIEM integration or compliance reporting. |
| `rapport_incident_*.html` | Executive Document | Standalone, self-contained forensic incident report with CSS print styles for instant PDF generation. |

---

## Validation & Test Suites

The repository contains automated test suites to verify detection logic and regression integrity:

```bash
# Run smoke tests (synthetic traffic validation). Also collectable by pytest.
python test_smoke.py
```

The smoke tests validate model convergence, feature scaling, window aggregation boundaries, anomaly classification rules, audit logging, report generation, and brand assets.

<p align="center">
  <img src="assets/benchmark_metrics.png" alt="Evaluation on Forensic Benchmark Metrics" width="85%" />
</p>

---

## Repository Structure

```text
NetScan/
├── assets/                     # Official brand logos (SVG/PNG/ICO), diagrams & UI previews
├── alerting.py                 # Incident management & firewall rule generation
├── alerts_history.json         # Generated at runtime: persistent JSON audit log
├── config.yaml                 # All tunable parameters (contamination, thresholds, UI)
├── config_loader.py            # Typed dot-notation loader for config.yaml
├── dashboard.py                # Streamlit web SOC console & interactive visualizations
├── detection_engine.py         # Core dual-layer Isolation Forest & live capture engine
├── geoip_resolver.py           # Offline IP geolocation display helper
├── i18n.py                     # Interface translations (FR / EN / ES)
├── locales/                    # Translation files: fr.json, en.json, es.json
├── logs/                       # Generated at runtime: netscan.log
├── state/                      # Generated at runtime: alerting_prefs.json
├── .streamlit/config.toml      # Dark theme settings for Streamlit
├── netscan.py                  # Kali-style terminal launcher & environment checker
├── netscan.bat                 # Windows launcher script
├── netscan.sh                  # Linux / Kali shell launcher
├── report_generator.py         # Executive HTML & printable PDF report builder
├── requirements.txt            # Python package dependencies
├── setup.py                    # Standard setuptools packaging script
├── test_smoke.py               # Smoke test suite (script and pytest compatible)
├── ui_charts.py                # Plotly chart builders
├── ui_components.py            # Reusable dashboard UI components
└── sample_nmap_attack.pcap     # Sample forensic capture containing real Nmap scan & flood
```

## Configuration

All tunable settings live in `config.yaml`:

| Section | What it controls |
| :--- | :--- |
| `app` | App version, default language (`fr`, `en`, `es`), log level, and log file path. |
| `layer1` | Per-packet Isolation Forest contamination, random seed, and feature list. |
| `layer2` | Window size, contamination, and the scan and flood thresholds. |
| `live` | Calibration time, monitor window, and local-IP filtering. |
| `alerting` | Audit log path, maximum entries, and automatic firewall rule generation. |
| `dashboard` | Page title, maximum table rows, and chart height. |

The code reads these values at startup. Edit the YAML file instead of changing Python constants.

Interface text lives in the `locales/` JSON files. Every key must exist in all three files (`fr.json`, `en.json`, `es.json`).

---

## Legal & Security Disclaimer

NetScan is developed for legitimate network defense, security monitoring, forensic investigation, and academic research purposes. Capturing network traffic on networks without proper authorization may violate local, national, or international laws. Always obtain explicit written authorization from network owners before conducting live packet captures or active security assessments.

---

## Author & License

- **Author**: Mohamed Reda QIYAOUI
- **GitHub**: [@Medreda-q](https://github.com/Medreda-q)
- **License**: Released under the terms of the [MIT License](LICENSE). Feel free to use, modify, and distribute this software in accordance with the license conditions.
