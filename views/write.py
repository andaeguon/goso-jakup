"""작업계획서 6단계 작성 화면."""
from __future__ import annotations

import io
from datetime import date, datetime, time
from pathlib import Path

import streamlit as st
from PIL import Image

import db
import theme
from pdf_gen import build_pdf, pdf_filename
from validate import checklist_items, duplicate_key, validate_form

EQUIP_TYPES = [
    "차량탑재형 고소작업대",
    "시저형 고소작업대",
    "붐형 고소작업대",
    "기타",
]
DEFAULT_ROLES = ["현장책임자", "작업지휘자", "장비운전자", "작업자", "신호수 또는 유도자"]
CHECK_OPTS = ["적합", "부적합", "해당 없음"]


def _init() -> None:
    if "step" not in st.session_state:
        st.session_state.step = 1
    if "workers" not in st.session_state:
        st.session_state.workers = [{"role": r, "name": "", "phone": ""} for r in DEFAULT_ROLES]
    if "steps" not in st.session_state:
        st.session_state.steps = ["작업 전 안전점검 및 교육", "장비 설치 및 출입통제", "고소작업 실시", "작업 종료 및 원상복구"]
    if "checks" not in st.session_state:
        st.session_state.checks = {}
    if "risk_selected" not in st.session_state:
        st.session_state.risk_selected = []
    if "risk_measures" not in st.session_state:
        st.session_state.risk_measures = {}
    if "signatures" not in st.session_state:
        st.session_state.signatures = {}
    if "sig_bytes" not in st.session_state:
        st.session_state.sig_bytes = {}
    if "parent_plan_id" not in st.session_state:
        st.session_state.parent_plan_id = None
    if "equip_photos" not in st.session_state:
        st.session_state.equip_photos = []
    if "cert_files" not in st.session_state:
        st.session_state.cert_files = []
    if "site_photos" not in st.session_state:
        st.session_state.site_photos = []


def _store_uploads(key: str, files) -> None:
    if not files:
        return
    saved = []
    for f in files:
        saved.append({"name": f.name, "data": f.getvalue()})
    st.session_state[key] = saved


def _sync_checks() -> dict:
    checks = st.session_state.checks
    for k, v in list(st.session_state.items()):
        if k.startswith("chk_"):
            item_id = k[4:]
            rec = checks.setdefault(item_id, {})
            rec["result"] = v
        elif k.startswith("imp_"):
            checks.setdefault(k[4:], {})["improvement"] = v
        elif k.startswith("re_"):
            checks.setdefault(k[3:], {})["recheck"] = v
        elif k.startswith("na_"):
            checks.setdefault(k[3:], {})["na_reason"] = v
    return checks


def collect_form() -> dict:
    b = {
        "site_name": st.session_state.get("basic_site_name", ""),
        "contractor": st.session_state.get("basic_contractor", ""),
        "site_manager": st.session_state.get("basic_site_manager", ""),
        "phone": st.session_state.get("basic_phone", ""),
        "work_date": str(st.session_state.get("basic_work_date", date.today())),
        "start_time": str(st.session_state.get("basic_start_time", time(8, 0)))[:5],
        "end_time": str(st.session_state.get("basic_end_time", time(17, 0)))[:5],
        "location": st.session_state.get("basic_location", ""),
        "work_desc": st.session_state.get("basic_work_desc", ""),
        "height": st.session_state.get("basic_height", ""),
    }
    e = {
        "type": st.session_state.get("equip_type", EQUIP_TYPES[0]),
        "model": st.session_state.get("equip_model", ""),
        "serial": st.session_state.get("equip_serial", ""),
        "load": st.session_state.get("equip_load", ""),
        "max_height": st.session_state.get("equip_max_height", ""),
    }
    return {
        "basic": b,
        "equip": e,
        "workers": st.session_state.workers,
        "detail": {
            "method": st.session_state.get("detail_method", ""),
            "install_pos": st.session_state.get("detail_install", ""),
            "move_path": st.session_state.get("detail_move", ""),
            "access_control": st.session_state.get("detail_access", ""),
            "hazards": st.session_state.get("detail_hazards", ""),
            "rescue": st.session_state.get("detail_rescue", ""),
            "emergency": st.session_state.get("detail_emergency", ""),
            "steps": st.session_state.steps,
        },
        "checks": _sync_checks(),
        "risks": {
            "selected": st.session_state.risk_selected,
            "measures": st.session_state.risk_measures,
        },
        "confirm": {
            "rules_ok": st.session_state.get("rules_ok", False),
            "author_name": st.session_state.get("author_name", ""),
            "manager_name": st.session_state.get("manager_name", ""),
            "signatures": dict(st.session_state.signatures),
        },
    }


