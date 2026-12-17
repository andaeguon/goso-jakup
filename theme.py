"""모바일 중심 레드 테마."""

PRIMARY = "#C62828"
PRIMARY_DARK = "#991B1B"
PRIMARY_SOFT = "#FFF5F5"
PRIMARY_BORDER = "#FECACA"
RED = "#C62828"
BG = "#FFFFFF"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700&display=swap');
html, body, [class*="css"] {{
  font-family: 'Noto Sans KR', sans-serif;
}}
.stApp {{
  background: {BG};
}}
.block-container {{
  padding-top: 1rem;
  padding-bottom: 4rem;
  max-width: 860px;
}}
.app-header {{
  background: linear-gradient(135deg, {PRIMARY} 0%, {PRIMARY_DARK} 100%);
  color: white;
  padding: 16px 18px;
  border-radius: 14px;
  margin-bottom: 12px;
  box-shadow: 0 2px 8px rgba(198, 40, 40, 0.22);
}}
.app-header h1 {{
  font-size: 1.25rem;
  margin: 0;
  font-weight: 700;
  color: white;
}}
.app-header p {{
  margin: 6px 0 0 0;
  font-size: 0.85rem;
  opacity: 0.92;
  color: white;
}}
.card {{
  background: white;
  border: 1px solid {PRIMARY_BORDER};
  border-radius: 14px;
  padding: 14px 16px 8px 16px;
  margin-bottom: 12px;
  box-shadow: 0 1px 4px rgba(198, 40, 40, 0.08);
}}
.req {{
  color: {RED};
  font-weight: 700;
}}
.unfit {{
  background: #FFEBEE;
  border: 1px solid {RED};
  border-radius: 10px;
  padding: 8px 10px;
  margin-bottom: 8px;
}}
.ok-box {{
  background: #E8F5E9;
  border-radius: 12px;
  padding: 16px;
  text-align: center;
}}
.stButton>button {{
  min-height: 44px;
  border-radius: 10px;
  font-weight: 600;
  border-color: {PRIMARY_BORDER};
}}
.stButton>button:hover {{
  border-color: {PRIMARY};
  color: {PRIMARY};
}}
.stButton>button[kind="primary"],
button[data-testid="stBaseButton-primary"] {{
  background: {PRIMARY};
  border-color: {PRIMARY};
  color: white;
}}
.stButton>button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover {{
  background: {PRIMARY_DARK};
  border-color: {PRIMARY_DARK};
  color: white;
}}
section[data-testid="stSidebar"] {{
  background: {PRIMARY_SOFT};
  border-right: 1px solid {PRIMARY_BORDER};
}}
section[data-testid="stSidebar"] h3 {{
  color: {PRIMARY_DARK};
}}
div[data-testid="stProgress"] > div > div > div {{
  background-color: {PRIMARY};
}}
.status-badge {{
  display: inline-block;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
}}
.warn-note {{
  font-size: 0.82rem;
  color: #555;
}}
</style>
"""


def inject() -> None:
    import streamlit as st

    st.markdown(CSS, unsafe_allow_html=True)


def header(subtitle: str = "") -> None:
    import streamlit as st

    st.markdown(
        f"""
        <div class="app-header">
          <h1>고소작업차량 작업계획서</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def card_start() -> None:
    import streamlit as st

    st.markdown('<div class="card">', unsafe_allow_html=True)


def card_end() -> None:
    import streamlit as st

    st.markdown("</div>", unsafe_allow_html=True)


def req(label: str) -> str:
    return f"{label} *"
