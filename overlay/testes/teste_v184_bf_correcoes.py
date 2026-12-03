# -*- coding: utf-8 -*-
"""Build bf (auditoria independente da build be): testes das correcoes.
 P2.1 Curvas: a lacuna maxima e medida em METROS reais (amostras seguidas x tamanho do trecho). Antes, `max(1, ...)` aceitava
      uma amostra ausente mesmo quando um unico trecho passava de 15 m (pistas acima de 15 km com 1000 trechos).
      Pistas de 4, 13, 16, 20 e 21 km; lacunas de uma e de varias amostras; limites de 10 %, 15 m e +-30 m mantidos.
 P2.2 Coach: payload incompleto ou invalido nao derruba o desenho (excecao no paintEvent encerra o processo no PySide 6.12).
      `proxima` vazio, campos ausentes, numeros nulos/invalidos/NaN/infinitos, plano de freada parcial, troca de referencia
      durante a corrida. Payload completo: desenho IDENTICO ao da build be (referencia congelada, tolerancia zero).
 P3   Quantidade de amostras interpoladas exposta (diagnostico do traco e campo `interpoladas` da analise), sem mudar limites.

Os desenhos com payload ruim rodam em processo filho: se o desenho levantar excecao o processo morre e o caso conta como falha
(sem derrubar o teste), e o teste continua do caso seguinte."""
import json, math, os, subprocess, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ["WOLFX_IDIOMA"] = "pt"
FILHO = "--filho" in sys.argv
INICIO = int(sys.argv[sys.argv.index("--filho") + 1]) if FILHO else 0
sys.argv = ["x", "--demo"]
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
import time as _tempo
_tempo.monotonic = lambda: 5000.0; _tempo.time = lambda: 1.7e9
from pathlib import Path
NAN, INF = float("nan"), float("inf")


# ======================================================================================================================
# Casos do Coach (usados pelo processo filho e pelo pai)
def completo(**kw):
    """Payload completo e valido do Coach (mesmo formato que a Telemetria produz)."""
    pr = {"n": 3, "dist_m": 84.0, "tempo_ate": 1.5, "fase": "adiante", "contagem": None, "marcha": 3, "vel_apice": 94.0,
          "vel_entrada": 238.0, "pico": 0.9, "total": 9, "tipo": "freada",
          "plano": {"pico_pct": 85, "trail": True, "acel_saida_pct": 60},
          "melhor_sua": {"n": 3, "texto": "C3 | Melhor passagem: -0,08 s | Freada 12 m depois da referência"}}
    pr.update(kw.pop("pr", {}))
    c = {"estado": "ok", "fonte": "propria", "pista": "Interlagos", "carro": "Porsche", "tempo_ref": 92.4, "proxima": pr,
         "delta": -0.12, "aviso": None, "voltas_gravadas": 2, "ritmo_texto": "Alvo 1:32,4 | -0,1 s",
         "stint": {"texto": "Stint 12 voltas"},
         "feedback": {"n": 2, "nota": "cedo", "gravidade": 1, "texto": "C2: freou cedo (~14 m) | apice -3 km/h"}}
    c.update(kw)
    return c

def sem(campo):
    c = completo(); c["proxima"] = dict(c["proxima"]); c["proxima"].pop(campo); return c

RUINS = [("proxima_vazio", completo(proxima={})), ("proxima_none", completo(proxima=None)),
         ("proxima_texto", completo(proxima="x")), ("proxima_numero", completo(proxima=5)), ("proxima_lista", completo(proxima=[1, 2])),
         ("proxima_so_fase", completo(proxima={"fase": "adiante"})), ("proxima_so_n", completo(proxima={"n": 4})),
         ("proxima_freando_sem_dist", completo(proxima={"fase": "freando", "n": 2}))]
RUINS += [(f"sem_{k}", sem(k)) for k in ("n", "total", "dist_m", "vel_apice", "marcha", "plano", "contagem", "melhor_sua", "tipo")]
for campo in ("dist_m", "n", "total", "vel_apice", "marcha", "contagem"):
    for nome, v in (("nulo", None), ("texto", "abc"), ("nan", NAN), ("inf", INF), ("menos_inf", -INF), ("lista", [1]), ("dict", {"a": 1})):
        RUINS.append((f"{campo}_{nome}", completo(pr={campo: v})))
