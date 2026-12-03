# PRD — Guardião do pregão (trava + gravação + auditoria)

Status: **aprovado pelo Anderson em 03/12/2026** (v2) · Claude · tasks em [BUILD_SPEC.md](BUILD_SPEC.md)
v2: destravar com senha (decisão do Anderson, 03/12); interface = ícone na bandeja + painel
flutuante, com o cockpit web instalado como app; IA local (Ollama) proposta para a auditoria.
Sem API paga: Claude só pelo Claude Code na assinatura Pro (decisão do Anderson, 03/12).
v3 (pedido do Anderson, 03/12): Profit da prova só abre com a pré-sessão do dia fechada no
cockpit (FR-020); gravação começa sozinha quando o Profit abre, sem tecla (FR-008); Guardião e
cockpit conversam pelo Supabase (FR-021).

## 1. Problema

O plano da prova é claro (Trade System §2.2: 3 trades no dia, 2 stops encerram, 09:00–12:00,
um setup por hora), mas a execução fura: em 12/11 foram 8 operações com limite de 5; trades com
15 e 20 contratos quando o plano era 10. O Checklist do cockpit só trava quem passa por ele: a
boleta do Profit continua aberta. E o pós-pregão depende de memória: não há como saber depois se
houve paciência para esperar a varrida, ou se o stop foi para o zero antes de 1R.

## 2. Objetivo

1. Atingido o limite do dia (3 trades, ou 2 stops seguidos, ou 12:00), **as plataformas de operação
   ficam fechadas até o dia seguinte**; reabrir exige a senha.
2. Cada pregão gravado, recortado em volta de cada trade, e auditado contra os 7 passos do setup,
   com o resultado no "Fechar o dia" do cockpit.
3. Custo diário zero no uso normal: alertas por regra, auditoria por IA local.

## 3. Escopo

**Entra:**
- Programa local em Python no Windows do operador, iniciando com o sistema, em segundo plano.
- Interface local mínima (§5, FR-015 a FR-018): ícone na bandeja, painel flutuante com o estado
  do dia, notificações do Windows e voz.
- Contador de trades independente do que o operador lança (lê o Profit).
- Bloqueio do Profit (as duas instalações), da BlackArrow e dos sites de operação, até 08:30 do
  dia seguinte.
- Portão da pré-sessão: o Profit da prova só abre com a pré-sessão do dia fechada no cockpit.
- Gravação automática pelo codificador NVIDIA (começa ao abrir o Profit), recorte por trade e
  limpeza automática do disco.
- Auditoria: regras pelos números (candles + trades) e IA olhando os frames de cada trade.
- Resultado da auditoria gravado no Supabase e mostrado no cockpit.

**Não entra (anti-escopo):**
- Enviar, alterar ou cancelar ordem. Nunca. A Zero7 elimina por automação; o Guardião só lê a
  tela e fecha programas.
- Fechar o Profit com posição aberta (ver FR-005).
- Bloquear o celular (impossível pelo PC; ver §8).
- **Segundo checklist dentro do Guardião.** Os filtros pré-trade, o gate e o "Fechar o dia" já
  existem no cockpit; duplicar cria duas fontes de verdade. O Guardião abre o cockpit e lê o que
  foi lançado nele.

## 4. Entidades

- **Trade detectado:** entrada (hora, preço, lado, contratos) → saída (hora, preço) = 1 trade.
  Aumentar ou reduzir a posição sem zerar continua sendo o mesmo trade. Resultado em pontos e R$.
- **Estado do dia:** trades, stops seguidos, trava ativa (sim/não, motivo, desde quando).
  Guardado em arquivo local e no Supabase.
- **Clipe do trade:** vídeo de 10 min antes da entrada até 5 min depois da saída + frames (1 a
  cada 10 s).
- **Auditoria do trade:** os 7 passos (cumpriu / não cumpriu / sem dado), com a prova de cada um
  (preço, hora, frame).

## 5. Requisitos funcionais

**Trava**
- **FR-001** O Guardião sobe com o Windows (tarefa agendada) e se reinicia se cair.
- **FR-002** Conta os trades lendo o Profit da prova. Caminho preferido: um arquivo do próprio
  Profit com as ordens (candidato: `Roteamento\33006_...v2.tr`, a investigar na Fase 0). Plano B:
  OCR da área de posição/ordens executadas a cada 2 s.
- **FR-003** Gatilhos da trava: 3º trade encerrado; 2º stop seguido; 12:00. Os números vêm da
  conta Prova no Supabase (`max_operacoes_dia`, `max_perdas_seguidas`), não do código.
- **FR-004** Trava = fechar Profit (`profit` e `profitprova`), BlackArrow e qualquer instância que
  abrir depois, e bloquear por arquivo hosts os sites de operação da corretora e da mesa. Vale
  até 08:30 do dia seguinte.
- **FR-004a** Destravar só com a senha, definida pelo operador na instalação (guardada como hash,
  nunca em texto). Destravar fica registrado no Estado do dia e aparece na auditoria e no
  "Fechar o dia". Sugestão: anotar a senha em papel fora da mesa de operação, para que reabrir
  exija levantar e buscar.
