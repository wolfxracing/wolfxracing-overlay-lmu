# -*- coding: utf-8 -*-
"""Build be (auditoria independente da build bd): testes das correcoes.
 P1   Setores: contrato calculo x janela (setor concluido / ultimo concluido / em andamento) com os dados do AnaliseSetores real.
 P2.1 Curvas: a analise mostrada e sempre a da ULTIMA curva (nunca o grafico de uma curva sob o cartao de outra).
 P2.2 Curvas: lacunas de amostras (sobretudo perto do apice) nao geram ganho ficticio; criterio igual para referencia e passagem.
 P2.3 Configuracao existente (antes da 1.8.4): barra do Coach e analise das Curvas entram DESLIGADAS; nada mais muda.
 P3   Setores: pista e carro voltam ao cabecalho, compactos (sem mudar o tamanho da janela).
 Robustez: payload incompleto na barra do Coach e na analise das Curvas nao gera excecao no desenho."""
import json, math, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ["WOLFX_IDIOMA"] = "pt"
sys.argv = ["x", "--demo"]
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI))
import time as _tempo
_tempo.monotonic = lambda: 5000.0; _tempo.time = lambda: 1.7e9
from pathlib import Path
import numpy as np
import ov_curvas as cv
import overlay_iracing as o
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter

S = Path(tempfile.mkdtemp()); o.ARQ_LOG = S / "l.txt"; o.ARQ_CONFIG = S / "c.json"
app = QApplication.instance() or QApplication([])
_salvar_real = o.salvar_config
o.salvar_config = lambda c_: None
ok, falhas = 0, []
def confere(c, m):
    global ok
    if c: ok += 1; print("OK   ", m)
    else: falhas.append(m); print("FALHA", m)

# ======================================================================================================================
print("\n== P1: Setores com o AnaliseSetores real")
J = o.JanelaSetores
CHAVE = "pista|carro"

def setores(n, L=90.0):
    s = o.AnaliseSetores()
    s.definir_setores([k / n for k in range(n)])
    rec = o.RecordesPessoais(S / f"rec_{n}.json")
    return s, rec, L

def andar(s, rec, L, volta, ate_pct, de_pct=0.0, passo=0.004):
    """Anda na volta `volta` (LapCompleted) de de_pct ate ate_pct; tempo proporcional ao pct."""
    pct = de_pct
    while pct <= ate_pct + 1e-9:
        s.atualizar(pct, pct * L, volta, False, (L if volta > 0 else None), CHAVE, rec)
        pct = round(pct + passo, 6)
    return s.exibicao(rec.obter(CHAVE))

def marcas(ex, campo):
    return [k for k, ln in enumerate(ex["linhas"]) if ln.get(campo)]

def cenario(n, concluidos):
    """Uma volta completa (cria a referencia e a ultima volta) e, na volta seguinte, `concluidos` setores concluidos."""
    s, rec, L = setores(n)
    andar(s, rec, L, 0, 0.996)
    andar(s, rec, L, 1, 0.996)                       # 1a volta fecha aqui; a 2a e registrada ao virar
    s.atualizar(0.0, 0.0, 2, False, L, CHAVE, rec)   # fecha a 2a volta
    if concluidos == 0:
        ex = andar(s, rec, L, 2, 0.5 / n)
    else:
        ex = andar(s, rec, L, 2, (concluidos + 0.5) / n)
    return s, rec, ex

for n, k, ordem in ((3, 2, [2, 0, 1]), (3, 1, [1, 2, 0]), (3, 0, [0, 1, 2]), (2, 1, [1, 0]), (2, 0, [0, 1]),
                    (7, 5, [5, 6, 0, 1, 2, 3, 4]), (7, 1, [1, 2, 3, 4, 5, 6, 0])):
    _s, _r, ex = cenario(n, k)
    conc, ult, anda = marcas(ex, "concluido"), marcas(ex, "ultimo"), marcas(ex, "em_andamento")
    confere(conc == list(range(k)), f"{n} setores, {k} concluido(s): concluidos = {list(range(k))} ({conc})")
    confere(ult == ([k - 1] if k else []), f"{n} setores, {k} concluido(s): ultimo concluido = {[k - 1] if k else []} ({ult})")
    confere(anda == [k], f"{n} setores, {k} concluido(s): em andamento = S{k + 1} ({anda})")
    confere(J.ordem_linhas(ex["linhas"]) == ordem, f"{n} setores, {k} concluido(s): ordem {ordem} ({J.ordem_linhas(ex['linhas'])})")
    confere(all(ln["tempo"] is not None for ln in ex["linhas"]), f"{n} setores, {k} concluido(s): todos os setores com tempo (atual ou da ultima volta)")