for nome, pl in (("so_pico", {"pico_pct": 80}), ("so_trail", {"trail": True}), ("so_acel", {"acel_saida_pct": 55}), ("vazio", {}),
                 ("texto", "x"), ("lista", [80]), ("pico_nulo", {"pico_pct": None, "acel_saida_pct": "abc"}),
                 ("pico_nan", {"pico_pct": NAN, "acel_saida_pct": INF}), ("pico_lista", {"pico_pct": [1], "trail": [], "acel_saida_pct": {}})):
    RUINS.append((f"plano_{nome}", completo(pr={"plano": pl})))
for nome, ms in (("texto", "x"), ("texto_numero", {"texto": 5}), ("texto_nulo", {"texto": None}), ("lista", [1])):
    RUINS.append((f"melhor_sua_{nome}", completo(pr={"melhor_sua": ms})))
for nome, kw in (("delta_texto", {"delta": "abc"}), ("delta_nan", {"delta": NAN}), ("delta_inf", {"delta": INF}), ("delta_lista", {"delta": [1]}),
                 ("feedback_texto", {"feedback": "x"}), ("feedback_texto_numero", {"feedback": {"nota": "cedo", "texto": 5}}),
                 ("feedback_so_nota", {"feedback": {"nota": "boa"}}), ("feedback_nota_lista", {"feedback": {"nota": [1], "texto": "x"}}),
                 ("ritmo_numero", {"ritmo_texto": 5}), ("ritmo_lista", {"ritmo_texto": ["a"]}),
                 ("aviso_numero", {"aviso": 5}), ("aviso_lista", {"aviso": ["a"]}), ("stint_texto", {"stint": "x"}),
                 ("stint_texto_numero", {"stint": {"texto": 5}}), ("fonte_lista", {"fonte": ["x"]}), ("fonte_dict", {"fonte": {}})):
    RUINS.append((nome, completo(**kw)))
RUINS += [("coach_lista", ["x"]), ("coach_texto", "ok"), ("coach_numero", 7)]
# build bf (auditoria da bf, P3): inteiro grande demais para float (float(10**500) levanta OverflowError, nao ValueError)
GIGANTE = 10 ** 500
for campo in ("dist_m", "n", "total", "vel_apice", "marcha", "contagem"):
    RUINS.append((f"{campo}_overflow", completo(pr={campo: GIGANTE})))
RUINS += [("plano_overflow", completo(pr={"plano": {"pico_pct": GIGANTE, "trail": True, "acel_saida_pct": -GIGANTE}})),
          ("delta_overflow", completo(delta=GIGANTE)), ("delta_menos_overflow", completo(delta=-GIGANTE))]
# troca de referencia durante a corrida: a MESMA janela recebe a sequencia (propria -> importada, curvas mudando, payload parcial no meio)
TROCA = [completo(), completo(fonte="importada", pr={"n": 1, "dist_m": 210.0}), completo(fonte="importada", proxima={"n": 2}),
         {"estado": "gravando"}, completo(fonte="importada", proxima=None, delta=None, feedback=None),
         completo(fonte="propria", pr={"n": 5, "total": 12, "plano": {"pico_pct": 70}}), completo(fonte="propria", pr={"fase": "freando", "dist_m": None}),
         completo(fonte=None, proxima={}), completo()]
CASOS = [(n, [c]) for n, c in RUINS] + [("troca_de_referencia", TROCA)]


