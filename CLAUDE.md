# CLAUDE.md - WolfxRacing Overlay (LMU)

Instruções para o Claude Code neste repositório. Leia inteiro antes de mexer em qualquer coisa.

## Quem é o dono e como falar com ele
- Adriano (conta GitHub `wolfxracing`). Lidera TI/Infraestrutura; **não programa**: o Claude faz todo o desenvolvimento.
- Responder sempre em **português do Brasil**, tom executivo: resumo executivo, análise objetiva, recomendação final, próximos passos. Direto, sem jargão desnecessário.
- As entregas são **auditadas de forma independente no ChatGPT**. O Adriano traz o parecer e o Claude corrige. Quando pedir "quero auditar", gerar um pacote `AUDITORIA_build<XX>_para_ChatGPT.zip` com LEIA-ME (mapa item -> arquivo e os pontos fracos declarados), patch/diff, arquivos-chave, logs de teste ligados ao commit e evidências.

## Regras que não se quebram
1. **Nunca** mesclar PR, criar tag, publicar, editar ou excluir release sem autorização expressa do Adriano na conversa.
2. **Nunca** digitar senhas, tokens ou códigos de verificação dele.
3. Não alterar cálculos de telemetria, Coach, FOV, Danos e Cronograma, nem configurações dos usuários, sem pedido explícito.
4. Ser honesto sobre o que foi testado. Toda nota de versão diz se houve teste em **simulador real** e em **Stream Deck real** (até a 1.8.4: **nenhum dos dois**).
5. Nunca afrouxar ou pular teste para ficar verde. Falha de ambiente se separa de defeito de produto, com evidência.
6. Mudanças em arquivos compartilhados entre os dois repositórios (abaixo) vão para **os dois**, iguais.

## Os dois repositórios
- `wolfxracing/wolfxracing-overlay-iracing` e `wolfxracing/wolfxracing-overlay-lmu`.
- O LMU usa o código base do iRacing: `overlay/overlay_lmu.py` faz `import overlay_iracing as base`. **`overlay/overlay_iracing.py`, `ov_*.py`, catálogos de idioma e a maior parte de `overlay/testes/` são idênticos nos dois** - copie a mudança e confira com `cmp`/`diff` antes de commitar.
- Só no iRacing: cronograma (`ov_cronograma*.py`, `importar_cronograma.py`, testes `teste_v18_cronograma*`), `teste_v14.py`, `teste_fase20.py`.
- Só no LMU: `overlay/overlay_lmu.py`, atualizador `tools/atualizador_lmu/` (+ `tools/gerar_atualizador_lmu.py`, `teste_v182_atualizador_lmu.py`, `teste_v182_trava_concorrente.py`), testes `teste_lmu*.py`.

## Estrutura
- `overlay/` - o programa (PySide6/Qt 6, Python 3.12). Entrada: `overlay_iracing.py` (iRacing) / `overlay_lmu.py` (LMU). Janelas: classes `Janela*` em `overlay_iracing.py` e `ov_v18_janelas.py`.
- Janelas usam `ELEMENTOS` (itens liga/desliga da Central) e `SECOES` ((id, y, altura): item desligado faz o resto subir e a janela encolher). Ao criar item novo, crie a seção e desloque o que vem abaixo.
- Idiomas: todo texto desenhado passa por `ov_i18n.tr`. Texto novo entra em `ov_i18n_catalogo.py` (dict `CAT`) **e** num `ov_i18n_catalogo_N.txt` (pt¦en¦es¦de¦fr¦it). Modelos: `{}` texto, `{#}` número.
- Fontes de corrida (Orbitron, Michroma, Bungee etc.) em `overlay/fontes/` com licença OFL; vão dentro do EXE. `--verificar-fontes` confere.
- `tools/` - `validar_release.py` (validador da publicação), `empacotar.py`, `inventario_release.py`, `diagnostico_fontes_qt.py`.
- `.github/workflows/testes.yml` (PR/push: Windows nativo obrigatório + offscreen com fontes do Windows + diagnóstico) e `release.yml` (publicação).

