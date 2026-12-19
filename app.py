"""MarketSignal AI 2.0 — Streamlit entry point.

Wires together Hindsight persistent memory, Groq generation, SQLite local
metadata, and the UI pages. Preserves the existing .env (never overwritten).
"""
from __future__ import annotations

import os
import streamlit as st

from backend.config import load_config, connection_diagnostics
from backend.clients.groq_client import GroqClient
from backend.clients.hindsight_client import HindsightClient
from backend.storage import db as db_module
from backend.storage.db import init_db
from backend.storage.memory import MemoryManager
from backend.storage.data_loader import DataLoader
from backend.services.analyst import Analyst
from backend.services.predictor import Predictor
from backend.services.simulator import Simulator
from backend.services.early_warning import EarlyWarning
from frontend.components import sidebar, inject_css

from frontend.pages import overview, competitors, timeline, analyst, predictions, simulator, memory_explorer, memory_comparison, alerts, reports, settings


class Services:
    """Container for all core services, exposed to UI pages."""

    def __init__(self):
        self.config = load_config()
        self.diagnostics = connection_diagnostics(self.config)
        self.groq = GroqClient(self.config)
        self.hindsight = HindsightClient(self.config.hindsight)
        self.memory = MemoryManager(self.hindsight)
        self.analyst = Analyst(self.groq, self.hindsight, self.memory)
        self.predictor = Predictor(self.analyst, self.hindsight, self.memory)
        self.simulator = Simulator(self.analyst, self.memory)
        self.early_warning = EarlyWarning(self.memory)
        self.data_loader = DataLoader(self.hindsight, self.memory)
        self.db = db_module

PAGES = [
    ("Overview", overview),
    ("Competitors", competitors),
    ("Intelligence Timeline", timeline),
    ("AI Analyst", analyst),
    ("Predictions", predictions),
    ("Strategy Simulator", simulator),
    ("Memory Explorer", memory_explorer),
    ("Memory Comparison", memory_comparison),
    ("Alerts", alerts),
    ("Reports", reports),
    ("Settings", settings),
]


def main() -> None:
    st.set_page_config(
        page_title="MarketSignal AI 2.0",
        page_icon=":material/insights:",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize services once per session.
    if st.session_state.get("analyst_version") != 2 or "services" not in st.session_state:
        init_db()
        st.session_state.services = Services()
        st.session_state.analyst_version = 2
    services: Services = st.session_state.services

    labels = [label for label, _ in PAGES]
    inject_css(labels)
    if "nav_radio" not in st.session_state and os.getenv("MARKETSIGNAL_START_PAGE") == "Settings":
        st.session_state.nav_radio = "Settings"
    page = sidebar(services, labels)
    dict(PAGES)[page].render(services)


if __name__ == "__main__":
    main()
