<p align="center"><img src="docs/imagens/wolfxracing-logo.png" alt="WolfxRacing" width="340"></p>

# WolfxRacing Overlay para Le Mans Ultimate

Overlay gratuito e de código aberto para **Le Mans Ultimate (LMU)** no Windows, com **23 janelas** independentes, **dash para o Simagic MagicDash 4** (SimHub) e **perfil de Stream Deck XL**.

![Visão geral do overlay](docs/imagens/overlay_visao_geral.png)

> Projeto da comunidade, sem vínculo com à Motorsport Games, Studio 397 ou ACO, Simagic, SimHub ou Elgato. Marcas pertencem aos seus donos. O overlay **não injeta código no jogo**: lê apenas a telemetria que o próprio jogo disponibiliza.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| [`overlay/`](overlay) | O overlay (Python + PySide6): 23 janelas, perfis, atalhos globais, testes automáticos |
| [`dash/`](dash) | Dash **MagicDash 4** nos estilos **Glass Fumê** e **Sport** (`.simhubdash`, 3 telas, 800x480) + ferramentas para gerar/alterar |
| [`streamdeck/`](streamdeck) | Perfil para **Stream Deck XL**, biblioteca de ícones e gerador |
| [`docs/`](docs) | Manual, guia do dash, guia do Stream Deck, arquitetura e histórico |

## Novidades da 1.8.4

**Coach** com barra de distância até o ponto de freada da referência; **Curvas** com a análise da última curva (tempo ganho ou perdido no trecho, diferença de velocidade no ápice e traçado de velocidade contra a sua passagem mais rápida); **Setores** em cartões, com o último setor concluído em destaque e pista e carro no cabeçalho. Quem já usa o overlay recebe a barra do Coach e a análise das Curvas **desligadas** (ligue em *Central > Personalizar > Elementos*). Validada com testes automáticos e dados simulados; o teste em simulador real e com Stream Deck físico da 1.8.4 está pendente. Detalhes no [CHANGELOG](CHANGELOG.md).

<p>
<img src="docs/imagens/overlay_coach.png" alt="Coach com a barra de distância até a freada" width="32%">
<img src="docs/imagens/overlay_curvas.png" alt="Curvas com a análise da última curva" width="32%">
<img src="docs/imagens/overlay_setores.png" alt="Setores em cartões" width="27%">
</p>

## Novidades da 1.8.0

**Multi-idioma** (Português, English, Español, Deutsch, Français e Italiano; automático pelo Windows, troca em *Central > Aparência e sistema* e no menu da bandeja), **Coach** com % de freio, trail braking e janela **Pedais do Coach**, **Calendário de corridas** (importa o PDF *Season Schedule* do iRacing), **Calculadora de FOV**, **Digiflag**, **Alerta de ultrapassagem**, **Mapa de vazão e Eficiência por marcha**, **Energia híbrida**, **Tempo da sessão**, **Danos** estimados, daltonismo e atalhos novos. Detalhes por build no [CHANGELOG](CHANGELOG.md) e no [manual](docs/MANUAL.md). Validado com testes automáticos e dados simulados; a validação em corrida real segue em andamento.

## Novidades da 1.6.0

**Central de configurações** (janela única para ligar/desligar painéis, ajustar aparência e atalhos), **Último contato**, **Entrada do pit**, minimapa rotativo mais fluido e janelas automáticas de bandeiras, tráfego e auxiliar.

![Central de configurações](docs/imagens/central_inicio.png)

![Janelas novas](docs/imagens/overlay_novos_1_6.png)

## Estilos visuais: Glass Fumê e Sport

O overlay e o dash têm dois estilos. **Glass Fumê** (novo, padrão) é um vidro escuro translucido, com reflexo suave e bordas finas; **Sport** usa fibra de carbono e detalhes vermelhos. Os dois têm a **tipografia esportiva** (texto itálico, Sui Generis nos títulos). No overlay, troque em *bandeja > Estilo Glass Fumê / Estilo Sport*. No dash, importe o arquivo `Glass` ou `Sport`.

![Overlay em Glass Fumê](docs/imagens/estilo_glass_overlay.png)

### Dash MagicDash 4 Glass Fumê

![Dash Glass Fumê](docs/imagens/dash_glass_visao_geral.png)

### Dash MagicDash 4 Sport

![Dash Sport](docs/imagens/dash_visao_geral.png)

## Início rápido

> Baixou o zip? Leia primeiro o **COMECE_AQUI.txt** (texto simples, 2 minutos).

1. Baixe o `.zip` da página de [Releases](../../releases) e extraia dentro de `C:\WolfxRacing` (o zip cria a pasta `wolfxracing-overlay-lmu`; recomendado; o perfil do Stream Deck assume este caminho, mas dá para ajustar).
2. Dê duplo clique em **`overlay\instalar_lmu.bat`** (uma vez) e depois em **`overlay\testar_demo_lmu.bat`** para ver o overlay funcionando com dados simulados.
3. Configure o jogo e abra o overlay com **`overlay\iniciar_overlay_lmu.bat`**.
4. Dash: dê duplo clique em `dash\MagicDash4 LMU Glass.simhubdash` (ou `...Sport.simhubdash`; o SimHub importa).
5. Stream Deck (opcional): importe `streamdeck\Overlay LMU.streamDeckProfile`.

> **Sem Python?** A release traz também o `WolfxRacing_LMU_vX.Y.Z_EXE.zip` (versão EXE): extraia e abra o `.exe`, sem instalar nada. O Windows pode avisar (SmartScreen) porque o EXE não tem assinatura paga: "Mais informações" > "Executar assim mesmo".

Passo a passo completo e com prints: **[docs/MANUAL.md](docs/MANUAL.md)**.

## Requisitos

- Windows 10/11 (64 bits).
- Python **3.12** (64 bits) com `PySide6-Essentials` (o `instalar_lmu.bat` faz isso), **ou** a versão EXE, que dispensa o Python. Não precisa de plugin nem DLL: o overlay lê a memória compartilhada do jogo (a biblioteca `pyLMUSharedMemory` já vem no pacote).
- LMU com **Settings > Gameplay > Enable Plugins** ligado e vídeo em **Window** ou **Borderless** (não *Fullscreen*).
- Dash: SimHub (testado com 9.x) e um Simagic MagicDash 4 (ou qualquer tela 800x480 do SimHub).
- Stream Deck: modelo XL (32 teclas).

## Documentação

- [Manual do usuário](docs/MANUAL.md) · [Dash](docs/DASH.md) · [Stream Deck](docs/STREAMDECK.md)
- [Arquitetura (para quem quer contribuir)](docs/ARQUITETURA.md) · [Como contribuir](CONTRIBUTING.md) · [Histórico de versões](CHANGELOG.md)
- [Histórico do desenvolvimento](docs/historico)

## Contribuindo

Melhorias são muito bem-vindas: abra uma *Issue* com o problema ou a ideia, ou envie um *Pull Request*. Leia o [CONTRIBUTING](CONTRIBUTING.md) (como rodar os testes, padrões e o que **não** incluir, como logos de marcas).

## Licença

[MIT](LICENSE). Componentes de terceiros e avisos em [NOTICE.md](NOTICE.md).

---
**English summary:** free, open-source overlay for Le Mans Ultimate (LMU) (Windows, Python/PySide6) with 12 windows, a SimHub dash for the Simagic MagicDash 4 and a Stream Deck XL profile. Documentation is in Brazilian Portuguese; contributions in English or Portuguese are welcome.