if FILHO:                                   # ----------------------------------------------- processo filho: so desenha
    import overlay_iracing as o
    from PySide6.QtWidgets import QApplication
    S = Path(tempfile.mkdtemp()); o.ARQ_LOG = S / "l.txt"; o.ARQ_CONFIG = S / "c.json"
    app = QApplication.instance() or QApplication([]); o.salvar_config = lambda c_: None
    o.registrar_aviso = lambda t: print("AVISO", json.dumps(str(t)), flush=True)
    cfg = o.carregar_config(); cfg["travado"] = True
    for nome, seq in CASOS[INICIO:]:
        print("INICIO", nome, flush=True)
        j = o.JanelaCoach(dict(cfg))
        vazias = 0
        for c in seq:
            j.atualizar({"conectado": True, "coach": c}); app.processEvents()
            im = j.grab().toImage()
            vazias += im.isNull()
        print("VIVO", nome, vazias, flush=True)
        j.close(); j.deleteLater()
    sys.exit(0)


# ======================================================================================================================
import numpy as np
import ov_curvas as cv
import overlay_iracing as o
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
import _ref_au as RF

S = Path(tempfile.mkdtemp()); o.ARQ_LOG = S / "l.txt"; o.ARQ_CONFIG = S / "c.json"
app = QApplication.instance() or QApplication([]); o.salvar_config = lambda c_: None
ok, falhas = 0, []
def confere(c, m):
    global ok
    if c: ok += 1; print("OK   ", m)
    else: falhas.append(m); print("FALHA", m)
def _api(obj, nome):                      # funcao nova da build bf (na build be nao existe: conta como falha, sem derrubar o teste)
    return getattr(obj, nome, None) or (lambda *a, **k: "<ausente>")

# ======================================================================================================================
print("\n== P2.1: lacuna medida em metros (1000 trechos por volta)")
CURVA = {"ini": 100, "fim": 200, "centro": 150}           # 101 trechos; apice = trecho 150
def vmin_com(faltando):
    v = [100.0 + abs(i - 150) * 0.5 for i in range(cv.BINS)]
    for i in faltando:
        v[i] = None
    return v
def aceita(km, faltando):
    traco, _est = cv.traco_confiavel(vmin_com(faltando), CURVA, km * 1000.0)
    return traco is not None

confere((cv.COBERTURA_FALTA_MAX, cv.LACUNA_MAX_M, cv.APICE_MEDIDO_M) == (0.10, 15.0, 30.0), "limites mantidos: 10 %, 15 m seguidos, +-30 m do apice")
# uma amostra ausente (lacuna = 1 trecho = comprimento / 1000)
for km, esperado in ((4, True), (13, True), (16, False), (20, False), (21, False)):
    confere(aceita(km, [110]) is esperado,
            f"{km} km (trecho de {km} m): UMA amostra ausente = lacuna de {km} m -> {'aceita' if esperado else 'recusada (> 15 m)'}")
# varias amostras seguidas
for km, n, esperado in ((4, 2, True), (4, 3, True), (4, 4, False), (4, 6, False), (13, 2, False), (16, 2, False), (20, 3, False), (21, 2, False)):
    confere(aceita(km, list(range(110, 110 + n))) is esperado,
            f"{km} km: {n} amostras seguidas = {n * km} m -> {'aceita' if esperado else 'recusada'}")
# varias amostras isoladas (cada lacuna sozinha e curta)
confere(aceita(4, [105, 110, 115, 120, 125]), "4 km: 5 amostras isoladas (4 m cada, 5 % da curva) -> aceita")
confere(aceita(13, [105, 110, 115, 120]), "13 km: 4 amostras isoladas (13 m cada) -> aceita")
for km in (16, 20, 21):
    confere(not aceita(km, [105, 120]), f"{km} km: 2 amostras isoladas (cada uma > 15 m) -> recusada")
