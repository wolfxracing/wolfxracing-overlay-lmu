# -*- coding: utf-8 -*-
"""1.8.4: barra de distancia ate o ponto de freada da referencia, dentro da janela do Coach.
Confere: fracao (longe/perto/freando/sem zona/valores invalidos), desenho proporcional a distancia, cor de freada x tirada,
item desligavel pela Central (a janela encolhe e o resto sobe) e que o resto do Coach continua no mesmo lugar relativo."""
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

J = o.JanelaCoach
F = J.fracao_barra
confere(F(None) == 0.0 and F({}) == 0.0, "sem proxima zona: barra vazia")
confere(F({"dist_m": 320, "fase": "livre"}) == 0.0 and F({"dist_m": 250, "fase": "adiante"}) == 0.0, "a 250 m ou mais: barra vazia")
confere(abs(F({"dist_m": 200, "fase": "adiante"}) - 0.2) < 1e-9 and abs(F({"dist_m": 50, "fase": "adiante"}) - 0.8) < 1e-9, "200 m = 20 %, 50 m = 80 %")
confere(F({"dist_m": 0, "fase": "adiante"}) == 1.0 and F({"dist_m": 0, "fase": "freando"}) == 1.0 and F({"dist_m": 120, "fase": "freando"}) == 1.0, "no ponto / freando: cheia")
confere(F({"dist_m": None}) == 0.0 and F({"dist_m": "x"}) == 0.0 and F({"dist_m": float("nan")}) == 0.0 and F({"dist_m": -5}) == 1.0, "valores invalidos nao quebram")
confere([F({"dist_m": d}) for d in (240, 180, 120, 60, 10)] == sorted(F({"dist_m": d}) for d in (240, 180, 120, 60, 10)), "a barra so cresce conforme se aproxima")

cfg = o.carregar_config(); cfg["travado"] = True
def imagem(mud, off=()):
    c = J._exemplo(); c["proxima"].update(mud)
    c2 = dict(cfg); c2["elementos_coach"] = {e: False for e in off}
    j = J(c2); j.atualizar({"conectado": True, "coach": c}); app.processEvents()
    im = j.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    a = np.frombuffer(im.constBits(), dtype=np.uint8).reshape(im.height(), im.bytesPerLine() // 4, 4)[:, :im.width()].astype(int)
    return j, a
def preenchido(a, cor="vermelho"):
    """Largura (px) da parte cheia da barra na linha do meio (y = 116, escala 1)."""
    linha = a[116, 14:346]
    b, g, r = linha[:, 0], linha[:, 1], linha[:, 2]
    if cor == "vermelho":
        cheio = (r > 130) & (g < 90) & (b < 70)
    else:
        cheio = (r > 130) & (g > 90) & (b < 80)
    idx = np.where(cheio)[0]
    return 0 if idx.size == 0 else int(idx.max()) + 1
j, a = imagem({"dist_m": 320, "fase": "livre", "contagem": None})
confere(j.tamanho() == (360, 272), f"janela com a barra: 360 x 272 ({j.tamanho()})")
confere(preenchido(a) <= 2, "longe: barra sem preenchimento")
medidas = {}
for d in (225, 175, 125, 75, 25):
    _, a = imagem({"dist_m": d, "fase": "adiante", "contagem": None})
    medidas[d] = preenchido(a)
    esperado = 332 * (250 - d) / 250
    confere(abs(medidas[d] - esperado) <= 4, f"{d} m: preenchimento {medidas[d]} px ~ {esperado:.0f} px")
confere(list(medidas.values()) == sorted(medidas.values()), f"preenchimento cresce com a aproximacao {medidas}")
_, a = imagem({"dist_m": 0, "fase": "freando", "contagem": None})
confere(preenchido(a) >= 326, "freando: barra cheia")
_, a = imagem({"dist_m": 100, "fase": "adiante", "tipo": "tirada", "contagem": None})
confere(preenchido(a, "amarelo") > 150 and preenchido(a, "vermelho") <= 2, "tirada de pe: barra amarela, nao vermelha")
_, a = imagem({"dist_m": 100, "fase": "adiante", "contagem": None})
confere(preenchido(a, "vermelho") > 150, "freada: barra vermelha")
# desligavel: some e a janela encolhe 34 px; o delta sobe junto
j2, a2 = imagem({"dist_m": 100, "fase": "adiante", "contagem": None}, off=("barra",))
confere(j2.tamanho() == (360, 238), f"barra desligada: janela volta a 360 x 238 ({j2.tamanho()})")
confere(preenchido(a2) <= 2 or a2.shape[0] == 238, "barra desligada: nada desenhado")
confere("barra" in dict(J.ELEMENTOS) and dict(J.ELEMENTOS)["barra"] == "Barra de distância até a freada", "item na Central")
import ov_i18n
for lg in ("en", "es", "de", "fr", "it"):
    ov_i18n.definir_idioma(lg)
    confere(ov_i18n.tr("Barra de distância até a freada") != "Barra de distância até a freada", f"rotulo traduzido ({lg})")
ov_i18n.definir_idioma("pt")
print("\n%d ok, %d falha(s)" % (ok, len(falhas)))
sys.exit(1 if falhas else 0)
