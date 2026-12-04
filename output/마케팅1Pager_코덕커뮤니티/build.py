# -*- coding: utf-8 -*-
"""마케팅 1Pager — 코덕 커뮤니티 '코덕라운지'(가칭) 빌드 스크립트"""
import math
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

# ── 스타일 (1회 정의 후 재사용) ─────────────────────────────
F_TITLE = Font(name="맑은 고딕", size=16, bold=True, color="1F2A44")
F_SUB = Font(name="맑은 고딕", size=9, color="7F7F7F")
F_SEC = Font(name="맑은 고딕", size=11, bold=True, color="FFFFFF")
F_HEAD = Font(name="맑은 고딕", size=10, bold=True, color="212121")
F_LABEL = Font(name="맑은 고딕", size=10, bold=True, color="212121")
F_BODY = Font(name="맑은 고딕", size=10, color="212121")
F_NUM = Font(name="Consolas", size=10, color="212121")
F_NUM_B = Font(name="Consolas", size=10, bold=True, color="212121")
F_NOTE = Font(name="맑은 고딕", size=9, italic=True, color="808080")
F_NOTE_B = Font(name="맑은 고딕", size=9, bold=True, color="1F2A44")

FILL_SEC = PatternFill("solid", start_color="1F4E79", end_color="1F4E79")
FILL_HEAD = PatternFill("solid", start_color="D9E1F2", end_color="D9E1F2")
FILL_LABEL = PatternFill("solid", start_color="F7F9FC", end_color="F7F9FC")
FILL_INPUT = PatternFill("solid", start_color="FFF2CC", end_color="FFF2CC")
FILL_AUTO = PatternFill("solid", start_color="EDEDED", end_color="EDEDED")
FILL_WHITE = PatternFill("solid", start_color="FFFFFF", end_color="FFFFFF")

A_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
A_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
A_RIGHT = Alignment(horizontal="right", vertical="center")
A_NOTE = Alignment(horizontal="left", vertical="top", wrap_text=True)