# lacuna exatamente no limite (15 m)
confere(aceita(5, [110, 111, 112]) and not aceita(5, [110, 111, 112, 113]), "5 km: 3 x 5 m = 15 m aceita; 4 x 5 m = 20 m recusada (limite inclusivo)")
confere(aceita(15, [110]) and not aceita(15, [110, 111]), "15 km: 1 x 15 m aceita; 2 x 15 m recusada")
# cobertura e apice continuam valendo
confere(not aceita(4, list(range(103, 200, 9))), "4 km: 11 amostras isoladas (> 10 %) -> recusada pela cobertura")
confere(not aceita(4, [150]) and not aceita(4, [143]) and aceita(4, [141]), "4 km: ausente a <= 30 m do apice -> recusada; a 36 m -> aceita")
confere(not aceita(21, [149]) and not aceita(21, [151]), "21 km: ausente ao lado do apice -> recusada")
confere(aceita(20, []) and aceita(21, []), "20 e 21 km sem lacuna: aceita (nada muda para dado completo)")
# comprimento invalido continua usando 4 km
confere(aceita(0, [110]) is True and cv.traco_confiavel(vmin_com([110]), CURVA, NAN)[0] is not None, "comprimento invalido: assume 4 km (como antes)")

# analisador real: pista de 20 km, uma amostra perdida longe do apice
print("\n== P2.1: analisador real (pista longa)")
CENTROS = (180, 520, 820)
def perfil(fundos=(80.0, 110.0, 70.0)):
    v = []
    for b in range(cv.BINS):
        x = 240.0
        for c, f in zip(CENTROS, fundos):
            d = abs(b - c)
            if d < 60:
                x = min(x, f + (240.0 - f) * (d / 60.0) ** 1.6)
        v.append(x)
    return v
def analise_com_lacuna(comprimento, faltando):
    an = cv.AnalisadorCurvas()
    for _ in range(3):
        for b in range(cv.BINS):
            an.atualizar((b + 0.5) / cv.BINS, perfil()[b], 0.0, True, comprimento)
    c2 = an.curvas[1]
    alvo = {c2["ini"] + k for k in faltando}
    vel = perfil()
    for b in range(cv.BINS):
        if b in alvo:
            continue
        an.atualizar((b + 0.5) / cv.BINS, vel[b], 0.0, True, comprimento)
        if b == c2["fim"] + 20:
            return an.resumo()["analise"], c2
for km in (4, 13):
    a, _c = analise_com_lacuna(km * 1000.0, [6])
    confere(isinstance(a, dict) and a.get("n") == 2 and a.get("dt") is not None and a.get("estimado") is True,
            f"{km} km, 1 amostra perdida: analise disponivel e marcada como estimada ({a and {k: a.get(k) for k in ('n', 'dt', 'estimado', 'motivo')}})")
    confere(isinstance(a, dict) and (a.get("interpoladas") or {}).get("atual") == 1,
            f"P3: {km} km: analise informa 1 amostra interpolada ({a and a.get('interpoladas')})")
for km in (16, 20, 21):
    a, _c = analise_com_lacuna(km * 1000.0, [6])
    confere(isinstance(a, dict) and a.get("n") == 2 and a.get("motivo") == "amostras" and a.get("dt") is None and not a.get("atual"),
            f"{km} km, 1 amostra perdida (lacuna > 15 m): analise indisponivel, nada estimado ({a and {k: a.get(k) for k in ('n', 'dt', 'motivo')}})")
a, _c = analise_com_lacuna(20000.0, [])
confere(isinstance(a, dict) and a.get("dt") is not None and a.get("estimado") is False and (a.get("interpoladas") or {}).get("atual") == 0,
        "20 km sem lacuna: analise medida (nao estimada), 0 interpoladas")

print("\n== P3: diagnostico do traco (amostras interpoladas e maior lacuna)")
diag = _api(cv, "avaliar_traco")
d = diag(vmin_com([110, 111, 120]), CURVA, 4000.0)
confere(isinstance(d, dict) and d.get("faltam") == 3 and abs(d.get("maior_lacuna_m", -1) - 8.0) < 1e-9 and d.get("motivo") is None
        and abs(d.get("dx_m", 0) - 4.0) < 1e-9, f"4 km, lacunas de 2 e 1: 3 interpoladas, maior lacuna 8 m, confiavel ({d})")
