# -*- coding: utf-8 -*-
"""Build be (auditoria da build bd, P2.4): referencia visual CONGELADA da janela de Setores redesenhada na 1.8.4.
A janela saiu da comparacao com a build au (redesenho de proposito); aqui ela ganha referencia propria: os arquivos de desenho da
build be ficam congelados em testes/referencia_be/referencia_be.zip (hash conferido) e cada caso e desenhado com eles e com os
arquivos atuais, em processos novos e limpos, e comparado pixel a pixel (tolerancia zero).
Casos: 2, 3 e 7 setores; inicio de volta e setores concluidos; delta positivo, negativo e roxo; sem referencia; resumo e cabecalho
ligados/desligados; textos longos; fontes de corrida; os 6 idiomas. Alem da identidade, confere o CONTEUDO (nao basta imagem nao vazia)."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ["WOLFX_IDIOMA"] = "pt"
sys.argv = ["x", "--demo"]
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
import time as _tempo
_tempo.monotonic = lambda: 5000.0; _tempo.time = lambda: 1.7e9
from pathlib import Path
import numpy as np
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

PASTA = os.path.join(AQUI, "referencia_be")
ZIP, SHA = os.path.join(PASTA, "referencia_be.zip"), os.path.join(PASTA, "SHA256_referencia_be.txt")
ok_zip, msg = RF.conferir_zip(ZIP, SHA)
confere(ok_zip, f"referencia be: arquivos e hashes conferem ({msg})")

J = o.JanelaSetores
cfg = o.carregar_config(); cfg["travado"] = True

def linhas(n, concluidos, deltas=None, roxo=(), ref=True, tempos=None):
    out = []
    for k in range(n):
        d = (deltas[k] if deltas else (0.25 if k % 2 else -0.31)) if ref else None
        out.append({"tempo": (tempos[k] if tempos else 24.0 + 1.7 * k), "delta": d, "roxo": k in roxo,
                    "concluido": k < concluidos, "ultimo": concluidos > 0 and k == concluidos - 1, "em_andamento": k == concluidos})
    return out

def st(n, concluidos, ref=True, pista="Interlagos", carro="Porsche 911 GT3 R", **kw):
    s = {"n": n, "linhas": linhas(n, concluidos, ref=ref, **kw), "estimado": False, "pista": pista, "carro": carro}
    if ref:
        s.update(ultima={"tempo": 92.418, "valida": True, "roxo": False, "delta": 0.312}, melhor=92.106, otima=91.733)
    else:
        s.update(ultima={"tempo": 93.5, "valida": True, "roxo": False, "delta": None}, melhor=None, otima=None)
    return s

B32 = dict(deltas=[1.998, -0.686, 0.004], roxo=(1,))          # base dos casos com 3 setores e S1, S2 concluidos
CASOS_ST = {
    "n2_inicio": (st(2, 0), {}),
    "n2_meio": (st(2, 1, deltas=[0.412, -0.2]), {}),
    "n3_inicio": (st(3, 0, **B32), {}),
    "n3_s1": (st(3, 1), {}),
    "n3_s1s2": (st(3, 2, **B32), {}),
    "n7_meio": (st(7, 5, roxo=(2, 4)), {}),
    "n7_inicio": (st(7, 0), {}),
    "sem_referencia": (st(3, 1, ref=False), {}),
    "resumo_desligado": (st(3, 2, **B32), {"elementos_setores": {"resumo": False}}),
    "cabecalho_desligado": (st(3, 2, **B32), {"elementos_setores": {"titulo": False}}),
    "so_setores": (st(3, 2, **B32), {"elementos_setores": {"titulo": False, "resumo": False}}),
    "textos_longos": (st(3, 2, pista="Circuit de Spa-Francorchamps Endurance Grand Prix Layout 2026", carro="Mercedes-AMG GT3 Evo 2026 Long Name",
                         deltas=[12.345, -10.002, 0.0], tempos=[128.765, 99.999, 61.234]), {}),
    "sem_pista_carro": (st(3, 2, pista="", carro="", **B32), {}),
    "fonte_orbitron": (st(3, 2, **B32), {"elementos_setores_estilo": {"setores": {"fonte": "orbitron"}, "resumo": {"fonte": "orbitron"}, "titulo": {"fonte": "orbitron"}}}),
    "fonte_bungee": (st(3, 2, **B32), {"elementos_setores_estilo": {"setores": {"fonte": "bungee"}, "resumo": {"fonte": "bungee"}}}),
    "escala_150": (st(3, 2, **B32), {"escala_setores": 1.5, "escala_x_setores": 1.5, "escala_y_setores": 1.5}),
}
def caso(cid, s, extra):
    return {"id": f"setores#{cid}", "origem": "o", "nome": "JanelaSetores", "cfg": dict(cfg, **extra),
            "dados": {"conectado": True, "setores": s}}
casos = [caso(cid, s, ex) for cid, (s, ex) in CASOS_ST.items()]

def arr(im):
    im = im.convertToFormat(QImage.Format_RGBA8888)
    return np.frombuffer(bytes(im.constBits()), np.uint8).reshape(im.height(), im.width(), 4).astype(np.int16)
def difs(a, b):
    if a.size() != b.size():
        return 10 ** 9
    return int((np.abs(arr(a) - arr(b)).sum(axis=2) > 24).sum())

print("\n== Identidade com a referencia congelada (pt)")
ref = RF.desenhar_com_zip(casos, ZIP)
atu = RF.desenhar_com_atual(casos)
for c in casos:
    n = difs(atu[c["id"]], ref[c["id"]])
    confere(n == 0, f"{c['id']}: identico a referencia be ({n} px diferentes)")

print("\n== Identidade nos idiomas")
rico = [c for c in casos if c["id"] in ("setores#n3_s1s2", "setores#sem_referencia")]
por_idioma = {}
for idioma in ("pt", "en", "es", "de", "fr", "it"):
    r_, a_ = RF.desenhar_com_zip(rico, ZIP, idioma), RF.desenhar_com_atual(rico, idioma)
    por_idioma[idioma] = a_
    for c in rico:
        n = difs(a_[c["id"]], r_[c["id"]])
        confere(n == 0, f"{idioma}: {c['id']} identico a referencia be ({n} px)")
for idioma in ("en", "es", "de", "fr", "it"):
    confere(difs(por_idioma[idioma]["setores#n3_s1s2"], por_idioma["pt"]["setores#n3_s1s2"]) > 50, f"{idioma}: textos traduzidos (difere do pt)")

print("\n== Conteudo (alem da identidade)")
A = {c["id"].split("#")[1]: atu[c["id"]] for c in casos}
TOPO, HL, HR, HN = J.TOPO, J.H_LINHA, J.H_RESUMO, J.H_NOTA
for cid, n in (("n2_meio", 2), ("n3_s1", 3), ("n7_meio", 7)):
    confere((A[cid].width(), A[cid].height()) == (o.LARGURA_SETORES, TOPO + n * HL + HR + HN), f"{cid}: tamanho {A[cid].width()}x{A[cid].height()}")
confere(A["resumo_desligado"].height() == A["n3_s1s2"].height() - HR, "resumo desligado: a janela encolhe o resumo")
confere(A["cabecalho_desligado"].height() == A["n3_s1s2"].height() - TOPO, "cabecalho desligado: a janela encolhe o cabecalho")
confere(A["escala_150"].height() == round(A["n3_s1s2"].height() * 1.5), "escala 150 %")

def faixa(im, linha_pos):
    y0 = TOPO + linha_pos * HL
    return arr(im)[y0 + 4:y0 + HL - 4]
def cor_rotulo(im, linha_pos):
    f = faixa(im, linha_pos)[:, 9:20, :3].reshape(-1, 3)
    return f.mean(axis=0)
# n3_s1s2: ordem S3, S1, S2 (S2 = ultimo concluido, embaixo); deltas: S3 +0.004 (neutro), S1 +1.998 (vermelho), S2 roxo
r3, g3, b3 = cor_rotulo(A["n3_s1s2"], 1)
confere(r3 > g3 + 40, f"2a linha (S1, +1.998): rotulo vermelho ({r3:.0f},{g3:.0f},{b3:.0f})")
r2, g2, b2 = cor_rotulo(A["n3_s1s2"], 2)
confere(b2 > g2 + 30 and r2 > g2, f"3a linha (S2, roxo): rotulo roxo ({r2:.0f},{g2:.0f},{b2:.0f})")
r1, g1, b1 = cor_rotulo(A["n3_s1"], 1)
confere(g1 > r1 + 20, f"n3_s1, 2a linha (S3, -0.31): rotulo verde ({r1:.0f},{g1:.0f},{b1:.0f})")
def fundo(im, linha_pos):
    return float(faixa(im, linha_pos)[:, o.LARGURA_SETORES - 14:o.LARGURA_SETORES - 10, :3].mean())
# destaque: mesma posicao, com e sem destaque (o fundo do painel varia de cima para baixo, por isso compara a MESMA linha)
fs_meio, fs_ini = [fundo(A["n3_s1s2"], k) for k in range(3)], [fundo(A["n3_inicio"], k) for k in range(3)]
confere(fs_meio[2] > fs_ini[2] + 5 and abs(fs_meio[0] - fs_ini[0]) < 1 and abs(fs_meio[1] - fs_ini[1]) < 1,
        f"so o ultimo concluido (embaixo) fica destacado (com S1,S2 concluidos {[round(x) for x in fs_meio]}; inicio {[round(x) for x in fs_ini]})")
fs7 = [fundo(A["n7_meio"], k) for k in range(7)]; fs7i = [fundo(A["n7_inicio"], k) for k in range(7)]
confere(fs7[6] > fs7i[6] + 5 and all(abs(fs7[k] - fs7i[k]) < 1 for k in range(6)), "7 setores: so a linha de baixo (S5, ultimo concluido) destacada")
d = np.abs(arr(A["sem_referencia"]) - arr(A["n3_s1"])).sum(axis=2) > 24
confere(d[TOPO:TOPO + 3 * HL, o.LARGURA_SETORES - 100:].sum() > 30, "sem referencia: coluna de delta vazia")
confere(d[-HN:].sum() > 20, "sem referencia: nota 'complete 1 volta limpa' no rodape")
for fid in ("fonte_orbitron", "fonte_bungee"):
    dd = np.abs(arr(A[fid]) - arr(A["n3_s1s2"])).sum(axis=2) > 24
    confere(dd[TOPO:TOPO + 3 * HL].sum() > 100, f"{fid}: fonte aplicada nos tempos dos setores")
dl = np.abs(arr(A["textos_longos"]) - arr(A["n3_s1s2"])).sum(axis=2) > 24
confere(dl[:, o.LARGURA_SETORES - 7:].sum() == 0, "textos longos: nada desenhado fora da margem direita")
ds = np.abs(arr(A["sem_pista_carro"]) - arr(A["n3_s1s2"])).sum(axis=2) > 24
confere(ds[:TOPO].sum() > 30 and ds[TOPO:].sum() == 0, "pista/carro so no cabecalho")

print("\n%d ok, %d falha(s)" % (ok, len(falhas)))
sys.exit(1 if falhas else 0)
