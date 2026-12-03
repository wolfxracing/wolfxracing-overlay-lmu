# -*- coding: utf-8 -*-
"""
Velocidade minima por curva (v1.4.0) - logica pura, sem Qt e sem depender do jogo.

Como funciona
  1. A cada amostra (posicao na volta 0..1, velocidade em km/h, volante em graus) o analisador guarda a MENOR
     velocidade vista em cada um de 1000 trechos da volta, e o volante nesse ponto.
  2. Quando a primeira volta valida termina, as curvas sao achadas no perfil de velocidade: cada queda de velocidade
     seguida de recuperacao e uma curva (C1, C2... a partir da linha de chegada). As tres primeiras voltas validas
     refinam esse mapa (vale o da volta mais rapida); depois ele congela.
  3. Para cada curva: MIN = menor velocidade da volta; BEST = melhor MIN ja visto naquela curva (melhor passagem);
     DELTA = MIN - BEST das voltas anteriores (positivo = mais rapido que a sua melhor passagem).
  4. Volta valida = sem boxes, sem sair da pista, sem parar, cobertura quase completa e sem ser muito mais lenta que
     a melhor. Voltas invalidas nao entram no BEST.

Tudo vem do carro (velocidade, volante, posicao): nada e estimado; o mapa de curvas e inferido do perfil de velocidade.
"""
import math

BINS = 1000
VOLTAS_PARA_CONGELAR = 3
PONTOS_TRACO = 48                 # 1.8.4: pontos do traco de velocidade enviado para a janela (analise da curva)
FALTA_MAX_TRACO = 0.25            # (traco_preenchido, mantida por compatibilidade; a analise usa traco_confiavel)
# build be (auditoria P2.2): politica de cobertura da analise da curva - a MESMA para a referencia e para a passagem atual
COBERTURA_FALTA_MAX = 0.10        # no maximo 10 % dos trechos da curva sem medida
LACUNA_MAX_M = 15.0               # maior lacuna SEGUIDA que ainda pode ser interpolada (metros reais; build bf)
# build bf (P3): os tres limites sao conservadores e AINDA DEPENDEM DE CALIBRACAO com telemetria real (nao houve teste em simulador).
APICE_MEDIDO_M = 30.0             # perto do apice (+-30 m do centro da curva) todos os trechos tem de ser medidos


