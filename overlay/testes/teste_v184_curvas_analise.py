# -*- coding: utf-8 -*-
"""1.8.4: analise da curva na janela de velocidade nas curvas: tempo no trecho da curva (soma de distancia / velocidade medida),
diferenca no apice e traco de velocidade contra a passagem MAIS RAPIDA de cada curva nas voltas validas anteriores."""
import math, os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI))
import ov_curvas as cv
ok, falhas = 0, []
def confere(c, m):
    global ok
    if c: ok += 1
    else: falhas.append(m); print("FALHA", m)

# tempo no trecho
confere(abs(cv.tempo_no_trecho([180.0] * 100, 4000.0) - 400.0 / 50.0) < 1e-9, "180 km/h por 400 m = 8 s")
confere(cv.tempo_no_trecho([100.0, None], 4000.0) is None and cv.tempo_no_trecho([100.0, 2.0], 4000.0) is None and cv.tempo_no_trecho([], 4000.0) is None, "sem velocidade valida: sem tempo")
confere(cv.traco_preenchido([100.0, None, 120.0, 120.0, 120.0], 0, 4) == [100.0, 110.0, 120.0, 120.0, 120.0], "lacuna curta interpolada")
confere(cv.traco_preenchido([None, 100.0, 120.0], 0, 2) is None and cv.traco_preenchido([100.0] + [None] * 5 + [120.0], 0, 6) is None, "ponta ou lacuna grande: sem traco")
confere(len(cv.reamostrar(list(range(201)))) == cv.PONTOS_TRACO and cv.reamostrar([1.0, 3.0], 3) == [1.0, 2.0, 3.0], "reamostragem")

CENTROS = (180, 520, 820)
def perfil(fundos=(80.0, 110.0, 70.0), saida=1.0):
    v = []
    for b in range(1000):
        x = 240.0
        for c, f in zip(CENTROS, fundos):
            d = abs(b - c)
            if d < 60:
                x = min(x, f + (240.0 - f) * (d / 60.0) ** (1.6 if b < c else 1.6 * saida))
        v.append(x)
    return v
def volta(an, vel, falha=()):
    for b in range(1000):
        if b in falha:
            continue
        an.atualizar((b + 0.5) / 1000.0, vel[b], 0.0, True, 4000.0)
    return an
an = cv.AnalisadorCurvas()
volta(an, perfil()); volta(an, perfil())                       # 1a volta: mapa; a 1a volta fecha ao cruzar a linha na 2a
r = an.resumo()
confere(r["estado"] == "ok" and r["n"] == 3, f"3 curvas mapeadas ({r['n']})")
confere(all(x is not None for x in an.ref_curva), "passagem de referencia gravada para cada curva")
volta(an, perfil())                                            # 2a volta igual: dt ~ 0
an.atualizar(0.0005, 240.0, 0.0, True, 4000.0)
a = an.resumo()["analise"]
confere(a is not None and abs(a["dt"]) < 0.01 and abs(a["dif_apice"]) < 0.5, f"passagem igual a referencia: dt ~ 0 ({a and a['dt']})")
confere(len(a["atual"]) == cv.PONTOS_TRACO and len(a["ref"]) == cv.PONTOS_TRACO, "traco com 48 pontos (sua e referencia)")
lenta = perfil(fundos=(80.0, 100.0, 70.0), saida=0.7)
for b in range(1000):
    an.atualizar((b + 0.5) / 1000.0, lenta[b], 0.0, True, 4000.0)
    if b == 600:
        a2 = an.resumo()["analise"]
confere(a2 is not None and a2["n"] == 2 and a2["dt"] > 0.05 and a2["dif_apice"] < -9.0, f"C2 mais lenta: dt positivo e apice -10 km/h ({a2})")
esperado = cv.tempo_no_trecho(lenta[an.curvas[1]["ini"]:an.curvas[1]["fim"] + 1], 4000.0) - an.ref_curva[1]["t"]
confere(abs(a2["dt"] - round(esperado, 3)) < 1e-6, "dt = tempo da passagem - tempo da referencia, no mesmo trecho")
an.atualizar(0.0005, 240.0, 0.0, True, 4000.0)                  # fecha a volta lenta (valida): a referencia continua sendo a mais rapida
confere(an.ref_curva[1]["t"] < cv.tempo_no_trecho(lenta[an.curvas[1]["ini"]:an.curvas[1]["fim"] + 1], 4000.0), "volta mais lenta nao troca a referencia")
rapida = perfil(fundos=(80.0, 125.0, 70.0))
for b in range(1, 1000):
    an.atualizar((b + 0.5) / 1000.0, rapida[b], 0.0, True, 4000.0)
    if b == 600:
        a3 = an.resumo()["analise"]
confere(a3["dt"] < -0.05 and a3["dif_apice"] > 9.0, f"C2 mais rapida: dt negativo ({a3['dt']})")
an.atualizar(0.0005, 240.0, 0.0, True, 4000.0)
confere(abs(an.ref_curva[1]["t"] - cv.tempo_no_trecho(rapida[an.curvas[1]["ini"]:an.curvas[1]["fim"] + 1], 4000.0)) < 1e-9, "passagem mais rapida vira a nova referencia")
# amostras faltando na curva: sem analise (nada inventado)
c2 = an.curvas[1]
buraco = set(range(c2["ini"] + 5, c2["ini"] + 5 + int(0.4 * (c2["fim"] - c2["ini"]))))
an.analise = None
for b in range(1, 1000):
    if b in buraco: continue
    an.atualizar((b + 0.5) / 1000.0, rapida[b], 0.0, True, 4000.0)
    if b == 600:
        a4 = an.resumo()["analise"]
confere(a4 is not None and a4["n"] == 2 and not a4.get("atual") and a4.get("dt") is None and a4.get("motivo") == "amostras",
        "curva com 40 % sem amostras: analise DESTA curva indisponivel (build be: antes aceitava a analise da curva anterior)")

# janela: desenha com e sem analise, item desligavel
import overlay_iracing as o
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([]); o.salvar_config = lambda c_: None
cfg = o.carregar_config(); cfg["travado"] = True
J = o.JanelaCurvas
j = J(dict(cfg)); j.atualizar({"conectado": True, "curvas": J._exemplo()}); app.processEvents()
confere(j.tamanho() == (360, 362) and not j.grab().toImage().isNull(), "janela com a analise: 360 x 362")
sem = dict(J._exemplo(), analise=None)
j.atualizar({"conectado": True, "curvas": sem}); app.processEvents()
confere(not j.grab().toImage().isNull(), "sem analise: mensagem de espera, sem erro")
c3 = dict(cfg); c3["elementos_curvas"] = {"analise": False}
j2 = J(c3)
confere(j2.tamanho() == (360, 252), "analise desligada: janela volta a 360 x 252")
d = o.Telemetria._demo_curvas(12.0)
confere(d["analise"] and len(d["analise"]["atual"]) == 48, "demonstracao inclui a analise")
print("\n%d ok, %d falha(s)" % (ok, len(falhas)))
sys.exit(1 if falhas else 0)
