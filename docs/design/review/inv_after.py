# 가디언 inv.py(scratchpad) 복사본을 보완 규칙별로 다시 돌리는 시험 (아키, 2026-12-11)
# 원본 탐색 알고리즘(후보 축소 · 안전 금액 · 기하 평균 추정 · ±10% 판정)은 그대로 두고,
# "친구가 볼 수 있는 모인 % 관측 횟수(probes)"만 규칙에 따라 바꿈.
#
# 공격 모형(12.4.4): 친구 1명, 요약 조회 무제한(저장소 초기화로 토큰 없는 요약도 가능), 신고 1건 + 수정 3회
#  before : 현행 ADR-017. 요약 b0 + 신고 응답 + 수정 응답 3회 = 관측 4회
#  opt1   : 가디언 권장 ①(본인 신고 뺀 합계)만. 신고 · 수정 응답은 b0 그대로지만
#           저장소를 지운 토큰 없는 요약은 본인을 알 수 없어 현재 합계를 보임 → 신고 · 수정 뒤마다 요약 → 관측 4회
#  opt2   : 가디언 ② 요약 하루 1회 갱신 + 신고 · 수정 응답에서 % 제거. 다른 친구 신고가 없으면
#           하루 간격으로 4회 관측(느려질 뿐) → 관측 4회
#  adopt  : ① + "처음 신고 금액" 기준(수정은 친구용 %에 반영 안 함). 토큰 없는 요약도 처음 금액 a1만 반영
#           → 수정 3회는 아무 관측도 주지 않음 → 관측 1회(신고 직후 토큰 없는 요약)
#  remove : ③ 친구용 % 제거 → 관측 0회(눈감고 찍기 기준선)
import random, math, sys

def bucket(S, a, T):
    p = (S + a) / T
    return None if p >= 1 else int(p * 10)

Ts = list(range(200000, 1000001, 5000)); ss = [i / 200 for i in range(0, 200)]

def run(T, s, probes):
    b0 = int(s * 10); S = s * T
    cand = [(t, x) for t in Ts for x in ss if int(x * 10) == b0]
    for step in range(probes):
        best = None
        for a in range(1000, 1000001, 4000):
            outs = {}; safe = True
            for t, x in cand:
                b = bucket(x * t, a, t)
                if b is None: safe = False; break
                outs.setdefault(b, []).append(t)
            if not safe: break
            score = sum(len(v) / len(cand) * math.log(max(v) / min(v) + 1e-9) for v in outs.values())
            if best is None or score < best[0]: best = (score, a)
        a = best[1]; b = bucket(S, a, T)
        if b is None: return 'closed', None
        cand = [(t, x) for t, x in cand if bucket(x * t, a, t) == b]
    lo = min(c[0] for c in cand); hi = max(c[0] for c in cand); est = math.sqrt(lo * hi)
    hit = abs(est - T) / T <= 0.10           # 가디언 판정(점 추정 ±10%)
    sure = hit and hi / lo <= 1.1 / 0.9       # 강한 판정: 남은 후보 범위 전체가 ±10% 폭 안(공격자가 '안다'고 확신)
    return hit, sure

RULES = {'before': 4, 'opt1': 4, 'opt2': 4, 'adopt': 1, 'remove': 0}
random.seed(1)
cases = [(random.randrange(200000, 1000001, 10000), random.uniform(0, 0.9)) for _ in range(40)]
for name, probes in RULES.items():
    res = [run(T, s, probes) for T, s in cases]
    hit = sum(1 for r in res if r[0] is True); sure = sum(1 for r in res if r[1] is True)
    closed = sum(1 for r in res if r[0] == 'closed')
    print(f"{name:7s} probes={probes} hit(±10%)={hit}/40 sure(range<=±10%)={sure}/40 closed={closed}")

# ---- 추가 변형: 관측 1회에 남는 정보를 더 줄이는 안 ----
def run_cap(T, s, cap, step=10):
    # adopt + 친구용 % 계산 때 신고 1건의 반영액을 cap 이하로 자름(공격자도 cap을 앎 = 공개 추천 금액 최대값)
    W = 100 // step
    def bk(S, a, t):
        p = (S + a) / t
        return None if p >= 1 else int(p * W)
    b0 = int(s * W); S = s * T
    cand = [(t, x) for t in Ts for x in ss if int(x * W) == b0]
    best = None
    for a in range(1000, cap + 1, 4000):
        outs = {}; safe = True
        for t, x in cand:
            b = bk(x * t, a, t)
            if b is None: safe = False; break
            outs.setdefault(b, []).append(t)
        if not safe: break
        score = sum(len(v) / len(cand) * math.log(max(v) / min(v) + 1e-9) for v in outs.values())
        if best is None or score < best[0]: best = (score, a)
    if best is not None:
        a = best[1]; b = bk(S, a, T)
        if b is None: return 'closed', None
        cand = [(t, x) for t, x in cand if bk(x * t, a, t) == b]
    lo = min(c[0] for c in cand); hi = max(c[0] for c in cand); est = math.sqrt(lo * hi)
    hit = abs(est - T) / T <= 0.10
    return hit, hit and hi / lo <= 1.1 / 0.9

random.seed(2)
ns = [random.randint(2, 10) for _ in cases]   # 예상 인원(시험용 가정 2 ~ 10명)
def rec_max(T, n):
    return max(10000, int(round(T / n / 10000.0)) * 10000)
for label, fn in [
    ('adopt+cap(추천최대)', lambda T, s, n: run_cap(T, s, rec_max(T, n))),
    ('adopt+cap(10만)', lambda T, s, n: run_cap(T, s, 100000)),
    ('adopt step20', lambda T, s, n: run_cap(T, s, 1000000, step=20)),
]:
    res = [fn(T, s, n) for (T, s), n in zip(cases, ns)]
    hit = sum(1 for r in res if r[0] is True); sure = sum(1 for r in res if r[1] is True)
    print(f"{label:20s} hit(+-10%)={hit}/40 sure={sure}/40 closed={sum(1 for r in res if r[0]=='closed')}")

# ---- 강건성 확인: 펀딩 200건(다른 씨앗), 같은 판정 ----
if '--robust' in sys.argv:
    random.seed(7)
    big = [(random.randrange(200000, 1000001, 10000), random.uniform(0, 0.9)) for _ in range(200)]
    bns = [random.randint(2, 10) for _ in big]
    for label, fn in [
        ('remove(기준선)', lambda T, s, n: run(T, s, 0)),
        ('adopt', lambda T, s, n: run(T, s, 1)),
        ('adopt step20', lambda T, s, n: run_cap(T, s, 1000000, step=20)),
        ('adopt step20+cap', lambda T, s, n: run_cap(T, s, rec_max(T, n), step=20)),
    ]:
        res = [fn(T, s, n) for (T, s), n in zip(big, bns)]
        hit = sum(1 for r in res if r[0] is True); sure = sum(1 for r in res if r[1] is True)
        print(f"[200] {label:18s} hit={hit}/200 sure={sure}/200")