# fechamento de volta: os setores da volta que fechou viram a "ultima"; nenhum concluido na volta nova
s, rec, L = setores(3)
andar(s, rec, L, 0, 0.996); andar(s, rec, L, 1, 0.996)
antes = andar(s, rec, L, 1, 0.996, de_pct=0.996)
confere(marcas(antes, "concluido") == [0, 1] and marcas(antes, "ultimo") == [1], "fim da volta: S1 e S2 concluidos, S2 e o ultimo")
s.atualizar(0.002, 0.18, 2, False, L, CHAVE, rec)
depois = s.exibicao(rec.obter(CHAVE))
confere(marcas(depois, "concluido") == [] and marcas(depois, "ultimo") == [] and marcas(depois, "em_andamento") == [0],
        "volta fechou: nenhum concluido na volta nova, S1 em andamento")
confere(J.ordem_linhas(depois["linhas"]) == [0, 1, 2] and depois["ultima"] is not None, "volta fechou: ordem S1, S2, S3 e a ultima volta registrada")
# compatibilidade: dicionarios antigos (so 'ao_vivo') usam o ULTIMO marcado
antigo = [{"tempo": 1.0, "ao_vivo": True}, {"tempo": 1.0, "ao_vivo": True}, {"tempo": 1.0, "ao_vivo": False}]
confere(J.ordem_linhas(antigo) == [2, 0, 1], "dados antigos com S1 e S2 'ao_vivo': o ultimo marcado fica embaixo (S3, S1, S2)")
# demonstracao segue o mesmo contrato
for t in (0.5, 3.5, 6.5, 9.5):
    dm = o.Telemetria._demo_setores(None, 12.0 + t)
    feitos = int((t / 12.0) * 4)
    confere(marcas(dm, "ultimo") == ([feitos - 1] if feitos else []) and marcas(dm, "em_andamento") == [feitos],
            f"demonstracao t={t}: ultimo = {feitos - 1 if feitos else '-'}, em andamento = S{feitos + 1}")

# ======================================================================================================================
print("\n== P2.1 / P2.2: analise da curva")
CENTROS = (180, 520, 820)
def perfil(fundos=(80.0, 110.0, 70.0)):
    v = []
    for b in range(1000):
        x = 240.0
        for c, f in zip(CENTROS, fundos):
            d = abs(b - c)
            if d < 60:
                x = min(x, f + (240.0 - f) * (d / 60.0) ** 1.6)
        v.append(x)
    return v
def volta(an, vel, falha=(), inicio=0):
    for b in range(inicio, 1000):
        if b in falha:
            continue
        an.atualizar((b + 0.5) / 1000.0, vel[b], 0.0, True, 4000.0)
def preparado():
    an = cv.AnalisadorCurvas()
    volta(an, perfil()); volta(an, perfil()); volta(an, perfil(), inicio=1)
    an.atualizar(0.0005, 240.0, 0.0, True, 4000.0)
    return an
def ao_passar(an, vel, ate, falha=()):
    """Anda na volta ate o bin `ate` e devolve o resumo."""
    for b in range(1, ate + 1):
        if b in falha:
            continue
        an.atualizar((b + 0.5) / 1000.0, vel[b], 0.0, True, 4000.0)
    return an.resumo()
def coerente(r):
    a, u = r.get("analise"), r.get("ultima")
    return a is None or (u is not None and a.get("n") == u["n"])