def _nav(max_step: int = 6) -> None:
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.session_state.step > 1 and st.button("이전 단계", use_container_width=True):
            st.session_state.step -= 1
            st.rerun()
    with c3:
        if st.session_state.step < max_step and st.button("다음 단계", type="primary", use_container_width=True):
            st.session_state.step += 1
            st.rerun()


def step1() -> None:
    theme.card_start()
    st.subheader("STEP 1. 기본정보 입력")
    st.caption("필수 항목은 빨간색 * 표시입니다.")
    st.text_input(theme.req("사업장명"), key="basic_site_name")
    st.text_input(theme.req("업체명"), key="basic_contractor")
    st.text_input(theme.req("현장책임자"), key="basic_site_manager")
    st.text_input(theme.req("연락처"), key="basic_phone")
    st.date_input(theme.req("작업일자"), key="basic_work_date")
    c1, c2 = st.columns(2)
    with c1:
        st.time_input(theme.req("작업 시작시간"), key="basic_start_time")
    with c2:
        st.time_input(theme.req("작업 종료시간"), key="basic_end_time")
    st.text_input(theme.req("작업장소"), key="basic_location")
    st.text_area(theme.req("작업내용"), key="basic_work_desc")
    st.text_input(theme.req("작업높이"), key="basic_height", placeholder="예: 8m")
    theme.card_end()


def step2() -> None:
    theme.card_start()
    st.subheader("STEP 2. 장비 및 작업자 정보")
    st.selectbox(theme.req("장비 유형"), EQUIP_TYPES, key="equip_type")
    st.text_input(theme.req("제조사 및 모델명"), key="equip_model")
    st.text_input(theme.req("차량번호 또는 장비번호"), key="equip_serial")
    st.text_input(theme.req("정격하중"), key="equip_load", placeholder="예: 200kg")
    st.text_input(theme.req("최대작업높이"), key="equip_max_height")
    eq = st.file_uploader("장비 사진", accept_multiple_files=True, type=["png", "jpg", "jpeg", "webp"])
    _store_uploads("equip_photos", eq)
    cert = st.file_uploader(
        "관련 검사 및 자격 증빙자료",
        accept_multiple_files=True,
        type=["png", "jpg", "jpeg", "pdf", "webp"],
    )
    _store_uploads("cert_files", cert)
    if st.session_state.equip_photos:
        st.caption(f"장비 사진 {len(st.session_state.equip_photos)}장 첨부됨")
    if st.session_state.cert_files:
        st.caption(f"증빙자료 {len(st.session_state.cert_files)}건 첨부됨")
    theme.card_end()

    theme.card_start()
    st.markdown("**작업인원**")
    for i, w in enumerate(st.session_state.workers):
        c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
        with c1:
            w["role"] = st.text_input("역할", value=w["role"], key=f"w_role_{i}")
        with c2:
            w["name"] = st.text_input("성명", value=w["name"], key=f"w_name_{i}")
        with c3:
            w["phone"] = st.text_input("연락처", value=w["phone"], key=f"w_phone_{i}")
        with c4:
            st.write("")
            if st.button("삭제", key=f"w_del_{i}"):
                st.session_state.workers.pop(i)
                st.rerun()
    if st.button("작업자 추가", use_container_width=True):
        st.session_state.workers.append({"role": "작업자", "name": "", "phone": ""})
        st.rerun()
    theme.card_end()