THIN = Side(border_style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

COLS = "ABCDEFGH"
WIDTH = {"A": 17, "B": 17, "C": 17, "D": 17, "E": 17, "F": 17, "G": 17, "H": 17, "I": 48}
NOTE_COL = 9

FMT_WON = "#,##0"
FMT_PCT1 = "0.0%"
FMT_PCT2 = "0.00%"
FMT_DATE = "yyyy-mm-dd"

CHANNELS = ["메타(인스타그램·페이스북)", "네이버 검색광고", "유튜브 광고", "카카오 모먼트",
            "틱톡 광고", "구글 검색광고", "당근 광고", "인플루언서 협업"]
CREATIVE_TYPES = ["영상(숏폼)", "이미지", "카드뉴스", "텍스트(검색)"]
CHECKS = ["O", "X", "해당없음"]


def col_idx(letter):
    return COLS.index(letter) + 1


def span_width(c1, c2):
    return sum(WIDTH[COLS[i]] for i in range(col_idx(c1) - 1, col_idx(c2)))


def lines_needed(text, width):
    """한글 1자 ≈ 2칸 기준으로 줄 수 추정"""
    if text is None:
        return 1
    total = 0
    for part in str(text).split("\n"):
        units = sum(2 if ord(ch) > 0x2E80 else 1.1 for ch in part)
        total += max(1, math.ceil(units / max(width * 0.95 - 1, 1)))
    return total


class Sheet:
    def __init__(self, ws):
        self.ws = ws
        self.row = 1

    def put(self, r, c1, c2, value, font=F_BODY, fill=FILL_INPUT, align=A_LEFT, fmt=None):
        """c1~c2 병합(1회) 후 좌상단 셀에만 값 할당, 범위 전체 테두리·배경"""
        ws = self.ws
        i1, i2 = col_idx(c1), col_idx(c2)
        if i2 > i1:
            ws.merge_cells(start_row=r, start_column=i1, end_row=r, end_column=i2)
        for i in range(i1, i2 + 1):
            cell = ws.cell(row=r, column=i)
            cell.border = BORDER
            cell.fill = fill
        cell = ws.cell(row=r, column=i1, value=value)
        cell.font = font
        cell.alignment = align
        if fmt:
            cell.number_format = fmt
        if isinstance(value, str) and not value.startswith("="):
            return lines_needed(value, span_width(c1, c2))
        return 1

    def note(self, r, text, bold=False):
        cell = self.ws.cell(row=r, column=NOTE_COL, value=text)
        cell.font = F_NOTE_B if bold else F_NOTE
        cell.alignment = A_NOTE
        return lines_needed(text, WIDTH["I"])

    def height(self, r, lines, minimum=22):
        self.ws.row_dimensions[r].height = max(minimum, lines * 14 + 8)

    def section(self, title, note=None):
        r = self.row
        self.put(r, "A", "H", title, font=F_SEC, fill=FILL_SEC)
        n = self.note(r, note, bold=True) if note else 1
        self.height(r, n, 28)
        self.row += 1

    def header(self, spans, note=None):
        r = self.row
        n = 1
        for c1, c2, text in spans:
            n = max(n, self.put(r, c1, c2, text, font=F_HEAD, fill=FILL_HEAD, align=A_CENTER))
        if note:
            n = max(n, self.note(r, note))
        self.height(r, n, 26)
        self.row += 1

    def line(self, cells, note=None, minimum=22):
        """cells: (c1, c2, value, kind) / kind: label|input|auto|num_in|num_auto + 옵션 fmt"""
        r = self.row
        n = 1
        for spec in cells:
            c1, c2, value, kind = spec[:4]
            fmt = spec[4] if len(spec) > 4 else None
            if kind == "label":
                k = self.put(r, c1, c2, value, font=F_LABEL, fill=FILL_LABEL)
            elif kind == "label_c":
                k = self.put(r, c1, c2, value, font=F_LABEL, fill=FILL_LABEL, align=A_CENTER)
            elif kind == "input":
                k = self.put(r, c1, c2, value)
            elif kind == "input_c":
                k = self.put(r, c1, c2, value, align=A_CENTER)
            elif kind == "num_in":
                k = self.put(r, c1, c2, value, font=F_NUM, align=A_RIGHT, fmt=fmt)
            elif kind == "num_auto":
                k = self.put(r, c1, c2, value, font=F_NUM, fill=FILL_AUTO, align=A_RIGHT, fmt=fmt)
            elif kind == "num_total":
                k = self.put(r, c1, c2, value, font=F_NUM_B, fill=FILL_AUTO, align=A_RIGHT, fmt=fmt)
            elif kind == "auto_text":
                k = self.put(r, c1, c2, value, fill=FILL_AUTO)
            elif kind == "auto_label":
                k = self.put(r, c1, c2, value, font=F_LABEL, fill=FILL_AUTO, align=A_CENTER)
            else:
                raise ValueError(kind)
            n = max(n, k)
        if note:
            n = max(n, self.note(r, note))
        self.height(r, n, minimum)
        self.row += 1
        return r

    def gap(self, h=10):
        self.ws.row_dimensions[self.row].height = h
        self.row += 1


def build():
    wb = Workbook()
    ws = wb.active
    ws.title = "마케팅 1Pager"
    lst = wb.create_sheet("목록")
    for i, v in enumerate(CHANNELS, start=1):
        lst.cell(row=i, column=1, value=v).font = F_BODY
    for i, v in enumerate(CREATIVE_TYPES, start=1):
        lst.cell(row=i, column=2, value=v).font = F_BODY
    for i, v in enumerate(CHECKS, start=1):
        lst.cell(row=i, column=3, value=v).font = F_BODY
    lst.sheet_state = "hidden"

    dv_ch = DataValidation(type="list", formula1=f"=목록!$A$1:$A${len(CHANNELS)}", allow_blank=True)
    dv_ty = DataValidation(type="list", formula1=f"=목록!$B$1:$B${len(CREATIVE_TYPES)}", allow_blank=True)
    dv_ck = DataValidation(type="list", formula1=f"=목록!$C$1:$C${len(CHECKS)}", allow_blank=True)
    for dv in (dv_ch, dv_ty, dv_ck):
        ws.add_data_validation(dv)

    for k, w in WIDTH.items():
        ws.column_dimensions[k].width = w
    ws.sheet_view.showGridLines = False

    s = Sheet(ws)

    # ── 제목 ─────────────────────────────────────────────
    ws.cell(row=1, column=1, value="마케팅 1Pager — 코덕라운지(가칭)").font = F_TITLE
    ws.row_dimensions[1].height = 32
    ws.cell(row=2, column=1, value="카테고리·피부 타입별 방에서 후기와 제품 링크를 주고받는 코덕 커뮤니티 서비스로 작성한 1Pager임. "
                                   "숫자는 계획을 세우기 위한 가정값이며 실제 광고 성과와 다를 수 있음.").font = F_SUB
    ws.row_dimensions[2].height = 20
    s.row = 3
    s.gap(8)

    # 범례
    r = s.row
    s.put(r, "A", "A", "범례", font=F_LABEL, fill=FILL_LABEL, align=A_CENTER)
    s.put(r, "B", "C", "직접 작성하는 칸", align=A_CENTER)
    s.put(r, "D", "E", "자동 계산(수식, 수정 X)", fill=FILL_AUTO, align=A_CENTER)
    s.put(r, "F", "H", "▼ 표시 칸은 목록에서 선택", fill=FILL_WHITE, align=A_CENTER)
    s.height(r, 1, 24)
    s.row += 1
    s.gap(8)

    s.line([("A", "A", "서비스명", "label"), ("B", "D", "코덕라운지(가칭)", "input"),
            ("E", "E", "작성자(팀)", "label"), ("F", "H", "OO조 (PM OOO, 마케팅 OOO)", "input")])
    s.line([("A", "A", "작성일", "label"), ("B", "D", date(2026, 12, 3), "num_in", FMT_DATE),
            ("E", "E", "버전", "label"), ("F", "H", "v1.0", "input")])
    s.gap()

    # ── 1. 마케팅 대상 제품 ──────────────────────────────────
    s.section("1. 마케팅 대상 제품")
    s.line([("A", "A", "제품명", "label"), ("B", "H", "코덕라운지 (모바일 앱·모바일 웹)", "input")])
    s.line([("A", "A", "한 줄 소개", "label"),
            ("B", "H", "카테고리별·피부 타입별로 나뉜 방에서 나와 상황이 같은 코덕들과 실사용 후기와 제품 링크를 "
                       "주고받아, 다음 화장품을 살 때 실패를 줄여 주는 코덕 커뮤니티", "input")], minimum=30)
    s.line([("A", "A", "핵심 가치(USP)", "label"),
            ("B", "H", "'지성·쿠션방', '민감성·선크림방'처럼 내 피부 타입과 관심 카테고리가 같은 방에서, "
                       "같은 처지인 사람의 실사용 후기와 제품 링크를 바로 받아 '나한테 맞는 것'만 산다", "input")],
           minimum=30)
    s.line([("A", "A", "해결하는 고객 문제", "label"),
            ("B", "H", "후기는 넘쳐나지만 쓴 사람의 피부 타입이 제각각이고 협찬 글도 섞여 있어 나한테 맞을지 "
                       "알 수 없다. 그래서 사 놓고 안 맞는 화장품이 화장대에 계속 쌓인다.", "input")], minimum=30)
    s.line([("A", "A", "경쟁 서비스·대안", "label"),
            ("B", "H", "직접 경쟁: 화해, 글로우픽, 올리브영 앱 리뷰 (후기는 많지만 쓴 사람에게 되물을 수 없음)\n"
                       "간접 대안: 카카오 오픈채팅 뷰티방, 네이버 뷰티 카페(파우더룸), 더쿠 뷰티방, 인스타·유튜브 뷰티 크리에이터",
             "input")], minimum=36)
    s.gap()

    # ── 2. 타겟 페르소나 ────────────────────────────────────
    s.section("2. 타겟 페르소나")
    persona = [
        ("이름(가명)·한 줄 요약", "박서연(가명), 신상 나오면 꼭 써 봐야 직성이 풀리는 26세 코덕 직장인"),
        ("연령 / 성별", "26세 / 여성 (타겟팅: 20 ~ 34세, 여성 중심)"),
        ("직업·생활 상황", "입사 3년차 디자이너, 경기 성남 거주. 평일 7시 퇴근, 화장품에 한 달 15만 원 안팎 지출"),
        ("라이프스타일", "올리브영 세일 때마다 장바구니를 채움. 화장대에 반도 못 쓴 제품이 30개 넘고, "
                     "다 쓴 제품은 공병 사진을 찍어 기록하는 걸 좋아함"),
        ("관심사·주 이용 매체", "출퇴근길 인스타그램 릴스(뷰티 계정 팔로우), 유튜브 뷰티 크리에이터, "
                         "사기 직전엔 네이버 검색과 올리브영 리뷰 확인"),
        ("Pain Point", "\"후기가 아무리 많아도 저랑 피부가 다르면 소용없어요. 저 같은 지성·쿨톤인 사람한테 "
                       "'이거 써 보니 어때요?'라고 직접 묻고 싶어요.\""),
        ("현재 대안", "올리브영 리뷰 필터와 뷰티 카페 눈팅, 오픈채팅 뷰티방도 들어가 봤지만 피부 타입이 섞여 있고 "
                    "홍보 링크가 많아 나옴. 결국 안 맞는 제품은 당근에 되팔거나 버림"),
        ("타겟 선정 이유", "구매가 잦아 실패 비용을 자주 겪고, 자기 후기와 산 곳 링크를 기꺼이 나누는 사람이라 방의 대화를 "
                       "채워 줌. 인스타·유튜브에서 연령·뷰티 관심사로 찾아가기 쉬움"),
    ]
    for label, text in persona:
        s.line([("A", "A", label, "label"), ("B", "H", text, "input")], minimum=28)
    s.gap()

    # ── 3. 마케팅 목표 ─────────────────────────────────────
    s.section("3. 마케팅 목표", "목표는 잴 수 있는 숫자로 적음. 기간과 기준값이 함께 있어야 함.")
    s.line([("A", "A", "북극성 지표(NSM)", "label"),
            ("B", "H", "주간 '방에서 실사용 후기나 제품 링크를 주고받은' 사용자 수", "input")],
           note="북극성 지표(North Star Metric): 고객이 서비스의 가치를 경험했음을 보여주는 단 하나의 지표")
    s.header([("A", "A", "정량 목표"), ("B", "C", "지표 정의·계산식"), ("D", "D", "목표치"),
              ("E", "E", "현재·기준치"), ("F", "F", "측정 도구"), ("G", "H", "비고")])
    goals = [
        ("광고 CTR", "광고 클릭 수 ÷ 노출 수", "1.2%", "없음(첫 집행)", "매체 광고관리자", "메타 기준",
         "유입 단계 지표. CTR(클릭률): 광고를 본 사람 중 누른 사람 비율"),
        ("가입 CPA", "광고비 ÷ 회원가입 수", "4,500원 이하", "없음(첫 집행)", "GA4 + 광고관리자", "채널별 비교",
         "전환 단계 지표. CPA(가입 1명당 비용)"),
        ("7일 내 방 참여율", "가입 후 7일 안에 방에 들어가 후기·질문·링크를 1건 이상 올린 사람 ÷ 가입자", "25%",
         "없음(첫 집행)", "GA4", "커뮤니티 핵심 행동", "활성 단계 지표. 방은 '보기'보다 '주고받기'가 핵심"),
        ("7일 재방문율", "가입 후 7일 안에 다시 들어온 사람 ÷ 가입자", "30%", "없음(첫 집행)", "GA4",
         "2차 집행 후 측정", "리텐션(다시 찾아오는 정도) 지표"),
    ]
    for g in goals:
        s.line([("A", "A", g[0], "input"), ("B", "C", g[1], "input"), ("D", "D", g[2], "input_c"),
                ("E", "E", g[3], "input"), ("F", "F", g[4], "input"), ("G", "H", g[5], "input")],
               note=g[6], minimum=30)
    s.line([("A", "A", "정성 목표", "label"),
            ("B", "H", "'나랑 같은 피부끼리 물어보고 사는 곳'이라는 인식 만들기. 방마다 대화를 이끌 열성 코덕 "
                       "10명을 '얼리 크루'로 모으고, 방 후기를 보고 산 사람에게 '이번엔 실패하지 않았는지' 인터뷰 5건 확보",
             "input")],
           note="인지·브랜드 이미지, 고객 의견 확보처럼 숫자로 재기 어려운 목표", minimum=30)
    s.gap()

    # ── 4. 유저 시나리오 ───────────────────────────────────
    s.section("4. 마케팅을 통한 유저 시나리오(고객여정)",
              "어떤 고객이 언제 어떻게 광고를 접하고, 어떤 이유로 들어와 최종 행동을 하는지")
    s.line([("A", "A", "시나리오 요약", "label"),
            ("B", "H", "서연은 퇴근길 지하철에서 릴스를 넘기다 '지성·쿨톤만 모인 쿠션방, 지금 23명이 이야기 중' 영상을 본다. "
                       "얼마 전 산 쿠션이 들떴던 게 떠올라 광고를 누르고, 가입 없이 피부 타입과 카테고리만 골라 "
                       "'지성·쿠션방' 대화를 미리 본다. 사려던 쿠션을 직접 물어보려고 카카오로 간편가입해 방에 들어가 질문하자, "
                       "같은 피부인 사람들이 실사용 후기와 더 잘 맞았던 제품 링크를 보내 준다. 그 링크로 산 쿠션이 잘 맞자, "
                       "'지성·쿠션방에 새 후기 5개' 알림을 받고 다시 들어와 자기 후기와 링크를 남긴다.", "input")],
           note="페르소나가 주인공인 짧은 이야기. 아래 표는 이 이야기를 단계별로 나눈 것", minimum=60)
    s.header([("A", "A", "단계"), ("B", "C", "고객 상황·생각"), ("D", "D", "고객 행동"), ("E", "E", "접점·채널"),
              ("F", "G", "전달 메시지"), ("H", "H", "측정 지표")])
    journey = [
        ("인지", "퇴근길 지하철, '또 쿠션 실패했네…'", "릴스 영상 시청", "인스타 릴스 광고",
         "지성·쿨톤만 모인 쿠션방, 지금 23명이 이야기 중", "3초 시청률, CTR", "광고를 처음 보는 순간. 어떤 상황에서 보나?"),
        ("관심·탐색", "다음 쿠션 사기 전, 나랑 피부 같은 사람 후기가 궁금함", "'지성 쿠션 추천' 검색", "네이버 검색광고",
         "같은 피부끼리 쿠션 후기 나누는 방", "CTR, CPC", "검색·비교하는 단계"),
        ("유입(랜딩)", "정말 나랑 같은 피부인 사람들만 있을까 반신반의", "피부 타입·카테고리 골라 방 대화 미리 보기",
         "랜딩 페이지", "가입 없이 내 피부 방 미리 보기", "이탈률, 방 미리보기율", "랜딩 페이지 첫 화면에서 무엇을 보나"),
        ("전환(가입)", "사려던 제품을 방 사람들에게 직접 물어보고 싶음", "카카오 간편가입 후 방 입장, 질문 올리기",
         "서비스 화면(방)", "3초 가입하고 같은 피부 코덕에게 물어보기", "가입 전환율, CPA", "가입을 결정하는 이유와 걸림돌"),
        ("구매·재방문", "방에서 받은 링크로 산 제품이 잘 맞음. 다음 것도 여기서 고르고 싶음",
         "받은 링크로 구매, 알림 보고 재방문, 자기 후기·링크 공유", "앱 푸시, 방 초대 링크",
         "지성·쿠션방에 새 후기 5개가 올라왔어요", "7일 재방문율, 방 참여율, 링크 클릭 수",
         "다시 오게 만드는 장치(알림, 친구 초대). 이 서비스는 '구매 실패가 줄었다'는 경험이 재방문 이유"),
    ]
    for j in journey:
        s.line([("A", "A", j[0], "label_c"), ("B", "C", j[1], "input"), ("D", "D", j[2], "input"),
                ("E", "E", j[3], "input"), ("F", "G", j[4], "input"), ("H", "H", j[5], "input")],
               note=j[6], minimum=34)
    s.gap()

    # ── 5. 채널 ───────────────────────────────────────────
    s.section("5. 마케팅 채널 및 전달 방법",
              "페르소나의 주 이용 매체(2번)와 고객여정 접점(4번)에서 고름. 초기에는 2 ~ 3개 채널이 적당함.")
    s.header([("A", "A", "채널 ▼"), ("B", "B", "광고 상품·지면"), ("C", "D", "타겟팅 설정"), ("E", "E", "과금·최적화"),
              ("F", "F", "랜딩 페이지"), ("G", "H", "선택 이유")])
    channels = [
        ("메타(인스타그램·페이스북)", "릴스·스토리 광고", "서울·경기, 20 ~ 34세 여성,\n관심사: 화장품·메이크업·스킨케어·올리브영",
         "CPC / 랜딩 방문 최적화", "랜딩 A(내 피부 방 미리보기형)",
         "타겟이 매일 쓰는 매체. 숏폼으로 '같은 피부끼리 후기·링크를 주고받는 방' 장면을 바로 보여줄 수 있음",
         "채널은 목록에서 선택. 여기 적은 채널명이 8번 예산표와 10번 결과표에 자동으로 들어감"),
        ("네이버 검색광고", "파워링크", "키워드: 지성 쿠션 추천, 쿨톤 립 추천,\n수부지 토너, 화장품 실사용 후기",
         "CPC", "랜딩 A(내 피부 방 미리보기형)",
         "사기 직전 검색하는 고객은 실패하기 싫은 마음이 가장 커 가입 전환율이 높을 것으로 예상",
         "타겟팅은 광고관리자에서 실제로 설정할 값(지역, 연령, 관심사, 키워드)"),
        ("유튜브 광고", "쇼츠 광고", "20 ~ 34세 여성,\n뷰티·메이크업 채널 시청자", "CPC",
         "랜딩 B(실패템 고백 이벤트 방)", "뷰티 영상을 오래 보는 층에서 방에 후기를 올릴 사람이 모이는지 테스트", None),
    ]
    ch_rows = []
    for c in channels:
        r = s.line([("A", "A", c[0], "input"), ("B", "B", c[1], "input"), ("C", "D", c[2], "input"),
                    ("E", "E", c[3], "input"), ("F", "F", c[4], "input"), ("G", "H", c[5], "input")],
                   note=c[6], minimum=44)
        dv_ch.add(f"A{r}")
        ch_rows.append(r)
    s.gap()

    # ── 6. 소재 ───────────────────────────────────────────
    s.section("6. 마케팅 내용(콘텐츠·광고 소재)",
              "소재마다 검증할 가설을 하나씩. A/B 테스트(두 안 비교)는 한 번에 한 가지 요소만 바꿈.")
    s.header([("A", "A", "소재"), ("B", "B", "유형 ▼"), ("C", "C", "헤드 카피"), ("D", "E", "구성·본문"),
              ("F", "F", "CTA 문구"), ("G", "H", "검증 가설")])
    creatives = [
        ("소재 A", "영상(숏폼)", "지성·쿨톤만 모인 쿠션방, 지금 23명이 이야기 중",
         "0 ~ 3초 들뜬 쿠션 클로즈업 → 피부 타입·카테고리 고르는 화면 → 방에서 후기와 제품 링크를 주고받는 대화",
         "내 피부 방 들어가기", "'같은 피부끼리 모인 방' 메시지가 소재 B의 '구매 실패 줄이기' 메시지보다 CTR이 높을 것",
         "헤드 카피는 Pain Point(2번)에서, CTA(행동 유도 문구)는 고객이 바로 할 행동으로"),
        ("소재 B", "영상(숏폼)", "이번 달에도 안 맞는 화장품 사셨나요?",
         "화장대에 쌓인 실패템 → 같은 피부 방에서 받은 후기·링크 → 잘 맞는 제품을 바르는 장면",
         "실패 없이 고르기", "'구매 실패 줄이기' 메시지가 소재 A보다 가입 전환율이 높을 것",
         "영상은 0 ~ 3초 첫 장면이 핵심. 구성은 장면 순서대로"),
        ("소재 C", "텍스트(검색)", "지성 쿠션, 같은 피부끼리 물어보고 사요 | 코덕라운지",
         "피부 타입·카테고리별 방에서 실사용 후기와 제품 링크를 무료로", "내 피부 방 보기",
         "제목에 피부 타입 키워드를 넣으면 CTR이 오를 것", "가설 형식: 'OO 메시지가 OO보다 CTR(또는 전환율)이 높을 것'"),
    ]
    for c in creatives:
        r = s.line([("A", "A", c[0], "label_c"), ("B", "B", c[1], "input"), ("C", "C", c[2], "input"),
                    ("D", "E", c[3], "input"), ("F", "F", c[4], "input"), ("G", "H", c[5], "input")],
                   note=c[6], minimum=52)
        dv_ty.add(f"B{r}")
    s.gap()

    # ── 7. 일정 ───────────────────────────────────────────
    s.section("7. 진행 일정", "세팅·소재 제작 기간과 중간 점검일을 꼭 넣음.")
    period_row = s.row
    s.row += 1  # 전체 기간 행은 아래 표를 만든 뒤 수식으로 채움
    s.header([("A", "A", "단계"), ("B", "B", "시작일"), ("C", "C", "종료일"), ("D", "E", "주요 작업"),
              ("F", "F", "산출물"), ("G", "H", "담당")])
    schedule = [
        ("준비(세팅·제작)", date(2026, 12, 14), date(2026, 12, 16),
         "픽셀·GA4·UTM 세팅, 소재 3종과 랜딩 A/B 제작, 광고에 쓸 방(지성·쿠션방 등) 개설 후 얼리 크루가 첫 후기 채우기",
         "세팅 체크리스트, 소재 파일, 기본 방 목록", "마케팅·디자인·운영",
         "픽셀·GA4·UTM: 광고에서 들어온 사람을 추적하는 표식. 빈 방에 들어오면 바로 나가므로 첫 대화를 미리 채움"),
        ("1차 집행", date(2026, 12, 17), date(2026, 12, 23), "3개 채널 동시 집행, 소재 A/B 테스트",
         "일일 성과 기록", "마케팅", None),
        ("중간 점검", date(2026, 12, 24), date(2026, 12, 24), "A/B 판정, 채널 예산 재배분", "중간 리포트",
         "PM·마케팅", "A/B 결과 판정, 예산 재배분"),
        ("2차 집행", date(2026, 12, 25), date(2026, 12, 31), "효과 좋은 소재 위주로 집행, 연말 '올해의 실패템·성공템' 방 이벤트 연계",
         "개선 랜딩", "마케팅·개발", "연말 결산 시즌을 방 후기 이벤트로 활용"),
        ("결과 분석", date(2027, 1, 1), date(2027, 1, 3), "결과 분석, 개선 할 일 목록 작성", "결과 리포트", "PM",
         "10번 결과표 작성"),
    ]
    sch_first = s.row
    for p in schedule:
        s.line([("A", "A", p[0], "label_c"), ("B", "B", p[1], "num_in", FMT_DATE),
                ("C", "C", p[2], "num_in", FMT_DATE), ("D", "E", p[3], "input"), ("F", "F", p[4], "input"),
                ("G", "H", p[5], "input")], note=p[6], minimum=32)
    sch_last = s.row - 1
    keep = s.row
    s.row = period_row
    s.line([("A", "A", "전체 기간", "label"),
            ("B", "B", f"=MIN(B{sch_first}:B{sch_last})", "num_auto", FMT_DATE),
            ("C", "C", f"=MAX(C{sch_first}:C{sch_last})", "num_auto", FMT_DATE),
            ("D", "D", "총 일수", "label"),
            ("E", "E", f"=C{period_row}-B{period_row}+1", "num_auto", '0"일"')],
           note="아래 표의 시작·종료일로 자동 계산")
    s.row = keep
    s.gap()

    # ── 8. 예산 ───────────────────────────────────────────
    s.section("8. 진행 예산(예상 성과)",
              "예산 ÷ 예상 CPC = 예상 클릭, 예상 클릭 × 예상 전환율 = 예상 전환. 이 숫자가 3번 목표의 근거가 됨.")
    budget_row = s.row
    budget_list = [150000, 100000, 50000]
    cpc_list = [400, 600, 300]
    cvr_list = [0.10, 0.16, 0.06]
    b_first = budget_row + 2
    b_last = b_first + len(budget_list) - 1
    s.line([("A", "A", "가용 총예산(원)", "label"), ("B", "B", 300000, "num_in", FMT_WON),
            ("C", "C", "배분 후 잔여", "label"),
            ("D", "D", f"=B{budget_row}-SUM(B{b_first}:B{b_last})", "num_auto", FMT_WON)],
           note="잔여가 마이너스면 채널 예산을 줄임")
    s.header([("A", "A", "채널"), ("B", "B", "예산(원)"), ("C", "C", "예상 CPC(원)"), ("D", "D", "예상 클릭"),
              ("E", "E", "예상 전환율"), ("F", "F", "예상 전환"), ("G", "G", "예상 CPA(원)"), ("H", "H", "예산 비중")],
             note="CPC: 클릭 1번당 광고비 / 전환: 회원가입")
    notes8 = ["채널명은 5번 표에서 자동 연결", "예상 CPC는 매체 키워드 도구나 업계 평균을 참고", None]
    for i, (bud, cpc, cvr) in enumerate(zip(budget_list, cpc_list, cvr_list)):
        r = s.row
        s.line([("A", "A", f"=A{ch_rows[i]}", "auto_text"), ("B", "B", bud, "num_in", FMT_WON),
                ("C", "C", cpc, "num_in", FMT_WON), ("D", "D", f"=IFERROR(B{r}/C{r},0)", "num_auto", FMT_WON),
                ("E", "E", cvr, "num_in", FMT_PCT1), ("F", "F", f"=D{r}*E{r}", "num_auto", FMT_WON),
                ("G", "G", f"=IFERROR(B{r}/F{r},0)", "num_auto", FMT_WON),
                ("H", "H", f"=IFERROR(B{r}/$B${budget_row},0)", "num_auto", FMT_PCT1)],
               note=notes8[i], minimum=30)
    r = s.row
    s.line([("A", "A", "합계", "auto_label"), ("B", "B", f"=SUM(B{b_first}:B{b_last})", "num_total", FMT_WON),
            ("C", "C", f"=IFERROR(B{r}/D{r},0)", "num_total", FMT_WON),
            ("D", "D", f"=SUM(D{b_first}:D{b_last})", "num_total", FMT_WON),
            ("E", "E", f"=IFERROR(F{r}/D{r},0)", "num_total", FMT_PCT1),
            ("F", "F", f"=SUM(F{b_first}:F{b_last})", "num_total", FMT_WON),
            ("G", "G", f"=IFERROR(B{r}/F{r},0)", "num_total", FMT_WON),
            ("H", "H", f"=SUM(H{b_first}:H{b_last})", "num_total", FMT_PCT1)],
           note="합계 행의 CPC·전환율·CPA는 채널 전체 평균", minimum=28)
    ws.cell(row=s.row, column=1,
            value="※ 예상 CPC·전환율은 설명을 위한 가정값임. 실제 집행 전에는 네이버 키워드 도구 등 매체 도구나 "
                  "1차 집행 데이터로 보정함.").font = F_NOTE
    s.row += 1
    s.gap()

    # ── 9. 고려 사항 ───────────────────────────────────────
    s.section("9. 고려 사항(집행 전 점검)", "광고 심사 반려와 법적 문제를 막기 위한 점검표")
    s.header([("A", "A", "점검 항목"), ("B", "G", "확인 내용"), ("H", "H", "확인 ▼")])
    checks = [
        ("과장·허위 표현", "'100% 진짜 후기', '최고' 같은 표현을 빼고 '같은 피부 타입 후기 모아 보기'처럼 확인 가능한 표현만 사용",
         "O", "'최고', '1위', '100%' 등 근거 없는 최상급·단정 표현이 없는지"),
        ("광고·협찬 표기", "광고에 인플루언서는 쓰지 않음. 방 안에서 협찬 받은 후기는 '협찬' 표시를 의무화하고 공지",
         "O", "협찬 콘텐츠에 '광고'·'협찬' 표기가 있는지. 커뮤니티 신뢰의 핵심"),
        ("방 링크 관리", "방에서 주고받는 제품 링크 중 수수료를 받는 링크는 '광고' 표시, 같은 링크를 반복해 올리는 홍보 계정은 "
                     "신고·제한 규칙을 마련하고 공지",
         "O", "추천·보증 광고 기준(공정거래위원회). 홍보 링크가 섞이면 '실패 줄이기'라는 가치가 무너짐"),
        ("화장품 효능 표현", "후기를 인용한 광고에 '여드름 치료', '미백 보장'처럼 의약품으로 오해할 수 있는 표현 금지",
         "O", "화장품법상 표시·광고 기준을 지켰는지"),
        ("개인정보 수집", "카카오 간편가입 시 수집 항목(닉네임·이메일)과 이용 목적, 동의 문구 표시. 피부 고민은 선택 입력",
         "O", "가입 폼에 수집 항목과 이용 목적, 동의 문구가 있는지"),
        ("매체 광고 정책", "메타 광고 정책, 네이버 검색광고 등록 기준, 유튜브 광고 정책 확인 후 심사 통과",
         "O", "각 매체의 금지 표현·이미지 속 글자 등 정책을 확인했는지"),
        ("전환 추적 세팅", "메타 픽셀, GA4 가입·방 입장·링크 클릭 이벤트, 채널별 UTM 테스트 전환 확인",
         "O", "픽셀·GA4 이벤트·UTM이 정상으로 쌓이는지 테스트했는지"),
    ]
    for c in checks:
        r = s.line([("A", "A", c[0], "label_c"), ("B", "G", c[1], "input"), ("H", "H", c[2], "input_c")],
                   note=c[3], minimum=30)
        dv_ck.add(f"H{r}")
    s.gap()

    # ── 10. 결과 ──────────────────────────────────────────
    s.section("10. 집행 결과 및 개선(집행 후 작성)",
              "광고 관리자·GA4의 숫자를 옮겨 적으면 CTR·CVR·CPA가 계산됨. 8번 예상치와 비교함.")
    s.header([("A", "A", "채널"), ("B", "B", "노출"), ("C", "C", "클릭"), ("D", "D", "비용(원)"), ("E", "E", "전환"),
              ("F", "F", "CTR"), ("G", "G", "CVR"), ("H", "H", "CPA(원)")])
    results = [(52000, 590, 148600, 44), (6800, 150, 99000, 27), (30000, 120, 49500, 4)]
    notes10 = ["CTR = 클릭 ÷ 노출", "CVR(전환율) = 전환 ÷ 클릭", "CPA = 비용 ÷ 전환"]
    r_first = s.row
    for i, (imp, clk, cost, conv) in enumerate(results):
        r = s.row
        s.line([("A", "A", f"=A{ch_rows[i]}", "auto_text"), ("B", "B", imp, "num_in", FMT_WON),
                ("C", "C", clk, "num_in", FMT_WON), ("D", "D", cost, "num_in", FMT_WON),
                ("E", "E", conv, "num_in", FMT_WON),
                ("F", "F", f"=IFERROR(C{r}/B{r},0)", "num_auto", FMT_PCT2),
                ("G", "G", f"=IFERROR(E{r}/C{r},0)", "num_auto", FMT_PCT1),
                ("H", "H", f"=IFERROR(D{r}/E{r},0)", "num_auto", FMT_WON)], note=notes10[i], minimum=30)
    r_last = s.row - 1
    r = s.row
    s.line([("A", "A", "합계", "auto_label")]
           + [(c, c, f"=SUM({c}{r_first}:{c}{r_last})", "num_total", FMT_WON) for c in "BCDE"]
           + [("F", "F", f"=IFERROR(C{r}/B{r},0)", "num_total", FMT_PCT2),
              ("G", "G", f"=IFERROR(E{r}/C{r},0)", "num_total", FMT_PCT1),
              ("H", "H", f"=IFERROR(D{r}/E{r},0)", "num_total", FMT_WON)], minimum=28)
    s.line([("A", "A", "목표 대비 결과", "label"),
            ("B", "H", "가입 75명으로 예상 전환(약 74명)보다 조금 많았고, 전체 CPA도 목표(4,500원 이하)를 달성. "
                       "메타 CTR은 목표 1.2%에 못 미침. 7일 방 참여율·재방문율은 2차 집행 후 측정 예정", "input")],
           note="3번 목표치, 8번 예상치와 비교해 달성·미달 지표를 적음", minimum=34)
    s.line([("A", "A", "인사이트", "label"),
            ("B", "H", "메타는 클릭은 가장 많지만 가입 전환율이 낮음 → 광고는 '지성·쿠션방'인데 랜딩 첫 화면이 "
                       "전체 방 목록이라 내 방을 못 찾고 나간 것으로 추정.\n"
                       "네이버는 전환율이 가장 높음 → 사기 직전 검색하는 고객이라 '실패하기 싫은' 필요가 분명함.\n"
                       "유튜브는 CPA가 가장 높음 → 영상 시청 중이라 방으로 넘어오지 않음. 이번 타겟에는 맞지 않음.", "input")],
           note="잘된 점과 안된 점, 그리고 '왜'에 대한 해석. 고객여정(4번) 중 어느 단계 문제인지", minimum=60)
    s.line([("A", "A", "다음 실험·개선 액션", "label"),
            ("B", "H", "① 유튜브 예산을 네이버 검색광고로 옮기기\n"
                       "② 메타 랜딩 첫 화면을 광고와 같은 방(지성·쿠션방)으로 바로 여는 A/B 테스트\n"
                       "③ 방에서 받은 링크로 산 사람에게 2주 뒤 '잘 맞았나요?' 설문을 보내 구매 실패가 줄었는지 측정",
             "input")],
           note="다음 집행에서 바꿀 것 한 가지씩. 광고·랜딩·제품 중 무엇을 고칠지", minimum=52)

    # ── 인쇄 설정 ─────────────────────────────────────────
    last = s.row - 1
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_area = f"A1:I{last}"
    ws.freeze_panes = "A3"

    output = Path(__file__).parent / "마케팅1Pager_코덕라운지.xlsx"
    wb.save(str(output))
    print(f"[OK] saved: {output} ({output.stat().st_size:,} bytes), rows={last}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(build())
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