## Testes
- Rodar tudo no Windows (Qt nativo, é o resultado que vale):
  `cd overlay` e `py -3.12 rodar_todos_os_testes.py --plataforma windows --timeout 1500`
  (resumo em `overlay/logs_testes/RESUMO.txt`, com o commit testado). Um teste: `py -3.12 testes\<nome>.py`.
- Dependências de teste: `py -3.12 -m pip install --only-binary ":all:" -r overlay/requirements-teste.txt`.
- `teste_v18_itens_todos_paineis` compara o desenho padrão, pixel a pixel, com a referência CONGELADA da build au. Item visual novo: desligado, o desenho tem de continuar idêntico (veja `NOVOS_184` / `REDESENHADOS_184` no teste).
- Testes não podem depender do relógio real, do idioma da máquina nem de atalhos globais reais (já houve falhas por isso: congele o relógio, isole o idioma).
- Sem o jogo aberto, a telemetria vem do modo demo (`Telemetria(demo=True)`) e de dados sintéticos.

## Versão, build e CHANGELOG
- Versão em `overlay/overlay_iracing.py`: `VERSAO_PRODUTO` e `BUILD` (letras: ..., az, ba, bb, bc, bd...). No LMU também `VERSAO` e o menu de backup em `overlay_lmu.py`. Testes que conferem a versão: `teste_v141`, `teste_v142`, `teste_fase20` (iRacing), `teste_lmu_v12`, `teste_v182_atualizador_lmu` (LMU); `LEIA-ME*.txt`.
- `CHANGELOG.md`: entradas de build no topo (`## 1.8.4 (...)`) e um bloco `## [X.Y.Z] - data` com resumo e **"O que foi validado de fato"**. O validador exige que a tag `vX.Y.Z` bata com o primeiro `## [X.Y.Z]` e com `VERSAO_PRODUTO`.

## Fluxo de entrega
1. Branch a partir da `main`, mudança nos dois repositórios quando for compartilhada, testes no Windows.
2. PR (no começo como rascunho). CI verde nos dois.
3. Relatório da build no Projeto "SimRacing" do claude.ai (`claude/relatorio_v<versao>_build_<xx>.md`) quando o Adriano usar o chat; aqui, resumo na conversa.
4. Autorização do Adriano -> mesclar (squash) -> publicar.

## Publicação (só com autorização)
- `gh workflow run release.yml -R wolfxracing/<repo> -f tag=vX.Y.Z` (a partir da `main`; a tag nova precisa ser a ponta da `main`).
- O workflow roda a suíte obrigatória no commit da tag, monta EXE e ZIPs, confere as fontes no EXE extraído, cria rascunho, confere SHA-256 de cada anexo, confere a tag (leve ou anotada) e só então publica. Ele **nunca** exclui nem reescreve release existente: rascunho anterior da mesma tag bloqueia e exige decisão humana; release publicada nunca é reescrita (nova correção = nova versão).
- Depois: conferir release, tag -> commit e SHA-256 dos anexos; releases anteriores intactas.

## Instalação no PC do Adriano
- iRacing: `C:\Users\adria\Documents\overlay_iracing\overlay_iracing` - código do ZIP `wolfxracing-overlay-iracing-vX.Y.Z.zip` (pasta `overlay/`), com backup `backup_pre_v<versao>_<data>` dos arquivos substituídos.
- LMU: `C:\Users\adria\Documents\overlay_iracing\overlay_lmu` - `ATUALIZAR_LMU.bat "<pasta>"` do pacote `WolfxRacing_LMU_<versao>_build<XX>_atualizacao_completa.zip` (backup, reversão, trava).
- **Preservar sempre**: `config*.json`, `recordes_pessoais.json`, `pit_entradas*.json`, `cronograma.json`, `*.ini`, `amigos*.json`, `emblemas/`, `marca/`, `referencias/`, `calibracao_pneus.json`, `historico_projecoes.csv`. Conferir o SHA-256 do download contra a release antes de instalar. Ver se o overlay está fechado (fim do `overlay_log.txt`) antes de trocar arquivos.
- Iniciar: `iniciar_overlay.bat` / `iniciar_overlay_lmu.bat` (usam `pyw -3.12`). O log mostra versão e build na primeira linha.