an = preparado()
c2 = an.curvas[1]
r = ao_passar(an, perfil(), 300)
confere(r["ultima"]["n"] == 1 and r["analise"] and r["analise"]["n"] == 1 and r["analise"].get("atual"), "C1 analisada normalmente")
buraco = set(range(c2["ini"] + 5, c2["ini"] + 5 + int(0.4 * (c2["fim"] - c2["ini"]))))
r = ao_passar(an, perfil(), 620, falha=buraco)
confere(r["ultima"]["n"] == 2, "C2 concluida (com 40 % sem amostras)")
confere(coerente(r), f"P2.1: analise nunca e de outra curva (ultima C{r['ultima']['n']}, analise {r['analise'] and r['analise'].get('n')})")
confere(not (r["analise"] or {}).get("atual") and (r["analise"] or {}).get("dt") is None, "P2.1: C2 sem amostras suficientes: sem grafico e sem delta")
confere((r["analise"] or {}).get("motivo") == "amostras", "P2.1: motivo informado (amostras insuficientes)")
J2 = o.JanelaCurvas
def _api(nome):                     # funcao nova da build be (na build bd nao existe: conta como falha, sem derrubar o teste)
    return getattr(J2, nome, None) or (lambda *a, **k: "<ausente>")
confere(_api("analise_da_ultima")({"ultima": {"n": 2}, "analise": {"n": 1, "dt": 0.1, "atual": [1.0, 2.0], "ref": [1.0, 2.0]}}) is None,
        "P2.1: janela recusa analise de outra curva (defesa no desenho)")
# referencia ausente: curva nova sem passagem de referencia
an2 = preparado(); an2.ref_curva[1] = None
r = ao_passar(an2, perfil(), 620)
confere(coerente(r) and (r["analise"] or {}).get("motivo") == "sem_referencia" and not (r["analise"] or {}).get("atual"),
        "P2.1: C2 sem referencia: analise indisponivel (sem_referencia), nada da C1")
# mudanca do mapa de curvas: zera ultima e analise juntas
an3 = preparado(); ao_passar(an3, perfil(), 300)
an3._adotar([dict(c) for c in an3.curvas])
confere(an3.resumo()["analise"] is None and an3.resumo()["ultima"] is None, "P2.1: mapa de curvas trocado: ultima e analise zeradas juntas")

# P2.2: o mesmo perfil verdadeiro; na 2a passagem, 20 amostras seguidas removidas em volta do apice
an = preparado()
c2 = an.curvas[1]
apice = c2["centro"]
r = ao_passar(an, perfil(), 620, falha=set(range(apice - 10, apice + 10)))
a = r["analise"] or {}
confere(coerente(r) and a.get("dt") is None and not a.get("atual"),
        f"P2.2: 20 amostras seguidas sem medida no apice: analise indisponivel (antes: dt {a.get('dt')}, apice {a.get('dif_apice')})")
an = preparado()
r = ao_passar(an, perfil(), 620, falha={c2["ini"] + 3})
a = r["analise"] or {}
confere(a.get("n") == 2 and a.get("dt") is not None and abs(a["dt"]) < 0.005 and abs(a["dif_apice"]) < 0.5,
        f"P2.2: 1 amostra faltando longe do apice: analise mantida e dt ~ 0 ({a.get('dt')})")
confere(a.get("estimado") is True, "P2.2: trecho com interpolacao marcado como estimado")
an = preparado(); r = ao_passar(an, perfil(), 620); a = r["analise"] or {}
confere(a.get("estimado") is False and abs(a.get("dt", 9)) < 0.005, "P2.2: passagem completa: medida (nao estimada) e dt ~ 0")
an = preparado()
r = ao_passar(an, perfil(), 620, falha=set(range(c2["ini"] + 2, c2["ini"] + 12)))
confere((r["analise"] or {}).get("dt") is None, "P2.2: lacuna de 10 trechos seguidos (40 m) mesmo longe do apice: indisponivel")
# referencia com o MESMO criterio: voltas com buraco no apice nao viram referencia
an = cv.AnalisadorCurvas()
furo = set(range(510, 530))
volta(an, perfil(), falha=furo); volta(an, perfil(), falha=furo); volta(an, perfil(), falha=furo, inicio=1)
an.atualizar(0.0005, 240.0, 0.0, True, 4000.0)
confere(len(an.curvas) == 3 and an.ref_curva[1] is None and an.ref_curva[0] is not None,
        f"P2.2: volta valida com o apice da C2 sem medida nao vira referencia da C2 (ref C2 = {('t=%.3f' % an.ref_curva[1]['t']) if len(an.ref_curva) > 1 and an.ref_curva[1] else an.ref_curva[1:2]})")
