"""
test_smoke.py — Verifies imports and detection logic without needing a .pcap file.
Author: Mohamed Reda QIYAOUI
Run with: python test_smoke.py   (or: pytest test_smoke.py)
"""
import os
import sys
import tempfile


def test_imports():
    """Check third-party libraries and project modules can be imported."""
    print("Python:", sys.version)
    print("\n[1] Checking imports...")
    import matplotlib  # noqa: F401
    import pandas  # noqa: F401
    import pyshark  # noqa: F401
    import streamlit  # noqa: F401
    from sklearn.ensemble import IsolationForest  # noqa: F401
    from sklearn.preprocessing import StandardScaler  # noqa: F401
    print("    pandas, matplotlib, scikit-learn, streamlit, pyshark  [OK]")

    print("\n[2] Importing detection_engine functions...")
    from detection_engine import aggregate_windows, detect_window_anomalies  # noqa: F401
    print("    aggregate_windows, detect_window_anomalies  [OK]")


def test_detection_logic():
    """Run the synthetic traffic validation for Layer 2 detection."""
    import numpy as np
    import pandas as pd
    from detection_engine import detect_window_anomalies

    print("\n[3] Running detection logic test on synthetic data...")
    rows = []

    # 200 normal host windows (low packet count, low port diversity)
    np.random.seed(0)
    for i in range(200):
        rows.append({
            "Src_Address": f"10.0.{i // 256}.{i % 256 + 1}",
            "time_window": 0.0,
            "packet_count": int(np.random.randint(5, 20)),
            "avg_packet_length": float(np.random.uniform(200, 800)),
            "unique_dst_ports": int(np.random.randint(1, 4)),
            "unique_dst_ips": int(np.random.randint(1, 3)),
            "syn_count": int(np.random.randint(0, 2)),
        })

    # nmap-like port scanner: 500 packets, 500 unique ports
    rows.append({
        "Src_Address": "192.168.1.100", "time_window": 0.0,
        "packet_count": 500, "avg_packet_length": 60.0,
        "unique_dst_ports": 500, "unique_dst_ips": 1, "syn_count": 500,
    })
    # Flood source: 500 packets on 1 port with near-MTU frames
    rows.append({
        "Src_Address": "10.99.99.99", "time_window": 0.0,
        "packet_count": 500, "avg_packet_length": 1058.0,
        "unique_dst_ports": 1, "unique_dst_ips": 1, "syn_count": 0,
    })
    # Normal web download: high volume, small frames, no SYN
    rows.append({
        "Src_Address": "192.168.1.106", "time_window": 0.0,
        "packet_count": 700, "avg_packet_length": 72.0,
        "unique_dst_ports": 2, "unique_dst_ips": 3, "syn_count": 0,
    })

    result = detect_window_anomalies(pd.DataFrame(rows))

    scanner_label = result.loc[result["Src_Address"] == "192.168.1.100", "Anomaly_Type"].values[0]
    flood_label = result.loc[result["Src_Address"] == "10.99.99.99", "Anomaly_Type"].values[0]
    normal_label = result.loc[result["Src_Address"] == "192.168.1.106", "Anomaly_Type"].values[0]

    print(f"    Scanner -> '{scanner_label}' (expected: Port Scan)")
    print(f"    Flood   -> '{flood_label}' (expected: Flood / DDoS)")
    print(f"    Normal  -> '{normal_label}' (expected: Normal)")

    assert scanner_label == "Port Scan", f"FAIL: scanner labeled '{scanner_label}'"
    assert flood_label == "Flood / DDoS", f"FAIL: flood labeled '{flood_label}'"
    assert normal_label == "Normal", f"FAIL: normal traffic labeled '{normal_label}'"
    print("    Detection labels  [OK]")


def test_aggregate_windows():
    """Test window aggregation and metric computation."""
    import pandas as pd
    from detection_engine import aggregate_windows

    print("\n[4] Testing aggregate_windows() on synthetic packets...")
    mock_packets = pd.DataFrame({
        "Protocol": ["TCP"] * 10,
        "Length": [60] * 10,
        "Src_Address": ["192.168.1.1"] * 10,
        "Dst_Address": ["10.0.0.1"] * 10,
        "Src_Port": ["54321"] * 10,
        "Dst_Port": [str(p) for p in range(80, 90)],
        "Timestamp": [float(i) for i in range(10)],
        "Retransmission": [False] * 10,
        "Reset_Flag": [False] * 10,
        "SYN_Flag": [True] * 10,
    })

    agg = aggregate_windows(mock_packets, window_size=5)
    assert len(agg) == 2, f"Expected 2 windows, got {len(agg)}"
    win0 = agg[agg["time_window"] == 0.0].iloc[0]
    assert win0["unique_dst_ports"] == 5, f"Window 0 should have 5 unique ports, got {win0['unique_dst_ports']}"
    assert win0["syn_count"] == 5, f"Window 0 should have 5 SYN packets, got {win0['syn_count']}"
    print("    aggregate_windows()  [OK]")


