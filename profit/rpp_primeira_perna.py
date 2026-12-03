"""Primeira perna (800 pts a partir da abertura, volta de 75% ate 12:00): periodos e dia a dia."""
import csv, sys
from collections import defaultdict
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
P = Path(sys.argv[1])
def ler(nome, de=None, ate=None):
    d = defaultdict(list)
    with open(P / nome, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dia, hm = r["datetime"][:10], r["datetime"][11:16]
            if (de and dia < de) or (ate and dia > ate): continue
            d[dia].append((hm, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    return d
dias = {}
dias.update(ler("WINFUT_1min.csv", ate="2026-09-25"))
dias.update(ler("WINV26_1min.csv", de="2026-09-26", ate="2026-10-14"))
dias.update(ler("WINZ26_1min.csv", de="2026-10-15"))
for k in dias: dias[k].sort()
def v_0900(bs, fim="12:00"):
    m = [b for b in bs if "09:00" <= b[0] < fim]
    if not m or m[0][0] > "09:05": return None
    o = m[0][1]; lado = None
    for i, b in enumerate(m):
        sobe, cai = b[2] - o >= 800, o - b[3] >= 800
        if sobe and cai: return None
        if sobe or cai: lado, i0 = (1 if sobe else -1), i; break
    if lado is None: return dict(mov=False, o=o, ate=m[-1][0])
    ext = m[i0][2] if lado == 1 else m[i0][3]; t_ext = m[i0][0]; v_em = None
    for b in m[i0 + 1:]:
        alvo = ext - 0.75 * (ext - o) if lado == 1 else ext + 0.75 * (o - ext)
        if (b[3] <= alvo) if lado == 1 else (b[2] >= alvo): v_em = b[0]; break
        if lado == 1 and b[2] > ext: ext, t_ext = b[2], b[0]
        if lado == -1 and b[3] < ext: ext, t_ext = b[3], b[0]
    return dict(mov=True, o=o, lado=lado, t800=m[i0][0], ext=ext, t_ext=t_ext, tam=abs(ext - o), v_em=v_em, ate=m[-1][0])
def taxa(sel, rot):
    rs = [(d, v_0900(dias[d])) for d in sel]; rs = [(d, r) for d, r in rs if r]
    mov = [x for x in rs if x[1]["mov"]]
    v = [x for x in mov if x[1]["v_em"]]; v10 = [x for x in v if x[1]["v_em"] < "10:00"]
    print(f"{rot}: {len(rs)} pregoes | perna 800+: {len(mov)} | V ate 12:00: {len(v)} ({100*len(v)/max(1,len(mov)):.0f}%) | V antes das 10:00: {len(v10)} ({100*len(v10)/max(1,len(mov)):.0f}%)")
todos = sorted(dias)
taxa([d for d in todos if d <= "2026-09-25"], "abr-set (base do estudo)    ")
taxa([d for d in todos if "2026-09-26" <= d <= "2026-10-23"], "26/09 a 23/10               ")
taxa([d for d in todos if "2026-10-26" <= d <= "2026-11-13"], "26/10 a 13/11 (pos-eleicao) ")
taxa([d for d in todos if "2026-11-16" <= d < "2026-12-03"], "16/11 a 02/12               ")
print("\nDia a dia desde 16/11:")
for d in [x for x in todos if x >= "2026-11-16"]:
    r = v_0900(dias[d])
    if not r: print(d, "sem dado ou perna para os dois lados"); continue
    if not r["mov"]: print(f"{d} sem perna de 800 pts (ate {r['ate']})"); continue
    print(f"{d} perna {'ALTA ' if r['lado']==1 else 'BAIXA'} {r['tam']:.0f} pts, 800 as {r['t800']}, extremo {r['t_ext']} | V 75%: {r['v_em'] or 'NAO'}{'' if r['ate'] >= '11:59' else ' (dados ate ' + r['ate'] + ')'}")

print("\nV por horario em que a perna chega a 800 pts (todos os periodos, ate 02/12):")
def mm(h): return int(h[:2]) * 60 + int(h[3:])
faixas = [("ate 09:10", "09:00", "09:11"), ("09:11-09:30", "09:11", "09:31"), ("09:31-09:59", "09:31", "10:00"), ("10:00+", "10:00", "12:00")]
for per, de, ate in [("abr-set", "", "2026-09-25"), ("26/09-13/11", "2026-09-26", "2026-11-13"), ("16/11-02/12", "2026-11-16", "2026-12-02")]:
    rs = [v_0900(dias[d]) for d in todos if de <= d <= ate]
    rs = [r for r in rs if r and r["mov"]]
    partes = []
    for nome, a, z in faixas:
        s = [r for r in rs if a <= r["t800"] < z]
        v = [r for r in s if r["v_em"]]
        lent = [r for r in v if mm(r["v_em"]) - mm(r["t_ext"]) >= 5]
        partes.append(f"{nome}: V {len(v)}/{len(s)} (V com 5+ min depois do extremo: {len(lent)})")
    print(f"  {per}: " + " | ".join(partes))