d = diag(vmin_com([110]), CURVA, 20000.0)
confere(isinstance(d, dict) and d.get("motivo") == "lacuna" and abs(d.get("maior_lacuna_m", -1) - 20.0) < 1e-9, f"20 km, 1 ausente: motivo 'lacuna', 20 m ({d})")
d = diag(vmin_com(list(range(103, 200, 9))), CURVA, 4000.0)
confere(isinstance(d, dict) and d.get("motivo") == "cobertura", f"cobertura < 90 %: motivo 'cobertura' ({d.get('motivo') if isinstance(d, dict) else d})")
d = diag(vmin_com([150]), CURVA, 4000.0)
confere(isinstance(d, dict) and d.get("motivo") == "apice", f"apice sem medida: motivo 'apice' ({d.get('motivo') if isinstance(d, dict) else d})")
d = diag(vmin_com([]), CURVA, 4000.0)
confere(isinstance(d, dict) and d.get("motivo") is None and d.get("faltam") == 0 and d.get("maior_lacuna_m") == 0.0, "sem lacuna: 0 interpoladas")
# coerencia: diagnostico e traco_confiavel decidem igual em todos os casos acima
coerente = True
for km in (4, 5, 13, 15, 16, 20, 21):
    for falt in ([], [110], [110, 111], [110, 111, 112], [110, 111, 112, 113], [105, 120], [150], list(range(103, 200, 9))):
        dd = diag(vmin_com(falt), CURVA, km * 1000.0)
        if not isinstance(dd, dict) or ((dd.get("motivo") is None) != aceita(km, falt)):
            coerente = False
confere(coerente, "diagnostico e traco_confiavel decidem igual (7 pistas x 8 padroes de lacuna)")

# ======================================================================================================================
print("\n== P2.2: Coach - desenho com payload incompleto/invalido (processo filho; excecao = processo morto)")
avisos = {}
vivos, mortos = {}, []
inicio = 0
while inicio < len(CASOS):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--filho", str(inicio)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900, env=dict(os.environ))
    atual = None
    for ln in r.stdout.splitlines():
        if ln.startswith("INICIO "):
            atual = ln.split(" ", 1)[1]
        elif ln.startswith("VIVO "):
            _, nome, vaz = ln.split(" ")
            vivos[nome] = int(vaz); atual = None
        elif ln.startswith("AVISO ") and atual:
            avisos.setdefault(atual, []).append(json.loads(ln[6:]))
    if r.returncode == 0:
        break
    if atual is None:                                    # morreu fora de um caso: nao tem como continuar
        mortos.append(f"<processo filho rc={r.returncode}: {r.stderr[-400:]}>")
        break
    mortos.append(atual)
    inicio = [n for n, _ in CASOS].index(atual) + 1
for nome, _seq in CASOS:
    confere(nome in vivos and vivos[nome] == 0, f"Coach desenha sem encerrar o processo: {nome}"
            + ("" if nome in vivos else " (PROCESSO ENCERRADO NO paintEvent)"))
confere(not mortos, f"nenhum desenho do Coach encerrou o processo ({len(mortos)} encerrados: {mortos[:6]}{' ...' if len(mortos) > 6 else ''})")
# falha nao fica escondida: payload invalido gera aviso no log (uma vez por tipo de problema)
INVALIDOS = ("proxima_texto", "dist_m_texto", "dist_m_nan", "n_lista", "vel_apice_inf", "plano_pico_nan", "delta_texto", "coach_lista", "melhor_sua_texto")
confere(all(any("Coach" in a for a in avisos.get(n, [])) for n in INVALIDOS),
        f"payload invalido fica registrado no log (aviso do Coach): {[n for n in INVALIDOS if not any('Coach' in a for a in avisos.get(n, []))]} sem aviso")

