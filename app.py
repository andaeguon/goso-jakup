"""고소작업차량 작업계획서 웹앱 진입점."""
from __future__ import annotations

import streamlit as st

import db
import theme
from views import admin, submissions, write

st.set_page_config(
    page_title="고소작업차량 작업계획서",
    page_icon="🏗️",
    layout="centered",
    initial_sidebar_state="expanded",
)

db.init_db()
theme.inject()

if "menu" not in st.session_state:
    st.session_state.menu = "작업계획서 작성"

st.sidebar.markdown("### 메뉴")
menu = st.sidebar.radio(
    "메뉴",
    ["작업계획서 작성", "작업계획서 제출내역", "관리자 페이지"],
    index=["작업계획서 작성", "작업계획서 제출내역", "관리자 페이지"].index(st.session_state.menu)
    if st.session_state.menu in ("작업계획서 작성", "작업계획서 제출내역", "관리자 페이지")
    else 0,
    label_visibility="collapsed",
)
st.session_state.menu = menu

# 업체 비밀번호: 작성 시작 시 등록 (다른 업체 자료 차단의 기준)
if menu == "작업계획서 작성":
    with st.sidebar.expander("업체 접속 설정", expanded=not st.session_state.get("contractor_code_ok")):
        n = st.text_input("업체명", key="gate_name")
        c = st.text_input("비밀번호", type="password", key="gate_code")
        if st.button("비밀번호 확인/등록"):
            ok, msg = db.register_or_check_contractor(n, c)
            if ok:
                st.session_state.contractor_code_ok = True
                st.session_state.contractor_gate = n.strip()
                if "basic_contractor" not in st.session_state:
                    st.session_state.basic_contractor = n.strip()
                st.success(msg)
            else:
                st.error(msg)

if menu == "작업계획서 작성":
    if not st.session_state.get("contractor_code_ok"):
        theme.header("먼저 업체 비밀번호를 등록하세요")
        st.info("왼쪽 메뉴의 **업체 접속 설정**에서 업체명과 비밀번호를 등록한 뒤 작성할 수 있습니다.")
    else:
        write.render()
elif menu == "작업계획서 제출내역":
    submissions.render()
else:
    admin.render()