def step3() -> None:
    theme.card_start()
    st.subheader("STEP 3. 세부 작업계획")
    st.text_area(theme.req("작업방법 및 작업순서"), key="detail_method")
    st.markdown("**작업순서 항목**")
    for i, s in enumerate(st.session_state.steps):
        c1, c2 = st.columns([5, 1])
        with c1:
            st.session_state.steps[i] = st.text_input(f"{i+1}단계", value=s, key=f"step_item_{i}")
        with c2:
            st.write("")
            if st.button("삭제", key=f"step_del_{i}"):
                st.session_state.steps.pop(i)
                st.rerun()
    if st.button("순서 항목 추가", use_container_width=True):
        st.session_state.steps.append("")
        st.rerun()
    st.text_area(theme.req("장비 설치 위치"), key="detail_install")
    st.text_area(theme.req("장비 이동경로"), key="detail_move")
    st.text_area(theme.req("작업구역 출입통제 방법"), key="detail_access")
    st.text_area(theme.req("주변 장애물 및 위험시설"), key="detail_hazards")
    site = st.file_uploader("작업장소 사진 첨부", accept_multiple_files=True, type=["png", "jpg", "jpeg", "webp"])
    _store_uploads("site_photos", site)
    if st.session_state.site_photos:
        st.caption(f"작업장소 사진 {len(st.session_state.site_photos)}장 첨부됨")
    st.text_area(theme.req("비상하강 및 구조계획"), key="detail_rescue")
    st.text_area(theme.req("비상연락망"), key="detail_emergency")
    theme.card_end()


def step4(checklist_cfg: dict) -> None:
    theme.card_start()
    st.subheader("STEP 4. 작업 전 안전점검")
    st.caption(checklist_cfg.get("notice", ""))
    etype = st.session_state.get("equip_type", EQUIP_TYPES[0])
    items = checklist_items(checklist_cfg, etype)
    st.info(f"현재 장비 유형: {etype} — 해당 장비 점검항목이 함께 표시됩니다.")
    for it in items:
        rec = st.session_state.checks.setdefault(it["id"], {})
        crit = " [중대]" if it.get("critical") else ""
        label = it["label"] + crit
        box = st.container()
        with box:
            result = st.radio(
                label,
                CHECK_OPTS,
                index=CHECK_OPTS.index(rec["result"]) if rec.get("result") in CHECK_OPTS else None,
                key=f"chk_{it['id']}",
                horizontal=True,
            )
            rec["result"] = result
            if result == "부적합":
                st.markdown('<div class="unfit">부적합 — 개선 후 재점검이 필요합니다.</div>', unsafe_allow_html=True)
                rec["improvement"] = st.text_area("개선내용", value=rec.get("improvement", ""), key=f"imp_{it['id']}")
                rec["recheck"] = st.selectbox(
                    "재점검 결과",
                    ["미실시", "적합", "부적합"],
                    index=["미실시", "적합", "부적합"].index(rec.get("recheck") or "미실시"),
                    key=f"re_{it['id']}",
                )
            elif result == "해당 없음":
                rec["na_reason"] = st.text_input("해당 없음 사유", value=rec.get("na_reason", ""), key=f"na_{it['id']}")
    theme.card_end()


def step5(risks_cfg: dict) -> None:
    theme.card_start()
    st.subheader("STEP 5. 위험요인 및 안전대책")
    st.caption(risks_cfg.get("notice", ""))
    items = risks_cfg.get("items", [])
    labels = [x["label"] for x in items]
    id_by_label = {x["label"]: x["id"] for x in items}
    default_m = {x["id"]: x["measures"] for x in items}
    prev_labels = [x["label"] for x in items if x["id"] in st.session_state.risk_selected]
    chosen = st.multiselect("위험요인 선택", labels, default=prev_labels)
    selected_ids = [id_by_label[x] for x in chosen]
    st.session_state.risk_selected = selected_ids
    for x in items:
        if x["id"] in selected_ids:
            if x["id"] not in st.session_state.risk_measures:
                st.session_state.risk_measures[x["id"]] = default_m[x["id"]]
            st.session_state.risk_measures[x["id"]] = st.text_area(
                f"예방대책 — {x['label']}",
                value=st.session_state.risk_measures[x["id"]],
                key=f"meas_{x['id']}",
            )
    theme.card_end()