def avaliar_traco(vmin, curva, comprimento, bins=BINS):
    """build bf: diagnostico do traco de uma curva, com as mesmas regras de traco_confiavel. Devolve um dicionario:
    motivo (None = confiavel; "pontas" | "invalido" | "cobertura" | "lacuna" | "apice"), faltam (amostras sem medida, que serao
    interpoladas), maior_lacuna_m (maior lacuna SEGUIDA em metros = amostras seguidas x tamanho do trecho) e dx_m (tamanho do trecho).
    A lacuna e medida em METROS reais: numa pista de 20 km com 1000 trechos, UMA amostra ausente ja e uma lacuna de 20 m (> 15 m).
    Os limites (COBERTURA_FALTA_MAX, LACUNA_MAX_M, APICE_MEDIDO_M) sao conservadores e ainda dependem de calibracao com telemetria real."""
    ini, fim = curva["ini"], curva["fim"]
    trecho = list(vmin[ini:fim + 1])
    dx = (comprimento if _finito(comprimento) and comprimento > 0 else 4000.0) / float(bins)
    faltam, seguidas, maior = 0, 0, 0
    for v in trecho:
        if v is None:
            faltam += 1
            seguidas += 1
            maior = max(maior, seguidas)
        else:
            seguidas = 0
    d = {"motivo": None, "faltam": faltam, "maior_lacuna_m": maior * dx, "dx_m": dx}
    if len(trecho) < 2 or trecho[0] is None or trecho[-1] is None:
        d["motivo"] = "pontas"
    elif any(v is not None and not _finito(v) for v in trecho):
        d["motivo"] = "invalido"
    elif faltam > COBERTURA_FALTA_MAX * len(trecho):
        d["motivo"] = "cobertura"
    elif maior * dx > LACUNA_MAX_M + 1e-9:                     # build bf (P2.1): distancia fisica real (antes: max(1, ...) amostras)
        d["motivo"] = "lacuna"
    else:
        raio = int(math.ceil(APICE_MEDIDO_M / dx))
        centro = curva.get("centro", (ini + fim) // 2)
        if any(vmin[i] is None for i in range(max(ini, centro - raio), min(fim, centro + raio) + 1)):
            d["motivo"] = "apice"
    return d


def traco_confiavel(vmin, curva, comprimento, bins=BINS):
    """build be: velocidade de cada trecho da curva, ou None se a estimativa nao for confiavel. Devolve (traco, estimado).
    Regras (iguais para referencia e passagem): pontas medidas; no maximo COBERTURA_FALTA_MAX sem medida; nenhuma lacuna seguida
    maior que LACUNA_MAX_M METROS (build bf: amostras seguidas x tamanho do trecho); nenhum trecho sem medida a menos de
    APICE_MEDIDO_M do centro da curva. Lacunas que passam nas regras sao interpoladas e o resultado sai marcado como estimado
    (nunca como medicao exata). Diagnostico detalhado (quantas amostras interpoladas, maior lacuna): avaliar_traco."""
    d = avaliar_traco(vmin, curva, comprimento, bins)
    if d["motivo"] is not None:
        return None, False
    ini, fim = curva["ini"], curva["fim"]
    if d["faltam"] == 0:
        return [float(v) for v in vmin[ini:fim + 1]], False
    return traco_preenchido(vmin, ini, fim), True


def tempo_no_trecho(vel_kmh, comprimento, bins=BINS):
    """Tempo (s) para percorrer os trechos com essas velocidades (km/h): soma de distancia / velocidade de cada trecho.
    Vem so da velocidade medida do carro em cada trecho. None se faltar velocidade valida."""
    if not vel_kmh:
        return None
    dx = comprimento / float(bins)
    t = 0.0
    for v in vel_kmh:
        if v is None or not _finito(v) or v < 5.0:
            return None
        t += dx / (v / 3.6)
    return t


def traco_preenchido(vmin, ini, fim):
    """Velocidade de cada trecho da curva; lacunas curtas preenchidas por interpolacao linear entre trechos medidos.
    None se faltar mais que FALTA_MAX_TRACO ou se faltar a ponta."""
    trecho = list(vmin[ini:fim + 1])
    if not trecho:
        return None
    faltam = sum(1 for v in trecho if v is None)
    if faltam > FALTA_MAX_TRACO * len(trecho) or trecho[0] is None or trecho[-1] is None:
        return None
    i = 0
    while i < len(trecho):
        if trecho[i] is None:
            j = i
            while trecho[j] is None:
                j += 1
            a, b = trecho[i - 1], trecho[j]
            for k in range(i, j):
                trecho[k] = a + (b - a) * (k - i + 1) / (j - i + 1)
            i = j
        i += 1
    return trecho


def reamostrar(valores, n=PONTOS_TRACO):
    if not valores:
        return []
    if len(valores) == 1:
        return [float(valores[0])] * n
    saida = []
    for k in range(n):
        x = k * (len(valores) - 1) / (n - 1)
        i = int(x)
        f = x - i
        b = valores[min(i + 1, len(valores) - 1)]
        saida.append(round(valores[i] + (b - valores[i]) * f, 2))
    return saida


def _finito(v):
    if v is None or not isinstance(v, (int, float)):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:                 # build bf (auditoria da bf): inteiro grande demais para float (10**500) = nao finito
        return False


def preencher(perfil, max_faltando=0.08):
    """Completa os trechos sem amostra por interpolacao linear. Devolve None se faltar mais que max_faltando."""
    faltam = sum(1 for v in perfil if v is None)
    if faltam > max_faltando * len(perfil) or faltam == len(perfil):
        return None
    out = list(perfil)
    n = len(out)
    i = 0
    while i < n:
        if out[i] is None:
            j = i
            while j < n and out[j] is None:
                j += 1
            esq = out[i - 1] if i > 0 else None
            dir_ = out[j] if j < n else None
            for k in range(i, j):
                if esq is None:
                    out[k] = dir_
                elif dir_ is None:
                    out[k] = esq
                else:
                    f = (k - i + 1) / (j - i + 1)
                    out[k] = esq + (dir_ - esq) * f
            i = j
        else:
            i += 1
    return out


def _suavizar(v, janela):
    n = len(v)
    r = max(0, janela // 2)
    acum = [0.0]
    for x in v:
        acum.append(acum[-1] + x)
    out = []
    for i in range(n):
        a, b = max(0, i - r), min(n, i + r + 1)
        out.append((acum[b] - acum[a]) / (b - a))
    return out


def detectar_curvas(perfil, comprimento=4000.0, queda_min=None):
    """Acha as curvas no perfil de velocidade (lista de BINS valores km/h, ja preenchida).
    Devolve [{"centro": bin, "ini": bin, "fim": bin}], em ordem de volta."""
    n = len(perfil)
    comp = comprimento if _finito(comprimento) and comprimento > 300.0 else 4000.0
    m2b = n / comp                                        # metros -> trechos
    suave = _suavizar(perfil, max(3, int(round(40.0 * m2b)) | 1))
    vmax = max(suave)
    queda = queda_min if queda_min is not None else max(12.0, 0.06 * vmax)
    meia = max(4, int(round(120.0 * m2b)))                # um minimo local vale dentro de +-120 m
    busca = max(meia * 2, int(round(500.0 * m2b)))        # a queda e medida ate 500 m de cada lado
    candidatos = []
    for i in range(n):
        a, b = max(0, i - meia), min(n, i + meia + 1)
        menor = min(suave[a:b])
        if suave[i] != menor or suave.index(menor, a, b) != i:
            continue
        esq = max(suave[max(0, i - busca):i + 1])
        dir_ = max(suave[i:min(n, i + busca + 1)])
        # nas pontas da volta so exige a queda do lado que existe (a curva pode cruzar a linha de chegada)
        if i - busca < 0:
            esq = dir_
        if i + busca >= n:
            dir_ = esq
        if min(esq, dir_) - suave[i] >= queda:
            candidatos.append(i)
    juntar = max(3, int(round(70.0 * m2b)))
    curvas = []
    for i in candidatos:
        if curvas and i - curvas[-1] < juntar:
            if suave[i] < suave[curvas[-1]]:
                curvas[-1] = i
        else:
            curvas.append(i)
    saida = []
    largura = max(4, int(round(200.0 * m2b)))
    for k, c in enumerate(curvas):
        ant = curvas[k - 1] if k > 0 else None
        prox = curvas[k + 1] if k + 1 < len(curvas) else None
        ini = c - largura if ant is None else max(c - largura, (ant + c) // 2)
        fim = c + largura if prox is None else min(c + largura, (c + prox) // 2)
        saida.append({"centro": c, "ini": max(0, ini), "fim": min(n - 1, fim)})
    return saida


class AnalisadorCurvas:
    def __init__(self, bins=BINS):
        self.bins = bins
        self.resetar()

    # ---- estado -------------------------------------------------------------------------------------------------
    def resetar(self):
        self.curvas = []                  # [{"centro","ini","fim"}]
        self.melhor = []                  # melhor MIN por curva (None = ainda sem passagem)
        self.voltas_validas = 0
        self.congelado = False
        self._ref_media = None            # media de velocidade da volta usada para achar as curvas
        self._melhor_media = None
        self.comprimento = 4000.0
        self.ultima = None                # ultima curva concluida (dict)
        self.ref_curva = []               # 1.8.4: por curva, a passagem MAIS RAPIDA (tempo no trecho) das voltas validas: {"t", "traco"}
        self.analise = None               # 1.8.4: analise da ultima curva concluida contra essa passagem
        self.volta_anterior = None        # resumo da ultima volta valida
        self._zerar_volta()
        self._ultimo_bin = None

    def _zerar_volta(self):
        self._vmin = [None] * self.bins
        self._ang = [0.0] * self.bins
        self._invalida = False
        self._prox = 0
        self._vivas = []

    # ---- entrada ------------------------------------------------------------------------------------------------
    def atualizar(self, pct, vel_kmh, volante=0.0, valido=True, comprimento=None):
        """Uma amostra. Devolve o dicionario para a janela (ou None sem posicao)."""
        if _finito(comprimento) and comprimento > 300.0:
            self.comprimento = float(comprimento)
        if not _finito(pct) or not _finito(vel_kmh):
            return self.resumo()
        pct = pct - math.floor(pct)
        b = min(self.bins - 1, max(0, int(pct * self.bins)))
        ant = self._ultimo_bin
        if ant is not None:
            if ant > 0.8 * self.bins and b < 0.2 * self.bins:
                self._fechar_volta()                                  # cruzou a linha de chegada
            elif b < ant - 0.1 * self.bins:
                self._zerar_volta()                                   # voltou no tempo (reset, replay): descarta a volta
            elif b > ant + 0.1 * self.bins:
                self._invalida = True                                 # salto para frente (teleporte, saida dos boxes)
        self._ultimo_bin = b
        if not valido:
            self._invalida = True
        if vel_kmh < 10.0 and b > 5:
            self._invalida = True                                     # parou na pista
        atual = self._vmin[b]
        if atual is None or vel_kmh < atual:
            self._vmin[b] = float(vel_kmh)
            self._ang[b] = float(volante) if _finito(volante) else 0.0
        self._avancar(b)
        return self.resumo()

    # ---- voltas e curvas ----------------------------------------------------------------------------------------
    def _minimo_na_curva(self, vmin, ang, c):
        melhor_i, melhor_v = None, None
        for i in range(c["ini"], c["fim"] + 1):
            v = vmin[i]
            if v is not None and (melhor_v is None or v < melhor_v):
                melhor_i, melhor_v = i, v
        if melhor_i is None:
            return None, 0.0
        return melhor_v, ang[melhor_i]

    def _avancar(self, b):
        """Fecha, durante a volta, as curvas que o carro acabou de passar."""
        while self._prox < len(self.curvas) and b > self.curvas[self._prox]["fim"]:
            k = self._prox
            self._prox += 1
            v, a = self._minimo_na_curva(self._vmin, self._ang, self.curvas[k])
            if v is None:
                continue
            res = self._montar(k, v, a)
            an = self._analisar(k)
            res["analise"] = an
            self.analise = an                  # build be (P2.1): sempre a analise DESTA curva (indisponivel = sem grafico/delta)
            self._vivas.append(res)
            self.ultima = res

    def _analisar(self, k):
        """1.8.4: tempo e velocidade desta passagem pela curva contra a sua passagem mais rapida (voltas validas anteriores).
        dt > 0 = mais lento. build be: sempre devolve a analise da curva k; sem referencia ou sem cobertura confiavel ela vem
        indisponivel ({"n", "motivo": "sem_referencia" | "amostras", "dt": None}), sem grafico e sem delta."""
        c = self.curvas[k]
        ref = self.ref_curva[k] if k < len(self.ref_curva) else None
        if ref is None:
            return {"n": k + 1, "motivo": "sem_referencia", "dt": None}
        traco, estimado = traco_confiavel(self._vmin, c, self.comprimento, self.bins)
        t = tempo_no_trecho(traco, self.comprimento, self.bins) if traco else None
        if t is None:
            return {"n": k + 1, "motivo": "amostras", "dt": None}
        interp = avaliar_traco(self._vmin, c, self.comprimento, self.bins)["faltam"]       # build bf (P3)
        if len(traco) != len(ref["traco"]):
            return {"n": k + 1, "motivo": "sem_referencia", "dt": None}
        return {"n": k + 1, "dt": round(t - ref["t"], 3), "dif_apice": round(min(traco) - min(ref["traco"]), 1),
                "atual": reamostrar(traco), "ref": reamostrar(ref["traco"]),
                "estimado": bool(estimado or ref.get("estimado")),
                "interpoladas": {"atual": interp, "ref": ref.get("interpoladas", 0)}}      # build bf (P3): amostras interpoladas

    def _montar(self, k, v, a):
        melhor = self.melhor[k] if k < len(self.melhor) else None
        return {"n": k + 1, "min": v, "best": melhor, "delta": None if melhor is None else v - melhor, "volante": a}

    def _fechar_volta(self):
        vmin, ang = self._vmin, self._ang
        perfil = preencher(vmin)
        valida = (not self._invalida) and perfil is not None
        media = (sum(perfil) / len(perfil)) if perfil else None
        if valida and self._melhor_media is not None and media < 0.85 * self._melhor_media:
            valida = False                                            # volta muito lenta (rodada, bandeira): nao conta
        if valida:
            self.voltas_validas += 1
            self._melhor_media = media if self._melhor_media is None else max(self._melhor_media, media)
            self._registrar(perfil, vmin, ang, media)
        self._zerar_volta()

    def _registrar(self, perfil, vmin, ang, media):
        if not self.congelado and (not self.curvas or (self._ref_media is not None and media > self._ref_media)):
            novas = detectar_curvas(perfil, self.comprimento)
            if novas:
                self._adotar(novas)
                self._ref_media = media
        if self.voltas_validas >= VOLTAS_PARA_CONGELAR and self.curvas:
            self.congelado = True
        if not self.curvas:
            return
        res = []
        for k, c in enumerate(self.curvas):
            v, a = self._minimo_na_curva(perfil, ang, c)
            if v is None:
                continue
            res.append(self._montar(k, v, a))
        while len(self.ref_curva) < len(self.curvas):
            self.ref_curva.append(None)
        for k, c in enumerate(self.curvas):                            # 1.8.4: passagem mais rapida de cada curva (analise da curva)
            traco, estimado = traco_confiavel(vmin, c, self.comprimento, self.bins)     # build be: mesmo criterio da passagem atual
            t = tempo_no_trecho(traco, self.comprimento, self.bins) if traco else None
            if t is not None and (self.ref_curva[k] is None or t < self.ref_curva[k]["t"]):
                self.ref_curva[k] = {"t": t, "traco": [float(v) for v in traco], "estimado": estimado,
                                     "interpoladas": avaliar_traco(vmin, c, self.comprimento, self.bins)["faltam"]}   # build bf (P3)
        for r in res:                                                 # so agora entram no BEST (compara-se com o anterior)
            k = r["n"] - 1
            if self.melhor[k] is None or r["min"] > self.melhor[k]:
                self.melhor[k] = r["min"]
        comparaveis = [r["delta"] for r in res if r["delta"] is not None]
        if comparaveis:
            pior = min((r for r in res if r["delta"] is not None), key=lambda r: r["delta"])
            self.volta_anterior = {"perda": -sum(d for d in comparaveis if d < 0), "ganho": sum(d for d in comparaveis if d > 0),
                                   "pior_n": pior["n"] if pior["delta"] < 0 else None,
                                   "pior_delta": pior["delta"] if pior["delta"] < 0 else None}
        else:
            self.volta_anterior = None

    def _adotar(self, novas):
        """Troca o mapa de curvas aproveitando o BEST das curvas que continuam no mesmo lugar."""
        antigas, melhor_antigo, ref_antiga = self.curvas, self.melhor, self.ref_curva
        tol = max(4, int(round(60.0 * self.bins / self.comprimento)))
        novo_melhor, nova_ref = [], []
        for c in novas:
            herdado, ref = None, None
            for j, a in enumerate(antigas):
                if abs(a["centro"] - c["centro"]) <= tol and j < len(melhor_antigo):
                    herdado = melhor_antigo[j]
                    if (a["ini"], a["fim"]) == (c["ini"], c["fim"]) and j < len(ref_antiga):
                        ref = ref_antiga[j]                     # o traco so vale para o mesmo trecho
                    break
            novo_melhor.append(herdado)
            nova_ref.append(ref)
        self.curvas, self.melhor, self.ref_curva = novas, novo_melhor, nova_ref
        self.ultima = None
        self.analise = None

    # ---- saida --------------------------------------------------------------------------------------------------
    def resumo(self, linhas=8):
        if not self.curvas:
            return {"estado": "aprendendo", "voltas_validas": self.voltas_validas, "n": 0, "ultima": None,
                    "lista": [], "volta_anterior": None, "analise": None}
        an = self.analise
        if not (an and self.ultima and an.get("n") == self.ultima.get("n")):
            an = None                                                 # build be (P2.1): nunca a analise de outra curva
        return {"estado": "ok", "voltas_validas": self.voltas_validas, "n": len(self.curvas), "ultima": self.ultima,
                "lista": list(self._vivas[-linhas:]), "volta_anterior": self.volta_anterior, "analise": an}