def test_audit_logging_and_firewall():
    """Test alert persistence, deduplication, and firewall rule generation."""
    from alerting import generate_firewall_rule, load_security_events, log_security_event
    from detection_engine import add_alert, load_alerts

    print("\n[5] Testing audit logging & firewall rules...")
    fd, tmp_path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        os.remove(tmp_path)
        test_evt = {
            "anomaly_type": "Port Scan", "src_ip": "192.168.1.45",
            "packet_count": 350, "unique_ports": 340, "severity": "CRITICAL",
        }
        ok, _ = log_security_event(test_evt, filepath=tmp_path)
        assert ok, "Audit logging should succeed"

        rule = generate_firewall_rule("192.168.1.45")
        assert "192.168.1.45" in rule, "Firewall rule must contain target IP"
        assert "netsh" in rule or "iptables" in rule, "Valid IPv4 must generate firewall rule command"

        for invalid_src in ["aa:bb:cc:dd:ee:ff", "abc; rm -rf /", ""]:
            rule_invalid = generate_firewall_rule(invalid_src)
            assert rule_invalid.startswith("#"), f"Expected comment for invalid input '{invalid_src}'"
            assert "iptables" not in rule_invalid and "netsh" not in rule_invalid

        evt1 = {"src_address": "10.10.10.50", "anomaly_type": "Port Scan", "time_window": 10.0,
                "packet_count": 100, "unique_dst_ports": 90}
        evt2 = {"src_address": "10.10.10.50", "anomaly_type": "Port Scan", "time_window": 10.0,
                "packet_count": 105, "unique_dst_ports": 95}
        os.remove(tmp_path)
        ok1, _ = log_security_event(evt1, filepath=tmp_path)
        assert ok1, "First event logging should succeed"
        ok2, _ = log_security_event(evt2, filepath=tmp_path)
        assert ok2, "Second event logging should succeed or report dedup"

        loaded = load_security_events(tmp_path)
        assert len(loaded) == 1, f"Expected 1 deduped entry, got {len(loaded)}"
        assert loaded[0]["src_address"] == "10.10.10.50"
        assert loaded[0]["time_window"] == 10.0
        assert "firewall_rule" in loaded[0]

        add_alert(evt2, filepath=tmp_path)
        assert len(load_alerts(filepath=tmp_path)) == 1
        print("    Audit logging persistence, dedup & firewall rules  [OK]")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def test_report_generator():
    """Validate the HTML report generator, including HTML escaping."""
    from report_generator import generate_html_incident_report

    print("\n[6] Testing executive incident report generator...")
    stats = {
        "total_packets": 1250, "total_windows": 10, "port_scan_count": 2,
        "flood_count": 1, "packet_anomaly_count": 15, "source_target": "Unit Test Suite",
    }
    anom = [{"Src_Address": "192.168.1.50", "Anomaly_Type": "Port Scan",
             "packet_count": 500, "unique_dst_ports": 490, "time_window": 0.0}]
    html = generate_html_incident_report(session_stats=stats, anomalous_windows=anom)

    assert "<!DOCTYPE html>" in html
    assert "Rapport d'Incident & d'Analyse Forensic" in html
    assert "192.168.1.50" in html
    assert "Port Scan" in html
    assert "@media print" in html
    assert "header-logo" in html

    xss = [{"Src_Address": "<script>alert(1)</script>", "Anomaly_Type": "<img src=x>",
            "packet_count": 1, "unique_dst_ports": 1, "time_window": 0}]
    escaped_html = generate_html_incident_report(session_stats=stats, anomalous_windows=xss)
    assert "<script>alert(1)</script>" not in escaped_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in escaped_html
    print("    HTML report generation and escaping  [OK]")


def test_brand_assets():
    """Verify the official logo assets exist."""
    from PIL import Image

    print("\n[7] Verifying NetScan brand assets...")
    base = os.path.dirname(os.path.abspath(__file__))
    logo_svg = os.path.join(base, "assets", "netscan_logo.svg")
    logo_png = os.path.join(base, "assets", "netscan_logo.png")
    logo_ico = os.path.join(base, "assets", "netscan_logo.ico")

    assert os.path.exists(logo_svg), "Official SVG logo missing"
    assert os.path.getsize(logo_svg) > 500, "SVG logo file is empty or truncated"
    assert os.path.exists(logo_png), "Raster PNG logo missing"
    with Image.open(logo_png) as img:
        assert img.size[0] >= 128 and img.size[1] >= 128, f"PNG logo resolution too low: {img.size}"
    assert os.path.exists(logo_ico), "Icon file missing"
    print("    assets/netscan_logo.svg, .png, .ico validated  [OK]")


def main():
    test_imports()
    test_detection_logic()
    test_aggregate_windows()
    test_audit_logging_and_firewall()
    test_report_generator()
    test_brand_assets()
    print("\n" + "=" * 55)
    print("ALL SMOKE TESTS PASSED [OK]")
    print("=" * 55)


if __name__ == "__main__":
    main()