def _draw_signature(title: str) -> None:
    st.markdown(f"**{title} 서명**")
    canvas_ok = False
    try:
        from streamlit_drawable_canvas import st_canvas

        nonce = st.session_state.get(f"sig_nonce_{title}", 0)
        canvas = st_canvas(
            fill_color="rgba(255,255,255,0)",
            stroke_width=2,
            stroke_color="#111111",
            background_color="#FFFFFF",
            height=160,
            width=320,
            drawing_mode="freedraw",
            key=f"canvas_{title}_{nonce}",
        )
        canvas_ok = True
        if st.button(f"{title} 서명 저장", key=f"save_sig_{title}"):
            if canvas.image_data is not None:
                img = Image.fromarray(canvas.image_data.astype("uint8"), mode="RGBA")
                buf = io.BytesIO()
                img.convert("RGB").save(buf, format="PNG")
                st.session_state.sig_bytes[title] = buf.getvalue()
                st.session_state.signatures[title] = True
                st.success("서명이 저장되었습니다.")
            else:
                st.warning("서명을 먼저 그려 주세요.")
        if st.button(f"{title} 서명 초기화", key=f"clr_sig_{title}"):
            st.session_state.sig_bytes.pop(title, None)
            st.session_state.signatures.pop(title, None)
            st.session_state[f"sig_nonce_{title}"] = nonce + 1
            st.rerun()
    except Exception:
        canvas_ok = False
    if not canvas_ok:
        up = st.file_uploader(f"{title} 서명 이미지", type=["png", "jpg", "jpeg"], key=f"up_sig_{title}")
        if up:
            st.session_state.sig_bytes[title] = up.getvalue()
            st.session_state.signatures[title] = True
        if st.button(f"{title} 서명 초기화", key=f"clr_sig2_{title}"):
            st.session_state.sig_bytes.pop(title, None)
            st.session_state.signatures.pop(title, None)
            st.rerun()
    if title in st.session_state.sig_bytes:
        st.image(st.session_state.sig_bytes[title], caption=f"{title} 서명 미리보기", width=220)


def step6(form: dict, checklist_cfg: dict, risks_cfg: dict) -> None:
    theme.card_start()
    st.subheader("STEP 6. 최종 확인 및 서명")
    st.warning("제출은 작업계획서 제출이며, 관리자 검토 전에는 작업허가가 완료된 것이 아닙니다.")
    b, e = form["basic"], form["equip"]
    st.markdown("**미리보기**")
    st.write(
        {
            "기본정보": b,
            "장비": e,
            "작업인원": form["workers"],
            "세부계획": form["detail"],
            "점검": form["checks"],
            "위험요인": form["risks"],
        }
    )
    st.checkbox("안전수칙을 확인하였고, 기재된 내용이 실제 작업과 일치함을 확인합니다.", key="rules_ok")
    st.text_input(theme.req("작성자 성명"), key="author_name")
    st.text_input(theme.req("현장책임자 성명"), key="manager_name")
    _draw_signature("작성자")
    _draw_signature("현장책임자")
    st.markdown("**작업자별 서명**")
    names = [w["name"] for w in st.session_state.workers if str(w.get("name") or "").strip()]
    if names:
        who = st.selectbox("서명할 작업자", names, key="sig_worker_pick")
        _draw_signature(f"작업자:{who}")
    else:
        st.caption("STEP 2에서 작업자 성명을 입력하면 서명란이 생성됩니다.")
    theme.card_end()

    errors = validate_form(form, checklist_cfg)
    if errors:
        st.error("제출할 수 없습니다. 아래 항목을 보완하세요.")
        for err in errors:
            st.write(f"- {err}")
    else:
        st.success("필수 항목과 안전점검 기준을 충족했습니다. 제출할 수 있습니다.")

    if st.button("작업계획서 최종 제출", type="primary", use_container_width=True, disabled=bool(errors)):
        _submit(form, checklist_cfg, risks_cfg)


def _save_bytes(folder: Path, name: str, data: bytes) -> str:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(data)
    return str(path)