- **FR-005** **Com posição aberta, nunca fecha.** Espera a posição zerar e fecha no mesmo segundo.
  Se o gatilho for 12:00 com posição aberta, avisa por voz e fecha ao zerar.
- **FR-006** Avisos por voz (a Dora já existe no cockpit): "2º trade feito, resta 1", "trava em
  1 minuto", "pregão encerrado".
- **FR-007** Trade aberto fora da janela do setup (ex.: continuidade às 11:10) conta como
  violação: entra no Estado do dia e na auditoria. A trava normal continua valendo.

**Gravação**
- **FR-008** **A gravação começa sozinha quando o Profit da prova abre** (depois de passar no
  FR-020) e para quando ele fecha ou às 12:05, o que vier primeiro. Sem tecla. O próprio Guardião
  grava com o ffmpeg capturando a tela (Desktop Duplication) e codificando no chip NVENC da RTX
  3070 (o mesmo codificador que a NVIDIA App usa; quase nada de processador). Grava em pedaços de
  5 minutos, o que deixa o recorte do FR-009 trivial. Confere que o arquivo está crescendo; se
  não estiver, avisa por voz. Reserva: o Guardião manda o Alt+F9 da NVIDIA App.
  Teste de 03/12: 5 s em 1920x1080, 30 fps, HEVC pelo NVENC, gravados certo.
- **FR-009** Disco (RTX 3070 grava em HEVC; o E: tem ~150 GB livres):
  - gravação do dia em 1080p, 30 fps, ~10 Mbps: ~13 GB temporários;
  - depois do pregão, recorta só os trades (10 min antes até 5 min depois) e recomprime a
    ~2 Mbps: ~1 GB por dia;
  - **apaga a gravação inteira** assim que os recortes conferem;
  - frames (1 a cada 10 s, JPEG) ficam para sempre: ~70 MB por dia;
  - clipes recomprimidos ficam 10 dias (~10 GB no máximo) e depois são apagados; clipe de trade
    com violação fica 30 dias.
- **FR-010** Se o disco tiver menos de 25 GB livres às 08:50, grava em qualidade menor e avisa.

**Auditoria**
- **FR-011** Pelos números (sem IA, custo zero): para cada trade, com os candles do cache do
  Profit e o trade detectado: janela e setup da hora; varrida antes da entrada; última varrida
  (dupla); distância do stop dentro do máximo da conta (200 pts desde 03/12); perna de 800 pts até 09:10 (RPP); preço chegou a 1R
  antes de o stop ir para o zero; resultado contra o alvo escrito.
- **FR-012** Pelos frames (IA): só o que os números não mostram — entrou antes da quebra de
  estrutura no 1 min? mexeu no stop antes de 1R? saiu antes do alvo sem motivo do plano? Resposta
  em formato fixo (JSON), com o frame de cada evidência.
- **FR-013** IA local primeiro: Ollama com um modelo de visão que caiba nos 8 GB da RTX 3070
  (candidato: `qwen2.5vl:7b`; a escolha sai do teste da Fase 3). Roda depois das 12:05, nunca
  durante o pregão (não disputa a placa com o Profit e a gravação). Custo zero.
- **FR-013a** **Sem API paga.** Claude só pelo Claude Code no VS Code, na assinatura Pro do
  operador. O Guardião deixa pronta uma pasta do dia (`guardiao/dias/AAAA-MM-DD/`) com os
  trades, o resultado do FR-011 e os frames recortados (gráfico e boleta, sem número de conta).
  Uma skill do projeto (`/auditar-dia`) lê essa pasta no Claude Code, responde as mesmas
  perguntas do FR-012 e grava o resultado no mesmo formato da IA local. Disparo manual, quando o
  operador quiser uma segunda opinião ou quando a IA local não passar no teste da Fase 3.
- **FR-014** Resultado no cockpit, no "Fechar o dia": nota de disciplina do dia, cada trade com
  os 7 passos, os frames das falhas e os destravamentos por senha.

**Interface**
- **FR-015** Ícone na bandeja do Windows com a cor do estado: verde (pode operar), amarelo (1
  trade ou 1 stop restante, ou fora da janela do setup), vermelho (travado). Clique abre o painel.
- **FR-016** Painel flutuante pequeno, sempre visível, arrastável, por cima do Profit: hora e
  setup da janela atual ("10h · só MAV"), trades e stops do dia ("2/3 · 1 stop"), contagem
  regressiva para a próxima janela ou para a trava. Pode ser escondido, não fechado.
- **FR-017** Às 08:30 (ou quando o FR-020 barrar o Profit) o Guardião abre o cockpit como app do Windows (o site instalado pelo Edge
  ou Chrome, em janela própria, sem barra do navegador) no Checklist. Pré-sessão, filtros
  pré-trade, gate e "Fechar o dia" continuam no cockpit, e funcionam também fora do PC.