# texto: estimado aparece com '~'
confere(_api("texto_dt")({"dt": 0.123, "estimado": True}) == "~+0.12" and _api("texto_dt")({"dt": -0.5, "estimado": False}) == "-0.50"
        and _api("texto_dt")({"dt": None}) == "--", "P2.2: delta estimado com '~'; medido sem")

# ======================================================================================================================
print("\n== P2.3: configuracoes existentes preservam o layout anterior")
def carregar_de(conteudo):
    if conteudo is None:
        if o.ARQ_CONFIG.exists(): o.ARQ_CONFIG.unlink()
    else:
        o.ARQ_CONFIG.write_text(json.dumps(conteudo), encoding="utf-8")
    return o.carregar_config()
novo = carregar_de(None)
confere("barra" not in (novo.get("elementos_coach") or {}) and "analise" not in (novo.get("elementos_curvas") or {}),
        "instalacao nova: barra e analise ligadas (padrao documentado)")
confere(novo.get("layout_184_preservado") is True, "instalacao nova: marcador gravado (nao migra de novo)")
antigo_cfg = {"x_coach": 333, "y_coach": 444, "mostrar_coach": True, "escala_coach": 1.25, "idioma": "en",
              "elementos_coach": {"delta": False}, "elementos_setores": {"resumo": False}, "perfil_ativo": "Treino"}
c = carregar_de(antigo_cfg)
confere(c.get("elementos_coach") == {"delta": False, "barra": False}, f"config 1.8.3: barra do Coach desligada, resto mantido ({c.get('elementos_coach')})")
confere(c.get("elementos_curvas") == {"analise": False}, f"config 1.8.3: analise das Curvas desligada ({c.get('elementos_curvas')})")
confere(all(c.get(k) == v for k, v in antigo_cfg.items() if not k.startswith("elementos_coach")),
        "config 1.8.3: nenhuma outra preferencia alterada")
confere(c.get("layout_184_preservado") is True, "config 1.8.3: marcador gravado")
jc, jv = o.JanelaCoach(dict(c, travado=True)), o.JanelaCurvas(dict(c, travado=True))
confere(jc.tamanho() == (360, 238 - 50) and jv.tamanho() == (360, 252),                 # 1.8.3: Coach 238 menos o 'delta' (50) que o piloto desligou
        f"config 1.8.3: Coach 360x188 (com o 'delta' desligado, como antes) e Curvas 360x252 ({jc.tamanho()}, {jv.tamanho()})")
# o piloto liga na Central (o item sai do dicionario) e o overlay reinicia: continua ligado
o.salvar_config = _salvar_real
c["elementos_coach"] = {"delta": False}; c["elementos_curvas"] = {}
o.salvar_config(c)
c2_ = o.carregar_config()
confere("barra" not in c2_["elementos_coach"] and c2_["elementos_curvas"] == {}, "ligado pela Central: continua ligado ao reiniciar (migracao uma vez so)")
o.salvar_config = lambda c_: None
c3_ = carregar_de(dict(antigo_cfg, elementos_coach={"barra": True}))
confere(c3_["elementos_coach"] == {"barra": True}, "valor explicito do usuario nunca e sobrescrito")
cor = carregar_de(dict(antigo_cfg, elementos_coach="lixo"))
confere(cor.get("elementos_curvas") == {"analise": False}, "config com elementos corrompidos: carrega sem erro")

# ======================================================================================================================
print("\n== P3: pista e carro no cabecalho dos Setores")
cfg = carregar_de(None); cfg["travado"] = True
def arr(im):
    im = im.convertToFormat(QImage.Format_RGBA8888)
    return np.frombuffer(bytes(im.constBits()), np.uint8).reshape(im.height(), im.width(), 4).astype(np.int16)
BASE = {"n": 3, "linhas": [{"tempo": 30.0 + k, "delta": 0.1, "roxo": False, "concluido": False, "ultimo": False, "em_andamento": k == 0}
                           for k in range(3)], "ultima": {"tempo": 92.0, "delta": 0.1, "roxo": False}, "melhor": 91.9, "otima": 91.5}
def setores_img(st, **extra):
    j = J(dict(cfg, **extra)); j.atualizar({"conectado": True, "setores": st}); app.processEvents(); return j, j.grab().toImage()
