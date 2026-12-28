"""
NetScan — Setup & Installation Script
Author: Mohamed Reda QIYAOUI
Unsupervised Machine Learning Network Intrusion Detection System (NIDS)
"""

import os

from setuptools import setup

readme_path = os.path.join(os.path.dirname(__file__), "README.md")
long_description = ""
if os.path.exists(readme_path):
    with open(readme_path, "r", encoding="utf-8") as f:
        long_description = f.read()

setup(
    name="netscan",
    version="1.0.0",
    author="Mohamed Reda QIYAOUI",
    author_email="m.qiyaoui@student.est.ma",
    description="Unsupervised Machine Learning Network Intrusion Detection System (NIDS)",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Medreda-q/NetScan",
    packages=[],
    py_modules=[
        "detection_engine",
        "dashboard",
        "netscan",
        "alerting",
        "report_generator",
        "i18n",
        "config_loader",
        "geoip_resolver",
        "ui_charts",
        "ui_components",
    ],
    install_requires=[
        "pandas>=1.5",
        "scapy>=2.5",
        "pyshark>=0.6",
        "scikit-learn>=1.2",
        "matplotlib>=3.6",
        "plotly>=5.18",
        "streamlit>=1.28",
        "pillow>=9.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "netscan=netscan:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Security",
        "Topic :: System :: Networking :: Monitoring",
    ],
    python_requires=">=3.9",
)