- **FR-018** Trade detectado no Profit sem trade lançado e aprovado no Checklist nos 5 minutos
  anteriores conta como violação "entrou sem checklist": aviso por voz na hora e registro na
  auditoria. (A Fase 0 confirma o que o cockpit grava no Supabase ao aprovar o checklist.)
- **FR-019** Alertas durante o pregão são por regra, sem IA: hora da janela, limite chegando,
  violação, trava. Nada depende de modelo para avisar.

**Ligação com o cockpit**
- **FR-020** **Sem pré-sessão, o Profit da prova não abre.** Se o `profitchart.exe` da pasta
  `Profit_profitprova` abrir sem a pré-sessão de hoje fechada no cockpit (`copa_sessions.fechada_em`
  da conta Prova), o Guardião fecha o Profit em até 2 s, avisa por voz e notificação ("faça a
  pré-sessão") e abre o cockpit na Pré-sessão. Fechou a pré-sessão, o Profit abre normalmente.
  - Só vale antes do primeiro trade do dia. Depois dele, quem manda é a trava (FR-003/FR-004).
  - **Nunca impede abrir o Profit se a última posição conhecida não for zero** (ex.: o Profit
    caiu com trade aberto): reabrir para gerenciar a posição vem antes de qualquer regra.
  - Supabase fora do ar: bloqueia e avisa; a senha do FR-004a libera, e fica registrado.
  - O Profit original (`Nelogica\Profit`, conta real e análise) não passa por este portão; entra
    só na trava do FR-004.
- **FR-021** O Guardião grava no Supabase o estado do dia (trades contados, stops, trava, motivo,
  destravamentos) e um sinal de vida a cada 30 s. O cockpit mostra esse estado no Checklist e na
  Visão Geral, e avisa "Guardião desligado" se o sinal parar por mais de 2 minutos durante o
  pregão. Credenciais do Guardião: chave pública + login do operador (RLS), num `.env` local.

## 6. Critério de sucesso

1. Em 5 pregões seguidos, o Guardião contou exatamente os trades do relatório do Profit.
2. Em todos os dias que bateram o limite, o Profit fechou em até 5 s depois de zerar e não abriu
   mais até o dia seguinte sem a senha; em nenhum dia fechou com posição aberta.
3. O disco não cresce mais que ~1,1 GB por dia depois da limpeza.
4. A auditoria de 10 trades bate com a revisão manual do operador em pelo menos 8.
5. Custo de API no mês: zero. Nenhuma chave de API no Guardião.

## 7. Roadmap (vira build-spec com tasks e Verify depois da aprovação)

- **Fase 0 — Descoberta (1–2 dias):** formato do `.tr` do Roteamento e do `.trd` (negócios);
  atalho da NVIDIA por programa; onde o Profit mostra posição e ordens para o OCR; o que o
  cockpit grava ao aprovar o checklist. Verify: relatório com o caminho escolhido para o FR-002 e
  um trade real lido.
- **Fase 1 — Contador, trava, portão da pré-sessão e interface (1 semana):** FR-001 a FR-007 e
  FR-015 a FR-021.
  Verify: 5 pregões com contagem certa; teste da trava em simulador (Profit em conta de
  demonstração) com posição aberta e zerada; destravar com a senha certa e recusar a errada.
- **Fase 2 — Gravação e disco (2–3 dias):** FR-008 a FR-010. Verify: 3 dias seguidos, recortes
  conferidos, gravação inteira apagada, disco medido.
- **Fase 3 — Auditoria (1 semana):** FR-011 a FR-014. Verify: os mesmos 10 trades auditados pela
  IA local e pelo `/auditar-dia` no Claude Code, comparados com a revisão manual; a local fica
  como padrão se acertar 8 de 10.

## 8. Riscos e limites

- **Com senha, a trava é atrito, não muro.** Ela segura o impulso (fechar, ter de buscar a senha,
  ficar registrado no fechamento), não a decisão. O registro do destravamento é o que dá peso.
- **Celular:** com o Profit Mobile logado, a trava é furável. Deslogar/desinstalar durante a prova.
- **OCR errar a contagem** (plano B do FR-002): mitigado pela conferência com o relatório do
  Profit no fim do dia e pelos 5 pregões de teste antes de valer.
- **Atualização do Profit** pode mudar a tela ou o arquivo lido: o Guardião avisa por voz quando
  não consegue ler, e nesse caso trava ao primeiro trade (falha segura).
- **IA local de 7B lê gráfico pior que o Claude.** Por isso ela só responde perguntas fechadas
  (sim/não com o frame), os números fazem o grosso, e o teste da Fase 3 decide.
- **Frames lidos pelo Claude Code** (só no FR-013a): gráfico e boleta, recortados.
- **Limite da assinatura Pro:** auditar o dia gasta cota da sessão. Por isso o `/auditar-dia` lê
  só os frames dos trades com falha nos números, não o dia inteiro.

## 9. Decidido na aprovação

- Trade de 10 pts ou menos (que a mesa não conta) conta como trade para a trava.
