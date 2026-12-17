"""관리자 검토·검색·엑셀·양식 설정."""
from __future__ import annotations

import io
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import db
import theme


def _login() -> bool:
    if st.session_state.get("admin_user"):
        return True
    st.subheader("관리자 로그인")
    u = st.text_input("아이디")
    p = st.text_input("비밀번호", type="password")
    if st.button("로그인", type="primary"):
        if db.verify_admin(u.strip(), p):
            st.session_state.admin_user = u.strip()
            st.rerun()
        else:
            st.error("아이디 또는 비밀번호가 올바르지 않습니다.")
    st.caption("초기 계정은 설치 시 생성된 관리자 계정입니다. 운영 전 비밀번호를 변경하세요.")
    return False


def render() -> None:
    theme.header("관리자 전용 · 인증 후 이용")
    if not _login():
        return
    st.success(f"{st.session_state.admin_user} 님으로 로그인됨")
    if st.button("로그아웃"):
        st.session_state.pop("admin_user", None)
        st.rerun()

    tab1, tab2, tab3 = st.tabs(["제출내역 검토", "엑셀 다운로드", "점검항목·예방대책 설정"])

    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        site = c1.text_input("사업장명 검색")
        contractor = c2.text_input("업체명 검색")
        work_date = c3.text_input("작업일자 (YYYY-MM-DD)")
        status = c4.selectbox("상태", ["전체", "검토대기", "검토완료", "보완요청"])
        wd = work_date.strip() or None
        rows = db.list_plans(
            contractor=contractor or None,
            site=site or None,
            work_date=wd,
            status=None if status == "전체" else status,
        )
        st.write(f"총 {len(rows)}건")
        for r in rows:
            with st.expander(f"{r['doc_no']} | {r['work_date']} | {r['site_name']} | {r['contractor_name']} | {r['status']}"):
                payload = json.loads(r["payload"])
                st.write("**작업허가로 표시하지 않음** — 본 화면의 검토완료는 계획서 검토 상태입니다.")
                st.json(payload.get("basic"))
                st.json(payload.get("equip"))
                st.markdown("**안전점검**")
                st.json(payload.get("checks"))
                st.markdown("**검토·수정 이력**")
                chain = db.versions_of(r["id"])
                for v in chain:
                    st.write(f"- v{v['version']} id={v['id']} {v['doc_no']} {v['status']} {v['submitted_at']}")
                for rv in db.get_reviews(r["id"]):
                    st.write(f"- 검토 {rv['created_at']} {rv['admin_username']} {rv['action']}: {rv['comment'] or ''}")
                pdf = Path(r["pdf_path"] or "")
                if pdf.exists():
                    st.download_button(
                        "PDF 다운로드",
                        data=pdf.read_bytes(),
                        file_name=pdf.name,
                        mime="application/pdf",
                        key=f"apdf_{r['id']}",
                    )
                new_status = st.selectbox(
                    "상태 변경",
                    ["검토대기", "검토완료", "보완요청"],
                    index=["검토대기", "검토완료", "보완요청"].index(r["status"]),
                    key=f"st_{r['id']}",
                )
                comment = st.text_area("검토 의견 / 보완요청 사유", key=f"cm_{r['id']}")
                if st.button("상태 저장", key=f"sv_{r['id']}"):
                    if new_status == "보완요청" and not comment.strip():
                        st.error("보완요청 시 사유를 입력하세요.")
                    else:
                        db.set_status(r["id"], new_status, st.session_state.admin_user, comment.strip())
                        st.success("저장되었습니다.")
                        st.rerun()

    with tab2:
        rows = db.list_plans()
        data = []
        for r in rows:
            data.append(
                {
                    "문서번호": r["doc_no"],
                    "버전": r["version"],
                    "상태": r["status"],
                    "사업장": r["site_name"],
                    "업체": r["contractor_name"],
                    "작업일자": r["work_date"],
                    "제출시각": r["submitted_at"],
                    "작업허가": "아니오",
                }
            )
        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True)
        buf = io.BytesIO()
        df.to_excel(buf, index=False)
        st.download_button(
            "제출내역 엑셀 다운로드",
            data=buf.getvalue(),
            file_name="고소작업계획서_제출내역.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    with tab3:
        st.caption("법정 기준과 제조사 매뉴얼을 관리자가 검토한 뒤 반영하세요. 시스템이 임의로 확정하지 않습니다.")
        cl, rk = db.load_configs()
        cl_text = st.text_area("안전점검 항목 JSON", value=json.dumps(cl, ensure_ascii=False, indent=2), height=320)
        rk_text = st.text_area("위험요인 JSON", value=json.dumps(rk, ensure_ascii=False, indent=2), height=280)
        if st.button("설정 저장", type="primary"):
            try:
                db.save_configs(json.loads(cl_text), json.loads(rk_text), st.session_state.admin_user)
                st.success("저장되었습니다. 이후 작성 화면에 반영됩니다.")
            except json.JSONDecodeError:
                st.error("JSON 형식을 확인하세요.")