_j, sem = setores_img(dict(BASE))
_j, com = setores_img(dict(BASE, pista="Interlagos", carro="Porsche 911 GT3 R"))
d = np.abs(arr(sem) - arr(com)).sum(axis=2) > 24
confere(sem.size() == com.size(), "pista/carro nao muda o tamanho da janela")
confere(d[:J.TOPO].sum() > 30 and d[J.TOPO:].sum() == 0, f"pista/carro aparecem so no cabecalho ({int(d[:J.TOPO].sum())} px no cabecalho)")
_j, longo = setores_img(dict(BASE, pista="Circuit de Spa-Francorchamps Endurance Grand Prix Layout 2026", carro="Mercedes-AMG GT3 Evo Long Name Edition"))
dl = np.abs(arr(sem) - arr(longo)).sum(axis=2) > 24
confere(dl[:, int(o.LARGURA_SETORES * _j.escala_x) - 9:].sum() == 0 and dl[J.TOPO:].sum() == 0, "nome longo e cortado com reticencias dentro do cartao")
_j, off = setores_img(dict(BASE, pista="Interlagos", carro="X"), elementos_setores={"titulo": False})
_j, off0 = setores_img(dict(BASE), elementos_setores={"titulo": False})
confere(not (np.abs(arr(off) - arr(off0)).sum(axis=2) > 24).any(), "cabecalho desligado: pista/carro tambem somem")

# ======================================================================================================================
print("\n== Robustez: payload incompleto nao gera excecao no desenho")
def pinta(fn):
    im = QImage(400, 400, QImage.Format_ARGB32); im.fill(0)
    p = QPainter(im)
    try:
        fn(p); return None
    except Exception as e:
        return repr(e)
    finally:
        p.end()
jc = o.JanelaCoach(dict(cfg))
RUINS_PR = (None, {}, [], "x", 5, {"dist_m": None}, {"dist_m": "abc"}, {"dist_m": float("nan")}, {"dist_m": float("inf")},
            {"dist_m": -20}, {"fase": "freando"}, {"tipo": None, "dist_m": 80}, {"tipo": "tirada", "dist_m": 80.0}, {"dist_m": [1]})
for pr in RUINS_PR:
    f = jc.fracao_barra(pr)
    confere(isinstance(f, float) and 0.0 <= f <= 1.0, f"barra: fracao valida para {pr!r} ({f!r})")
    e = pinta(lambda p: jc._barra_freada(p, pr))
    confere(e is None, f"barra: desenha sem erro com {pr!r} ({e})")
jv = o.JanelaCurvas(dict(cfg))
RUINS_AN = (None, {}, [], "x", {"n": 2}, {"n": 2, "atual": [], "ref": []}, {"atual": [1.0, 2.0], "ref": [1.0, 2.0]},
            {"n": "x", "dt": "y", "atual": [None, 100.0], "ref": [100.0, None]}, {"n": 2, "dt": None, "dif_apice": None, "atual": [100.0], "ref": [100.0]},
            {"n": 2, "dt": 0.1, "atual": [float("nan"), 90.0, 100.0], "ref": [90.0, 95.0, 100.0]}, {"n": 2, "dt": 0.1, "atual": [90.0] * 5, "ref": [90.0] * 5},
            {"n": 2, "dt": 0.1, "atual": [90, 80, 95], "ref": [92, 81]}, {"n": 2, "dt": 0.1, "atual": "abc", "ref": "def"},
            {"n": 2, "dt": float("nan"), "dif_apice": "z", "atual": [90.0, 80.0], "ref": [90.0, 82.0]}, {"n": 2, "motivo": "amostras"})
for an_ in RUINS_AN:
    e = pinta(lambda p: jv._analise(p, an_))
    confere(e is None, f"analise: desenha sem erro com {an_!r} ({e})")
for an_ in RUINS_AN:                                      # a janela inteira (cartao + analise + lista) tambem
    ex = dict(J2._exemplo(), analise=an_)
    if isinstance(an_, dict) and isinstance(an_.get("n"), int):
        ex["ultima"] = dict(ex["ultima"], n=an_["n"])
    jv.atualizar({"conectado": True, "curvas": ex}); app.processEvents()
    confere(not jv.grab().toImage().isNull(), f"janela Curvas desenha com analise {an_!r}")

print("\n%d ok, %d falha(s)" % (ok, len(falhas)))
sys.exit(1 if falhas else 0)