def _submit(form: dict, checklist_cfg: dict, risks_cfg: dict) -> None:
    dup = duplicate_key(form["basic"], form["equip"])
    exist = db.find_duplicate(dup)
    if exist and not st.session_state.parent_plan_id:
        st.error(f"동일 업체·일자·장소·장비의 미완료 문서가 있습니다. (문서번호 {exist['doc_no']}) 중복 제출할 수 없습니다.")
        return
    now = datetime.now().isoformat(timespec="seconds")
    payload = dict(form)
    payload["doc_no"] = db.next_doc_no()
    payload["created_at"] = now
    payload["duplicate_key"] = dup
    payload["risk_meta"] = risks_cfg.get("items", [])
    payload["permit"] = False  # 작업허가와 구분
    plan_id = db.insert_plan(payload, None, parent_id=st.session_state.parent_plan_id)
    folder = db.UPLOAD_DIR / str(plan_id)
    photo_paths = []
    for i, f in enumerate(st.session_state.equip_photos):
        p = _save_bytes(folder, f"equip_{i}_{f['name']}", f["data"])
        db.add_attachment(plan_id, "장비사진", f["name"], p)
        photo_paths.append(p)
    for i, f in enumerate(st.session_state.cert_files):
        p = _save_bytes(folder, f"cert_{i}_{f['name']}", f["data"])
        db.add_attachment(plan_id, "증빙", f["name"], p)
        if f["name"].lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            photo_paths.append(p)
    for i, f in enumerate(st.session_state.site_photos):
        p = _save_bytes(folder, f"site_{i}_{f['name']}", f["data"])
        db.add_attachment(plan_id, "작업장소", f["name"], p)
        photo_paths.append(p)
    sig_map = {}
    for title, data in st.session_state.sig_bytes.items():
        p = _save_bytes(folder, f"sig_{title}.png", data)
        db.add_attachment(plan_id, "서명", title, p)
        sig_map[title] = p
    payload["confirm"]["signatures"] = sig_map
    payload["photo_paths"] = photo_paths
    pdf_path = db.PDF_DIR / pdf_filename(payload)
    build_pdf(payload, pdf_path, checklist_cfg)
    # payload에 파일 경로 반영 후 저장
    import json

    conn = db.get_conn()
    conn.execute(
        "UPDATE plans SET payload=?, pdf_path=? WHERE id=?",
        (json.dumps(payload, ensure_ascii=False), str(pdf_path), plan_id),
    )
    conn.commit()
    conn.close()
    st.session_state.submitted = {
        "id": plan_id,
        "doc_no": payload["doc_no"],
        "pdf": str(pdf_path),
    }
    st.session_state.contractor_gate = payload["basic"]["contractor"]
    st.session_state.step = 1
    st.rerun()


def render() -> None:
    _init()
    # 위젯 기본값 (최초 1회)
    st.session_state.setdefault("basic_work_date", date.today())
    st.session_state.setdefault("basic_start_time", time(8, 0))
    st.session_state.setdefault("basic_end_time", time(17, 0))
    st.session_state.setdefault("equip_type", EQUIP_TYPES[0])
    if st.session_state.get("contractor_gate"):
        st.session_state.setdefault("basic_contractor", st.session_state.contractor_gate)

    checklist_cfg, risks_cfg = db.load_configs()
    theme.header("외부 보수업체 작업계획서 작성 · 제출은 작업허가가 아닙니다")

    if st.session_state.get("submitted"):
        info = st.session_state.submitted
        st.markdown('<div class="ok-box">', unsafe_allow_html=True)
        st.subheader("제출이 완료되었습니다")
        st.write(f"문서번호: **{info['doc_no']}**")
        st.write("상태는 **검토대기**입니다. 관리자 검토 전까지 작업허가로 표시되지 않습니다.")
        pdf = Path(info["pdf"])
        if pdf.exists():
            st.download_button(
                "PDF 다운로드",
                data=pdf.read_bytes(),
                file_name=pdf.name,
                mime="application/pdf",
                use_container_width=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)
        if st.button("새 작업계획서 작성", use_container_width=True):
            for k in list(st.session_state.keys()):
                if k not in ("contractor_gate", "contractor_code_ok"):
                    del st.session_state[k]
            st.rerun()
        return

    st.progress(st.session_state.step / 6, text=f"진행률 {st.session_state.step}/6 단계")
    form = collect_form()
    if st.session_state.step == 1:
        step1()
    elif st.session_state.step == 2:
        step2()
    elif st.session_state.step == 3:
        step3()
    elif st.session_state.step == 4:
        step4(checklist_cfg)
    elif st.session_state.step == 5:
        step5(risks_cfg)
    else:
        form = collect_form()
        step6(form, checklist_cfg, risks_cfg)
    _nav()
