"""업체별 제출내역 조회."""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

import db
import theme


def render() -> None:
    theme.header("자사 제출내역만 조회됩니다")
    st.subheader("작업계획서 제출내역")

    if not st.session_state.get("contractor_code_ok"):
        name = st.text_input("업체명", value=st.session_state.get("contractor_gate", ""))
        code = st.text_input("비밀번호", type="password")
        if st.button("조회하기", type="primary"):
            ok, msg = db.register_or_check_contractor(name, code)
            if ok:
                st.session_state.contractor_gate = name.strip()
                st.session_state.contractor_code_ok = True
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
        st.info("업체명과 비밀번호를 입력하세요. 다른 업체의 제출자료는 조회할 수 없습니다.")
        return
    st.caption(f"조회 업체: {st.session_state.contractor_gate}")

    rows = db.list_plans(contractor=st.session_state.contractor_gate)
    if not rows:
        st.write("제출 내역이 없습니다.")
        return
    for r in rows:
        with st.expander(f"{r['doc_no']} · {r['work_date']} · {r['site_name']} · {r['status']}"):
            payload = json.loads(r["payload"])
            st.write(f"버전: v{r['version']} / 제출시각: {r['submitted_at']}")
            st.write("작업허가 여부: 아니오 (관리자 검토 완료 문서만 별도 안내)")
            st.json(
                {
                    "기본정보": payload.get("basic"),
                    "장비": payload.get("equip"),
                    "상태": r["status"],
                }
            )
            reviews = db.get_reviews(r["id"])
            if reviews:
                st.markdown("**검토 이력**")
                for rv in reviews:
                    st.write(f"- {rv['created_at']} {rv['admin_username']} → {rv['action']} {rv['comment'] or ''}")
            if r["status"] == "보완요청":
                st.warning("보완요청 상태입니다. 내용을 수정해 새 버전으로 다시 제출하세요.")
                if st.button("이 문서로 보완 작성", key=f"fix_{r['id']}"):
                    st.session_state.parent_plan_id = r["id"]
                    st.session_state.menu = "작업계획서 작성"
                    st.info("상단 메뉴에서 작업계획서 작성으로 이동한 뒤 수정 제출하세요. 기존 문서는 덮어쓰지 않고 새 버전이 추가됩니다.")
            pdf = Path(r["pdf_path"] or "")
            if pdf.exists():
                st.download_button(
                    "PDF 다운로드",
                    data=pdf.read_bytes(),
                    file_name=pdf.name,
                    mime="application/pdf",
                    key=f"pdf_{r['id']}",
                )