print("\n== P2.2: textos do Coach com payload parcial (conteudo, nao so 'nao quebrou')")
JC = o.JanelaCoach
norm = _api(JC, "normalizar_coach")
tf = _api(JC, "texto_freada")
r = norm(completo())
confere(isinstance(r, tuple) and r[1] == [] and r[0] == completo(), "payload completo: normalizacao nao muda nada e nao acusa problema")
confere(tf(completo()["proxima"]) == "C3 de 9 | freada 84 m | F85% trail A60%", f"freada completa: texto igual ao de antes ({tf(completo()['proxima'])!r})")
confere(tf(completo(pr={"plano": None})["proxima"]) == "C3 de 9 | freada 84 m", "sem plano: texto igual ao de antes")
confere(tf(completo(pr={"tipo": "tirada", "plano": {"pico_pct": 40}})["proxima"]) == "C3 de 9 | tirada 84 m | F40%", "tirada com plano so de pico")
r = norm(completo(pr={"dist_m": NAN, "n": "abc", "total": None, "vel_apice": INF}))
pr = r[0]["proxima"] if isinstance(r, tuple) else {}
confere(isinstance(r, tuple) and pr.get("dist_m") is None and pr.get("n") is None and pr.get("vel_apice") is None and len(r[1]) >= 3,
        f"numeros invalidos viram ausentes e sao acusados ({r[1] if isinstance(r, tuple) else r})")
confere(tf(pr) == "C-- de -- | freada -- m | F85% trail A60%", f"freada sem numeros validos: '--' no lugar ({tf(pr)!r})")
confere(tf({"n": 2, "total": 7, "dist_m": 120.4, "plano": {"trail": True}}) == "C2 de 7 | freada 120 m | F--% trail", "plano parcial (sem pico)")
confere(tf({"n": 2, "total": 7, "dist_m": 120.4, "plano": {"pico_pct": 80, "acel_saida_pct": None}}) == "C2 de 7 | freada 120 m | F80%", "plano sem aceleracao")
r = norm({"estado": "ok", "proxima": "x", "delta": "abc", "feedback": [], "stint": "x", "aviso": 5, "fonte": ["x"]})
confere(isinstance(r, tuple) and r[0]["proxima"] is None and r[0]["delta"] is None and r[0]["feedback"] is None and r[0]["stint"] is None
        and r[0]["aviso"] is None and r[0]["fonte"] is None, "coach com campos de tipo errado: cada um vira ausente (o resto continua)")
r = norm(["x"])
confere(isinstance(r, tuple) and r[0] is None and r[1], "coach que nao e dicionario: tratado como ausente e acusado")
r = norm(completo(pr={"contagem": 2, "marcha": "N"}))
confere(isinstance(r, tuple) and r[0]["proxima"]["contagem"] == "2" and r[0]["proxima"]["marcha"] == "N", "contagem numerica vira texto; marcha 'N' preservada")
# calculos do Coach intocados: normalizacao nao altera o payload de entrada
entrada = completo(pr={"dist_m": "abc"}); copia = json.loads(json.dumps(entrada))
norm(entrada)
confere(entrada == copia, "normalizacao nao altera o dicionario recebido (calculo do Coach intocado)")

# ======================================================================================================================
print("\n== P2.2: payload completo - desenho identico ao da build be (referencia congelada, tolerancia zero)")
PASTA = os.path.join(AQUI, "referencia_be")
ZIP, SHA = os.path.join(PASTA, "referencia_be.zip"), os.path.join(PASTA, "SHA256_referencia_be.txt")
ok_zip, msg = RF.conferir_zip(ZIP, SHA)
confere(ok_zip, f"referencia be: arquivos e hashes conferem ({msg})")
cfg = o.carregar_config(); cfg["travado"] = True
def arr(im):
    im = im.convertToFormat(QImage.Format_RGBA8888)
    return np.frombuffer(bytes(im.constBits()), np.uint8).reshape(im.height(), im.width(), 4).astype(np.int16)
def difs(a, b):
    if a.size() != b.size():
        return 10 ** 9
    return int((np.abs(arr(a) - arr(b)).sum(axis=2) > 24).sum())
