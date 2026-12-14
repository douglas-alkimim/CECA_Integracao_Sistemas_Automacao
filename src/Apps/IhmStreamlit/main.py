"""Entrada da estação de operação Streamlit do TQ-100."""

import streamlit as st

from Boundaries.Browser.painel import apresentar


def main() -> None:
    """Configura a página e apresenta o painel da sessão atual."""
    st.set_page_config(
        page_title="TQ-100 · Estação de nível", layout="wide", initial_sidebar_state="collapsed"
    )
    apresentar()


if __name__ == "__main__":
    main()
