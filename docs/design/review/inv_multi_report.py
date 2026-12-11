# 우회 시도: 같은 친구가 저장소를 지우고 새 신고 ID로 신고를 k건 냄(처음 금액이 누적 반영), 20 단위, 토큰 없는 요약으로 매번 관측
import random, math
Ts = list(range(200000, 1000001, 5000)); ss = [i / 200 for i in range(0, 200)]
W = 5
def bk(S, t): p = S / t; return None if p >= 1 else int(p * W)
def run(T, s, k):
    S = s * T; A = 0
    cand = [(t, x) for t in Ts for x in ss if int(x * W) == int(s * W)]
    for _ in range(k):
        best = None
        for a in range(1000, 1000001, 4000):
            outs = {}; safe = True
            for t, x in cand:
                b = bk(x * t + A + a, t)
                if b is None: safe = False; break
                outs.setdefault(b, []).append(t)
            if not safe: break
            sc = sum(len(v) / len(cand) * math.log(max(v) / min(v) + 1e-9) for v in outs.values())
            if best is None or sc < best[0]: best = (sc, a)
        if best is None: break
        a = best[1]; b = bk(S + A + a, T)
        if b is None: return 'closed', None, k
        cand = [(t, x) for t, x in cand if bk(x * t + A + a, t) == b]; A += a
    lo = min(c[0] for c in cand); hi = max(c[0] for c in cand); est = math.sqrt(lo * hi)
    hit = abs(est - T) / T <= 0.10
    return hit, hit and hi / lo <= 1.1 / 0.9, A
random.seed(1)
cases = [(random.randrange(200000, 1000001, 10000), random.uniform(0, 0.9)) for _ in range(40)]
for k in (1, 2, 3, 5):
    res = [run(T, s, k) for T, s in cases]
    print(f"reports={k} hit={sum(1 for r in res if r[0] is True)}/40 sure={sum(1 for r in res if r[1] is True)}/40 "
          f"closed={sum(1 for r in res if r[0]=='closed')} avg_own_total={int(sum(r[2] for r in res)/40)}")