COMPLETOS = {
    "completo": (completo(), {}),
    "sem_plano": (completo(pr={"plano": None}), {}),
    "contagem_2": (completo(pr={"contagem": "2"}), {}),
    "freie": (completo(pr={"contagem": "FREIE"}), {}),
    "freando": (completo(pr={"fase": "freando"}), {}),
    "tirada": (completo(pr={"tipo": "tirada", "contagem": "TIRE", "plano": {"pico_pct": 30, "trail": False, "acel_saida_pct": None}}), {}),
    "sem_proxima": (completo(proxima=None), {}),
    "importada_aviso": (completo(fonte="importada", aviso="Referencia importada de outro carro", delta=0.35,
                                 feedback={"nota": "boa", "texto": "C2: boa"}), {}),
    "marcha_zero": (completo(pr={"marcha": 0, "vel_apice": None}), {}),
    "delta_nulo": (completo(delta=None, feedback=None, ritmo_texto=None, stint=None), {}),
    "gravando": ({"estado": "gravando"}, {}),
    "exemplo_destravado": (None, {"travado": False}),
    "fonte_orbitron": (completo(), {"elementos_coach_estilo": {"proxima": {"fonte": "orbitron"}, "freada": {"fonte": "orbitron"}}}),
    "itens_desligados": (completo(), {"elementos_coach": {"barra": False, "dica": False, "ritmo": False}}),
}
def caso(cid, c, extra):
    return {"id": f"coach#{cid}", "origem": "o", "nome": "JanelaCoach", "cfg": dict(cfg, **extra), "dados": {"conectado": True, "coach": c}}
casos = [caso(cid, c, ex) for cid, (c, ex) in COMPLETOS.items()]
ref = RF.desenhar_com_zip(casos, ZIP)
atu = RF.desenhar_com_atual(casos)
for c in casos:
    n = difs(atu[c["id"]], ref[c["id"]])
    confere(n == 0, f"{c['id']}: identico a build be ({n} px diferentes)")
confere(difs(atu["coach#completo"], atu["coach#sem_plano"]) > 0 and difs(atu["coach#completo"], atu["coach#freando"]) > 0,
        "controle: casos diferentes geram desenhos diferentes (a comparacao enxerga mudanca)")
casos_en = [dict(c, id=c["id"] + "@en") for c in casos if c["id"] in ("coach#completo", "coach#tirada", "coach#sem_proxima")]
ref_en, atu_en = RF.desenhar_com_zip(casos_en, ZIP, "en"), RF.desenhar_com_atual(casos_en, "en")
for c in casos_en:
    n = difs(atu_en[c["id"]], ref_en[c["id"]])
    confere(n == 0, f"{c['id']}: identico a build be em ingles ({n} px diferentes)")

# ======================================================================================================================
print("\n== P3 (auditoria da build bf): numero grande demais para float (OverflowError) descartado e acusado")
def sem_excecao(fn, *a):
    try:
        return fn(*a), None
    except Exception as e:                       # registra o erro como falha do teste em vez de derrubar o teste
        return None, repr(e)
for v in (GIGANTE, -GIGANTE):
    r, e = sem_excecao(JC._num_ok, v)
    confere(e is None and r is None, f"_num_ok({'-' if v < 0 else ''}10**500): descartado, sem excecao ({e or r!r})")
confere(JC._num_ok(84) == 84.0 and JC._num_ok("84") == 84.0 and JC._num_ok(10 ** 300) == float(10 ** 300), "_num_ok: valores validos (inclusive inteiro grande que cabe em float) continuam aceitos")
r, e = sem_excecao(norm, completo(pr={"dist_m": GIGANTE}))
confere(e is None and isinstance(r, tuple) and r[0]["proxima"]["dist_m"] is None and "proxima.dist_m" in r[1],
        f"normalizar_coach com proxima.dist_m = 10**500: descartado e registrado como invalido ({e or (r[1] if isinstance(r, tuple) else r)})")
r, e = sem_excecao(norm, completo(pr={"n": GIGANTE, "total": GIGANTE, "vel_apice": GIGANTE, "marcha": GIGANTE, "contagem": GIGANTE,
                                      "plano": {"pico_pct": GIGANTE, "acel_saida_pct": GIGANTE}}, delta=GIGANTE))
esperados = {"proxima.n", "proxima.total", "proxima.vel_apice", "proxima.marcha", "proxima.contagem", "proxima.plano.pico_pct",
             "proxima.plano.acel_saida_pct", "delta"}
