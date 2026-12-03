# -*- coding: utf-8 -*-
"""1.8.4: novo layout da janela de Setores (cartoes): ordem de volta corrida com o setor ao vivo embaixo, cor do rotulo pelo
resultado (verde/vermelho/roxo), cartao MELHOR/ULTIMA/OTIMA, tamanhos por numero de setores e itens desligaveis."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI))
import numpy as np
import overlay_iracing as o
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
app = QApplication.instance() or QApplication([]); o.salvar_config = lambda c_: None
ok, falhas = 0, []
def confere(c, m):
    global ok
    if c: ok += 1
    else: falhas.append(m); print("FALHA", m)
J = o.JanelaSetores
L = lambda vivo, n=3: [{"tempo": 30.0 + k, "delta": 0.1, "roxo": False, "ao_vivo": k == vivo} for k in range(n)]
confere(J.ordem_linhas(L(0)) == [1, 2, 0], "ao vivo S1: S2, S3, S1 (como na foto)")
confere(J.ordem_linhas(L(1)) == [2, 0, 1] and J.ordem_linhas(L(2)) == [0, 1, 2], "ao vivo S2 e S3")
confere(J.ordem_linhas(L(None)) == [0, 1, 2], "sem ao vivo: S1, S2, S3")
confere(J.ordem_linhas(L(3, 7)) == [4, 5, 6, 0, 1, 2, 3], "7 setores")
confere(J.altura_para(3) == 234 and J.altura_para(7) == 354, "alturas: 3 setores = 234, 7 = 354")
cfg = o.carregar_config(); cfg["travado"] = True
st = {"n": 3, "linhas": [{"tempo": 6.207, "delta": 0.2, "roxo": False, "ao_vivo": True}, {"tempo": 37.89, "delta": 1.998, "roxo": False, "ao_vivo": False},
                         {"tempo": 28.339, "delta": -0.686, "roxo": False, "ao_vivo": False}],
      "ultima": {"tempo": 95.134, "delta": 0.0, "roxo": False}, "melhor": 95.134, "otima": 91.033, "pista": "Spa", "carro": "GT3"}
def arr(j):
    im = j.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    return np.frombuffer(im.constBits(), dtype=np.uint8).reshape(im.height(), im.bytesPerLine() // 4, 4)[:, :im.width()].astype(int)
j = J(dict(cfg)); j.atualizar({"conectado": True, "setores": st}); app.processEvents()
confere(j.tamanho() == (300, 234), f"tamanho 300 x 234 ({j.tamanho()})")
a = arr(j)
def cor_rotulo(pos):
    y = J.TOPO + pos * J.H_LINHA + J.H_LINHA // 2
    px = a[y, 10]
    return int(px[2]), int(px[1]), int(px[0])
r, g, b = cor_rotulo(0)
confere(r > g + 40, f"1a linha (S2, +1,998): rotulo avermelhado {r, g, b}")
r, g, b = cor_rotulo(1)
confere(g > r + 20, f"2a linha (S3, -0,686): rotulo esverdeado {r, g, b}")
st2 = dict(st, linhas=[dict(x) for x in st["linhas"]]); st2["linhas"][2]["roxo"] = True
j.atualizar({"conectado": True, "setores": st2}); app.processEvents(); a = arr(j)
r, g, b = cor_rotulo(1)
confere(b > g + 30 and r > g, f"setor roxo: rotulo roxo {r, g, b}")
c2 = dict(cfg); c2["elementos_setores"] = {"resumo": False}
j2 = J(c2); j2.atualizar({"conectado": True, "setores": st}); app.processEvents()
confere(j2.tamanho() == (300, 234 - J.H_RESUMO), "resumo desligado: janela encolhe")
st7 = dict(st, n=7, linhas=L(4, 7))
j.atualizar({"conectado": True, "setores": st7}); app.processEvents()
confere(j.tamanho() == (300, 354) and not j.grab().toImage().isNull(), "7 setores: janela cresce")
j.atualizar({"conectado": True, "setores": dict(st, ultima=None, melhor=None, otima=None)}); app.processEvents()
confere(not j.grab().toImage().isNull(), "sem melhor/ultima/otima: desenha sem erro")
j.atualizar({"conectado": True, "setores": None}); app.processEvents()
confere(not j.grab().toImage().isNull(), "sem dados de setores: mensagem")
print("\n%d ok, %d falha(s)" % (ok, len(falhas)))
sys.exit(1 if falhas else 0)
