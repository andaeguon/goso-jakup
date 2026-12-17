"""제출 전 필수값·안전점검 검증."""
from __future__ import annotations


def duplicate_key(basic: dict, equip: dict) -> str:
    return "|".join(
        [
            (basic.get("contractor") or "").strip(),
            (basic.get("work_date") or "").strip(),
            (basic.get("location") or "").strip(),
            (equip.get("serial") or "").strip(),
        ]
    )


def checklist_items(checklist_cfg: dict, equip_type: str) -> list[dict]:
    items = list(checklist_cfg.get("common", []))
    extra = checklist_cfg.get("by_equipment", {}).get(equip_type, [])
    items.extend(extra)
    return items


def validate_form(form: dict, checklist_cfg: dict) -> list[str]:
    errors: list[str] = []
    b = form.get("basic") or {}
    required_basic = {
        "site_name": "사업장명",
        "contractor": "업체명",
        "site_manager": "현장책임자",
        "phone": "연락처",
        "work_date": "작업일자",
        "start_time": "작업 시작시간",
        "end_time": "작업 종료시간",
        "location": "작업장소",
        "work_desc": "작업내용",
        "height": "작업높이",
    }
    for k, label in required_basic.items():
        if not str(b.get(k) or "").strip():
            errors.append(f"기본정보: {label}을(를) 입력하세요.")

    e = form.get("equip") or {}
    if not e.get("type"):
        errors.append("장비 유형을 선택하세요.")
    for k, label in {
        "model": "제조사 및 모델명",
        "serial": "차량번호 또는 장비번호",
        "load": "정격하중",
        "max_height": "최대작업높이",
    }.items():
        if not str(e.get(k) or "").strip():
            errors.append(f"장비정보: {label}을(를) 입력하세요.")

    workers = form.get("workers") or []
    named = [w for w in workers if str(w.get("name") or "").strip()]
    if len(named) < 1:
        errors.append("작업인원을 1명 이상 입력하세요.")

    d = form.get("detail") or {}
    for k, label in {
        "method": "작업방법 및 작업순서",
        "install_pos": "장비 설치 위치",
        "move_path": "장비 이동경로",
        "access_control": "작업구역 출입통제 방법",
        "hazards": "주변 장애물 및 위험시설",
        "rescue": "비상하강 및 구조계획",
        "emergency": "비상연락망",
    }.items():
        if not str(d.get(k) or "").strip():
            errors.append(f"세부 작업계획: {label}을(를) 입력하세요.")
    steps = [s for s in (d.get("steps") or []) if str(s).strip()]
    if not steps:
        errors.append("작업순서 항목을 1개 이상 입력하세요.")

    items = checklist_items(checklist_cfg, e.get("type") or "")
    checks = form.get("checks") or {}
    for it in items:
        rec = checks.get(it["id"]) or {}
        result = rec.get("result")
        if not result:
            errors.append(f"안전점검 미선택: {it['label']}")
            continue
        if result == "해당 없음" and not str(rec.get("na_reason") or "").strip():
            errors.append(f"해당 없음 사유 필요: {it['label']}")
        if result == "부적합":
            if not str(rec.get("improvement") or "").strip():
                errors.append(f"부적합 개선내용 필요: {it['label']}")
            if rec.get("recheck") != "적합":
                if it.get("critical"):
                    errors.append(f"중대항목 재점검 미완료: {it['label']}")
                else:
                    errors.append(f"부적합 항목 재점검 필요: {it['label']}")

    risks = form.get("risks") or {}
    selected = risks.get("selected") or []
    if not selected:
        errors.append("위험요인을 1개 이상 선택하세요.")
    measures = risks.get("measures") or {}
    for rid in selected:
        if not str(measures.get(rid) or "").strip():
            errors.append("선택한 위험요인의 예방대책을 작성하세요.")

    conf = form.get("confirm") or {}
    if not conf.get("rules_ok"):
        errors.append("안전수칙 확인에 동의해야 제출할 수 있습니다.")
    if not str(conf.get("author_name") or "").strip():
        errors.append("작성자 성명을 입력하세요.")
    if not str(conf.get("manager_name") or "").strip():
        errors.append("현장책임자 성명을 입력하세요.")
    sigs = conf.get("signatures") or {}
    if not sigs.get("작성자"):
        errors.append("작성자 서명이 필요합니다.")
    if not sigs.get("현장책임자"):
        errors.append("현장책임자 서명이 필요합니다.")
    return errors