confere(e is None and isinstance(r, tuple) and esperados <= set(r[1]) and r[0]["delta"] is None and r[0]["proxima"]["n"] is None,
        f"normalizar_coach: todos os campos numericos com 10**500 descartados e acusados ({e or (sorted(set(r[1])) if isinstance(r, tuple) else r)})")
r, e = sem_excecao(tf, {"n": 3, "total": 9, "dist_m": GIGANTE})
confere(e is None and r == "C3 de 9 | freada -- m", f"texto_freada com dist_m = 10**500: '-- m' ({e or r!r})")
r, e = sem_excecao(JC.fracao_barra, {"dist_m": GIGANTE})
confere(e is None and r == 0.0, f"fracao_barra com dist_m = 10**500: barra vazia, sem excecao ({e or r!r})")
r, e = sem_excecao(o.JanelaCurvas._num, GIGANTE)
confere(e is None and r is None, f"JanelaCurvas._num(10**500): descartado, sem excecao (mesma conversao no desenho das Curvas) ({e or r!r})")
OVERFLOW = [n for n, _ in CASOS if "overflow" in n]
confere(len(OVERFLOW) == 9 and all(vivos.get(n) == 0 for n in OVERFLOW), f"desenho do Coach com 10**500 nao encerra o processo ({[n for n in OVERFLOW if n not in vivos]} encerrados)")
confere(any("proxima.dist_m" in a for a in avisos.get("dist_m_overflow", [])), f"10**500 em proxima.dist_m fica no log como invalido ({avisos.get('dist_m_overflow')})")

print("\n== ov_curvas._finito: inteiro grande demais para float (math.isfinite(10**500) levanta OverflowError)")
for v in (GIGANTE, -GIGANTE):
    r, e = sem_excecao(cv._finito, v)
    confere(e is None and r is False, f"_finito({'-' if v < 0 else ''}10**500): nao finito, sem excecao ({e or r!r})")
confere(cv._finito(84) and cv._finito(84.5) and cv._finito(10 ** 300) and not cv._finito(None) and not cv._finito("84")
        and not cv._finito(NAN) and not cv._finito(INF), "_finito: demais valores com o mesmo resultado de antes")
r, e = sem_excecao(cv.traco_confiavel, vmin_com([]), CURVA, GIGANTE)
confere(e is None and isinstance(r, tuple) and r[0] == cv.traco_confiavel(vmin_com([]), CURVA, 4000.0)[0],
        f"traco_confiavel com comprimento 10**500: usa 4 km, como comprimento invalido ({e or 'ok'})")
v_big = vmin_com([]); v_big[120] = GIGANTE
r, e = sem_excecao(cv.avaliar_traco, v_big, CURVA, 4000.0)
confere(e is None and isinstance(r, dict) and r["motivo"] == "invalido", f"velocidade 10**500 na curva: traco recusado como invalido ({e or (r and r.get('motivo'))})")
r, e = sem_excecao(cv.tempo_no_trecho, [100.0, GIGANTE], 4000.0)
confere(e is None and r is None, f"tempo_no_trecho com 10**500: sem tempo, sem excecao ({e or r!r})")
an_big = cv.AnalisadorCurvas()
erros = []
for args in ((0.5, 100.0, 0.0, True, GIGANTE), (GIGANTE, 100.0), (0.5, GIGANTE), (0.51, 100.0, GIGANTE, True, 4000.0)):
    _r, e = sem_excecao(an_big.atualizar, *args)
    if e:
        erros.append(e)
confere(not erros and an_big.comprimento != GIGANTE and an_big._ang[510] == 0.0,
        f"AnalisadorCurvas.atualizar com 10**500 (comprimento, posicao, velocidade, volante): amostra ignorada, sem excecao ({erros[:1]})")
r, e = sem_excecao(cv.detectar_curvas, perfil(), GIGANTE)
confere(e is None and r == cv.detectar_curvas(perfil(), 4000.0), f"detectar_curvas com comprimento 10**500: usa 4 km ({e or 'ok'})")

print("\n%d ok, %d falha(s)" % (ok, len(falhas)))
sys.exit(1 if falhas else 0)
