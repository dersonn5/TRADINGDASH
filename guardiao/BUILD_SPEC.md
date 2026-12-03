# Build-spec — Guardião do pregão

PRD: [SPEC_GUARDIAO.md](SPEC_GUARDIAO.md) (aprovado pelo Anderson em 03/12/2026).
Decisão de 03/12: trade de 10 pts ou menos conta para a trava (proposta do PRD §9, aprovada junto).
Regra de toda fase: o Guardião só lê o Profit e fecha programas; nunca envia, altera ou cancela ordem.

## Phase 0: Descoberta

- Goal: saber de onde vem a contagem de trades (FR-002), como ligar a gravação e o que o cockpit
  grava ao aprovar o checklist.
- Reference sections: PRD §5 (FR-002, FR-008, FR-018), §7.

- [x] TASK-001 — Decodificar o arquivo de ordens do Profit
  - Files: `guardiao/ler_ordens.py`
  - Notes: `Roteamento\<corretora>_<conta>v2.tr`, versão 3. Cada registro é uma **execução**
    (conta, id da ordem, ativo, hora da execução, quantidade, preço, lado). Formato no docstring.
  - Verify: `python -I guardiao/ler_ordens.py` em 03/12 leu 85 execuções = cabeçalho, 34 trades
    de 24/11 a 30/11, posição final zero. Conferir 1 dia contra o relatório do Profit (TASK-003).
- [ ] TASK-002 — O `.tr` é gravado na hora da execução ou só ao fechar o Profit?
  - Files: `guardiao/vigia_tr.py`
  - Notes: só `os.stat` (nunca abre o arquivo com o Profit aberto). Indício contra: em 03/12 o
    `.tr` e dezenas de outros arquivos têm a mesma hora, 11:06:22, que parece o fechamento.
    Rodar no próximo pregão: `python -I guardiao/vigia_tr.py` antes de abrir o Profit.
  - Verify: log `guardiao/dias/<data>/vigia_tr.log` com mudança até ~5 s depois de cada execução
    (caminho A) ou só no fechamento (caminho B: OCR ao vivo + `.tr` na conferência do fim do dia).
- [ ] TASK-003 — Conferir o leitor contra o relatório do Profit
  - Notes: o arquivo tem 24/11 a 30/11 e nada de 01/12 a 03/12. Falta saber se houve trade na
    prova nesses dias (se houve, o `.tr` guarda só uma janela e isso muda o desenho).
  - Verify: contagem e resultado de 1 dia iguais ao relatório de operações do Profit.
- [ ] TASK-004 — Se o caminho B: achar a área de posição/ordens executadas para o OCR
  - Notes: print da tela do Profit da prova com a boleta e a lista de ordens; testar OCR
    (Windows OCR nativo, sem custo) em 20 prints.
  - Verify: 20 de 20 prints com posição e quantidade lidas certo.
- [x] TASK-005 — NVIDIA: atalho e configuração atual
  - Notes: NVIDIA App instalada, gravação habilitada. Lido do registro (só leitura):
    gravação manual **Alt+F9**; Instant Replay liga/desliga Alt+Shift+F10, salvar Alt+F10, buffer
    de 300 s; 1920x1080 a **60 fps**; pasta **`C:\Users\Pc\Videos\NVIDIA`** (C: com 60 GB livres).
  - Ajuste manual do Anderson na NVIDIA App antes da Fase 2: pasta para o E:, 30 fps, taxa ~10 Mbps.
  - Verify: atalhos lidos em `HKCU\Software\NVIDIA Corporation\Global\ShadowPlay\NVSPCAPS`.
- [x] TASK-006 — O que o cockpit grava ao aprovar o checklist (base do FR-018)
  - Notes: `registrarTrade` (`cockpit/lib/copa-db.ts`) insere em `copa_trades` com
    `hora_entrada = agora` e `status = ABERTO`, só depois do gate. Então "entrou sem checklist" =
    execução de abertura no `.tr` sem `copa_trades.hora_entrada` da sessão da prova nos 5 min
    anteriores. O Guardião lê o Supabase com a chave pública + login do operador (RLS), com as
    credenciais num `.env` local, fora do git.
  - Verify: leitura do código (linha do insert em `copa-db.ts`).
- [x] TASK-007 — Executáveis a bloquear
  - Notes: as duas instalações usam o mesmo nome, `profitchart.exe`; distinguir pelo caminho
    (`%APPDATA%\Nelogica\Profit\` e `%APPDATA%\Nelogica\Profit_profitprova\`). BlackArrow não tem
    instalação local (bloqueio por hosts).
  - Verify: atalhos da área de trabalho e do menu Iniciar.

### Achado da Fase 0 que já serve de prova para o PRD

Lido do `.tr` (conta da prova): 24/11, 5 trades; **25/11, 18 trades**; 26/11, 4; 27/11, 5;
30/11, 2 trades com **20 contratos** no primeiro. É exatamente o que a trava do FR-003 corta.

## Phase 1: Contador, trava e interface

- Goal: FR-001 a FR-007 e FR-015 a FR-019.
- Reference sections: PRD §5 Trava e Interface; resultado da TASK-002.
- Tasks: escritas quando a TASK-002 decidir o caminho A ou B (a fonte da contagem muda a
  estrutura do contador).

## Phase 2: Gravação e disco

- Goal: FR-008 a FR-010. Depende do ajuste manual da TASK-005.

## Phase 3: Auditoria

- Goal: FR-011 a FR-014, IA local (Ollama) e `/auditar-dia` no Claude Code.
