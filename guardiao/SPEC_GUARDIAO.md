# PRD — Guardião do pregão (trava + gravação + auditoria)

Status: **rascunho para o Anderson aprovar** · Claude · 03/12/2026
Nada de código antes da aprovação deste documento.

## 1. Problema

O plano da prova é claro (Trade System §2.2: 3 trades no dia, 2 stops encerram, 09:00–12:00,
um setup por hora), mas a execução fura: em 12/11 foram 8 operações com limite de 5; trades com
15 e 20 contratos quando o plano era 10. O Checklist do cockpit só trava quem passa por ele: a
boleta do Profit continua aberta. E o pós-pregão depende de memória: não há como saber depois se
houve paciência para esperar a varrida, ou se o stop foi para o zero antes de 1R.

## 2. Objetivo

1. Atingido o limite do dia (3 trades, ou 2 stops seguidos, ou 12:00), **as plataformas de operação
   ficam fechadas até o dia seguinte, sem senha de desbloqueio**.
2. Cada pregão gravado, recortado em volta de cada trade, e auditado contra os 7 passos do setup,
   com o resultado no "Fechar o dia" do cockpit.

## 3. Escopo

**Entra:**
- Programa local em Python no Windows do operador, iniciando com o sistema.
- Contador de trades independente do que o operador lança (lê o Profit).
- Bloqueio do Profit (as duas instalações), da BlackArrow e dos sites de operação, até 08:30 do
  dia seguinte.
- Gravação com a NVIDIA (atalho de teclado), recorte por trade e limpeza automática do disco.
- Auditoria: regras pelos números (candles + trades) e Claude olhando os frames de cada trade.
- Resultado da auditoria gravado no Supabase e mostrado no cockpit.

**Não entra (anti-escopo):**
- Enviar, alterar ou cancelar ordem. Nunca. A Zero7 elimina por automação; o Guardião só lê a
  tela e fecha programas.
- Fechar o Profit com posição aberta (ver FR-005).
- Bloquear o celular (impossível pelo PC; ver §8).
- Desbloqueio por senha, código ou atalho. Decisão do operador: "se tiver a senha eu vou entrar".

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
- **FR-001** O Guardião sobe com o Windows (tarefa agendada como SYSTEM) e se reinicia se cair.
- **FR-002** Conta os trades lendo o Profit da prova. Caminho preferido: um arquivo do próprio
  Profit com as ordens (candidato: `Roteamento\33006_...v2.tr`, a investigar na Fase 0). Plano B:
  OCR da área de posição/ordens executadas a cada 2 s.
- **FR-003** Gatilhos da trava: 3º trade encerrado; 2º stop seguido; 12:00. Os números vêm da
  conta Prova no Supabase (`max_operacoes_dia`, `max_perdas_seguidas`), não do código.
- **FR-004** Trava = fechar Profit (`profit` e `profitprova`), BlackArrow e qualquer instância que
  abrir depois, e bloquear por arquivo hosts os sites de operação da corretora e da mesa. Vale
  até 08:30 do dia seguinte. Sem senha.
- **FR-005** **Com posição aberta, nunca fecha.** Espera a posição zerar e fecha no mesmo segundo.
  Se o gatilho for 12:00 com posição aberta, avisa por voz e fecha ao zerar.
- **FR-006** Avisos por voz (a Dora já existe no cockpit): "2º trade feito, resta 1", "trava em
  1 minuto", "pregão encerrado".
- **FR-007** Trade aberto fora da janela do setup (ex.: continuidade às 11:10) conta como
  violação: entra no Estado do dia e na auditoria. A trava normal continua valendo.

**Gravação**
- **FR-008** Liga a gravação da NVIDIA às 08:55 e desliga às 12:05 pelo atalho de teclado
  (padrão Alt+F9). Confere que o arquivo está crescendo; se não estiver, avisa por voz.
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
- **FR-011** Pelos números (sem IA): para cada trade, com os candles do cache do Profit e o
  trade detectado: janela e setup da hora; varrida antes da entrada; última varrida (dupla);
  distância do stop até 265 pts; perna de 800 pts até 09:10 (RPP); preço chegou a 1R antes de o
  stop ir para o zero; resultado contra o alvo escrito.
- **FR-012** Pelos frames (Claude): só o que os números não mostram — entrou antes da quebra de
  estrutura no 1 min? mexeu no stop antes de 1R? saiu antes do alvo sem motivo do plano? Resposta
  em formato fixo (JSON), com o frame de cada evidência. Frames recortados no gráfico e na boleta,
  sem número de conta.
- **FR-013** Custo: ~1.500 tokens por frame; ~300 frames por dia no Claude Opus 5.5 (US$ 4 por
  milhão de tokens de entrada) ≈ US$ 1,80/dia; em lote (a análise é depois do pregão), ~US$ 0,90.
- **FR-014** Resultado no cockpit, no "Fechar o dia": nota de disciplina do dia, cada trade com
  os 7 passos e os frames das falhas.

## 6. Critério de sucesso

1. Em 5 pregões seguidos, o Guardião contou exatamente os trades do relatório do Profit.
2. Em todos os dias que bateram o limite, o Profit fechou em até 5 s depois de zerar e não abriu
   mais até o dia seguinte; em nenhum dia fechou com posição aberta.
3. O disco não cresce mais que ~1,1 GB por dia depois da limpeza.
4. A auditoria de 10 trades bate com a revisão manual do operador em pelo menos 8.

## 7. Roadmap (vira build-spec com tasks e Verify depois da aprovação)

- **Fase 0 — Descoberta (1–2 dias):** formato do `.tr` do Roteamento e do `.trd` (negócios);
  atalho da NVIDIA por programa; onde o Profit mostra posição e ordens para o OCR. Verify:
  relatório com o caminho escolhido para o FR-002 e um trade real lido.
- **Fase 1 — Contador + trava (1 semana):** FR-001 a FR-007. Verify: 5 pregões com contagem
  certa; teste da trava em simulador (Profit em conta de demonstração) com posição aberta e zerada.
- **Fase 2 — Gravação e disco (2–3 dias):** FR-008 a FR-010. Verify: 3 dias seguidos, recortes
  conferidos, gravação inteira apagada, disco medido.
- **Fase 3 — Auditoria (1 semana):** FR-011 a FR-014. Verify: 10 trades auditados contra a
  revisão manual.

## 8. Riscos e limites (o operador precisa concordar)

- **Administrador do PC desliga qualquer coisa.** Sem senha, a trava é forte contra impulso, não
  contra decisão. Para ficar forte contra decisão: operar numa conta do Windows **sem**
  administrador e guardar a senha de administrador com outra pessoa (essa senha não destrava o
  dia; serve só para manutenção do PC). Opcional; decisão do operador.
- **Celular:** com o Profit Mobile logado, a trava é furável. Deslogar/desinstalar durante a prova.
- **OCR errar a contagem** (plano B do FR-002): mitigado pela conferência com o relatório do
  Profit no fim do dia e pelos 5 pregões de teste antes de valer.
- **Atualização do Profit** pode mudar a tela ou o arquivo lido: o Guardião avisa por voz quando
  não consegue ler, e nesse caso trava ao primeiro trade (falha segura).
- **Frames vão para a API da Anthropic:** só gráfico e boleta, recortados.

## 9. Aberto

- Conta do Windows sem administrador (§8): sim ou não?
- Contar trade de 10 pts ou menos (que a mesa não conta) como trade para a trava? Proposta: sim,
  conta.
