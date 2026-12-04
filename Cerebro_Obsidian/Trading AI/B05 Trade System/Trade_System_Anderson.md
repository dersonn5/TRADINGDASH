# Trade System — Anderson

> **Fonte canônica.** Tudo o que existe no cockpit deriva deste documento:
> os checklists, o gate, a pré-sessão, a calibração.
> Se algo no sistema não está aqui, sai do sistema.

**Definido pelo operador em:** 2026-09-15
**Mercado:** **só WIN** (mini índice) — desde 22/09/2026
**Plataforma:** Profit Chart

---

## 1. Plano por hora

> **Atualizado em 03/10/2026** pelo operador, depois da primeira semana do sistema
> (28/09–02/10). Em todos os 5 dias o plano foi furado; na sexta (payroll), 6 trades
> antes das 10:00 custaram −R$ 577 de um dia de −R$ 833 — num pregão que entregou
> todos os setups. Decisão: o operacional funciona; segui-lo à risca, com cotas por hora.

| Hora | Setup (o checklist muda sozinho) | Trades |
|---|---|---|
| **09:00 – 09:59** | **RPP** — Reversão da Primeira Perna, alvo nos 75% da perna | **1** (foi 2 de 29/10 a 02/11/2026; ver nota abaixo) |
| **10:00 – 10:59** | **MAV** — Manipulação do À Vista (manipulando ou manipulado) **ou CSI** — abertura de NY a favor | **até 3** |
| **11:00 – 11:59** | **Só CSI** — Continuação por Sweep de Indução (score 80) | **2** (era 1 até 28/10/2026) |
| **Qualquer hora (09:00–11:59)** | **RHT** — Reversão HTF, dentro da cota da hora em que entrar | — |
| **12:00** | **FIM.** Fecha o Profit | |

**Fim do horário de verão dos EUA (de 03/11/2026 a 13/03/2027).** O à vista continua
abrindo às 10:00 e o WIN negocia das 09:00 às 18:25 (B3, Ofício Circular 050/2026-VNC).
O que muda é o horário americano em Brasília:
- **Abertura de NY: 11:30** (era 10:30). Cai no meio da 3ª hora: trade de CSI aberto às
  11:30 passa pela volatilidade da abertura.
- **Dados americanos das 08:30 ET (payroll, CPI, pedidos de seguro-desemprego): 10:30**
  (era 09:30). Caem dentro da 2ª hora, no horário do MAV. Notícia na janela muda o tamanho,
  não a leitura (pré-mercado, item 4).
- A 1ª hora fica sem dado americano: a manipulação das 09:00 é só do índice.
O cockpit já converte sozinho (alertas e calendário econômico usam o fuso de Nova York).

**O norte:**
1. Tela só de **09:00 a 12:00**.
2. **Setups:** **RPP**, **MAV** e **CSI**, um por hora (siglas de 03/10/2026), e a **RHT**
   (Reversão HTF, antigo Setup A) em qualquer hora de 09:00 a 12:00, dentro da cota da hora.
3. **Cotas por hora: 1 · 3 · 2.** O teto do dia continua em 5 trades. Fora delas, não existe trade.
4. **Alvo escrito antes de entrar.** Setup V: sai nos 75% da perna, sempre. Sweep HTF:
   alongar com trailing, visando um alvo HTF consciente.
5. **Toda entrada catalogada no setup**, pelo checklist.

**RPP volta a 1 por dia (02/11/2026, decisão do operador).** Depois do 2º turno das
eleições (26/10), a primeira perna deixou de reverter dentro da 1ª hora. No cache de 1 min:
antes de 05/10, a volta de 75% acontecia até 10:00 em 12 de 34 dias com perna de 800+;
entre os turnos, 6 de 12; desde 26/10, **0 de 3** (2 desses 3 voltaram depois das 10:00,
já no horário do MAV/CSI). Nos trades reais, o RPP fez 1 acerto em 7 (−R$ 499). Amostra
pós-eleição pequena: rever no fim de novembro.

**Leitura do operador (02/11/2026):** a 1ª hora está entregando tendência para reverter na
2ª. Medido no cache de 1 min (dias com tendência na 1ª hora pela regra das 3 de 4 barras ou
475 pts; "reverteu" = devolveu 50% do movimento da hora entre 10:00 e 12:00):

| Período | Tendência na 1ª hora | Devolveu 50% até 12:00 |
|---|---|---|
| Até 02/10 | 28 dias | 22 (79%) |
| Entre os turnos | 9 | 8 |
| Desde 26/10 | 3 | 2 |

A reversão depois das 10:00 é o padrão de sempre (~80%), não algo novo. O que mudou foi a
reversão **dentro** da 1ª hora (o RPP). Por isso o foco de novembro é o MAV/CSI contra a
tendência da 1ª hora — que é também o melhor recorte do backtest do MAV (C1 contra a
tendência, +0,43R, ver seção do MAV). RPP só com cautela: setup completo, 1 por dia.

**Por quê:** de 28/09 a 02/10, trades antes das 10:00 fora do Setup V somaram −R$ 953
(+216, −225, −129, −238, −577). A hora das 09:00 é a manipulação da abertura; o que se
aproveita dela é a volta da primeira perna ([[Estudo_Reversao_Abertura_Vista]], itens 7 e 9).

O cockpit trava: setup e cota de cada hora, só WIN, até 3 contratos na entrada (até 6 escalonando a favor). O Profit não trava
horário nem setup — fechar o Profit às 12:00.

## 2. Gerenciamento de risco

Configurado no próprio Profit, e ele trava (03/10/2026):

| Limite | Valor |
|---|---|
| Stops no dia | **3 seguidos** encerram o dia. Um gain (ou zero a zero) no meio zera a contagem (esclarecido em 29/10/2026) |
| Trades no dia | **5** (cotas por hora 1 · 3 · 2) |
| Contratos na entrada | **2 a 3** |
| Escalonamento | **até 6 no total**, só a favor, com stop financeiro (29/10/2026). Aumentar contra a posição continua proibido |
| Perda máxima por trade | **R$ 160**, somando todos os contratos (29/10/2026). Com 5 contratos = 160 pts de stop; com 3 = 266 pts |
| Pausa depois de loss | nenhuma |

Configura **antes das 09:00 e não mexe durante o pregão**. Mudar a trava no meio do
pregão é desvio de plano (29/09).

## 2.1 Plano de fim de ano — escada de contratos (02/11/2026)

Definido de cabeça fria, antes de novembro. A mão sobe com o lucro já feito, nunca para
correr atrás de meta.

**Novembro — 3 contratos, meta +R$ 6.000** (19 pregões, ~R$ 316/dia, o ritmo de outubro).

| Até | Acumulado esperado |
|---|---|
| 06/11 | R$ 1.260 |
| 13/11 | R$ 2.840 |
| 19/11 | R$ 4.100 |
| 27/11 | R$ 5.680 |
| 30/11 | R$ 6.000 |

Foco do mês: 1 RPP por dia, zero trade fora do plano, alvo escrito antes de entrar.

**Requisitos para entrar em dezembro com 5 contratos** (todos):
1. Novembro em +R$ 6.000 ou mais.
2. Disciplina de 90%+ dos trades no plano.
3. 50 trades ou mais no mês.
4. Novembro positivo **sem o maior trade** (não depender de um trade só).

Faltou algum: dezembro começa com 3 contratos, igual a novembro.

**Dezembro — subida:**

| Degrau | Quando | 1R (185 pts) | Perda máxima por trade |
|---|---|---|---|
| 5 contratos | início de dezembro | R$ 185 | R$ 265 |
| 7 contratos | dezembro em +R$ 2.000 | R$ 259 | R$ 370 |
| 10 contratos | dezembro em +R$ 4.000 | R$ 370 | R$ 530 |

Perda máxima mantém a proporção de hoje (R$ 160 com 3 contratos, ~R$ 53 por contrato).
Escalonamento a favor continua valendo, até o dobro da mão do degrau.

**Dezembro — recuo (automático, sem discussão):**
- Perdeu R$ 2.000 a partir do pico de dezembro → desce um degrau.
- Lucro acumulado de nov + dez caiu para R$ 3.000 → volta para 3 contratos.

Troca de degrau só entre pregões, nunca no meio do dia.

> **Suspenso desde 11/11/2026:** a conta real fica parada enquanto durar a prova da mesa
> (§2.2). O plano acima volta a valer quando a conta real voltar a operar.

## 2.2 Prova da mesa — Zero7, plano Pleno (11/11/2026)

Só a prova é operada; a conta real fica parada. Mesmo Trade System (setups, cotas 1 · 3 · 2,
09:00 a 12:00), outra mão.

**Regras da mesa** (regulamento de 14/10/2026 + tela da compra):

| Regra | Valor | Consequência |
|---|---|---|
| Meta de aprovação | R$ 4.997 líquidos | pede a aprovação e para |
| Perda total | R$ 6.500 (tela da compra; o regulamento traz R$ 4.997) | elimina |
| Perda diária | R$ 1.247 | trava o dia, não elimina |
| Pregões mínimos | 5 | — |
| Teto por pregão | 50% da meta (R$ 2.498,50) | o excedente não conta |
| Contratos | 25 no WIN | — |
| Zeragem | 17:30 | depois disso o lucro não conta |
| Leilão | proibido | lucro não conta, prejuízo conta |
| Trade de 10 pts ou menos | não conta | — |
| Automação, copy, replicador | proibido | elimina sem reembolso |

O regulamento não diz se a perda total é fixa ou móvel; o operador confirmou que é **fixa**
sobre o saldo inicial. Guardar o print da compra com os R$ 6.500.

**Plano do operador** (alvo: aprovar em até 8 pregões; o prazo da mesa é ilimitado):

- **Mão:** 10 contratos fixos. Stop de 200 pts = R$ 400; teto de 265 pts = R$ 530 por trade.
- **Fim do dia por perda:** o próximo stop tem de caber em R$ 1.200 (3 stops de até 200 pts
  ou 2 maiores). Fica abaixo da trava de R$ 1.247 da mesa.
- **Fim do dia por ganho:** passou de R$ 2.400, encerra.
- **Recuo:** R$ 3.200 de prejuízo acumulado → 5 contratos até voltar ao zero.
- **Saída:** R$ 5.100 (meta + folga para custos de R$ 0,37 por contrato), com 5 pregões ou
  mais. Pede a aprovação e para: o que vier depois não conta.
- **Sem aumento de mão** e sem trade a mais para compensar dia fraco.

Simulação de 11/11 (grosseira, base de 20 trades de outubro): com a expectativa de outubro,
45% de chance de fechar em até 8 pregões e ~12 pregões em média; com metade da expectativa,
23% e ~19 pregões, com 2% de eliminação. Acima de 10 contratos a prova não anda mais rápido:
a perda diária da mesa passa a cortar o dia.

**Depois da aprovação** vem a incubadora, não a conta real: pelo regulamento, ciclos de 30
dias, 10 pregões no mínimo e margem de R$ 4.997 (já com 20% de IR), com saque de até R$ 1.250
por ciclo. A promoção fala em "10 dias na incubadora". Confirmar com a mesa por escrito.

No cockpit: perfil **Prova** na barra lateral (`lib/prova.ts`, `SPEC_CONTAS.md`).

### Ajuste de 16/11/2026 (prova em −R$ 3.552 bruto depois de 16 trades em 3 pregões)

O que os 16 trades mostraram: a 1ª hora teve 6 trades e 6 perdas (−R$ 2.072); das 10h em
diante, 10 trades e −R$ 1.480, com dois ganhos de 5 pts. Os trades com 15 e 20 contratos (o
plano era 10) somam −R$ 2.165, 61% da perda. Em 12/11 foram 8 operações com limite de 5.

Decisão do operador, vale só para a prova:

- **Sem 1ª hora.** Nenhuma entrada antes das 10:00.
- **3 trades por dia:** 2 na hora das 10:00 e 1 a partir das 11:30 (abertura de NY de novembro
  a março), se o setup aparecer.
- **2 stops seguidos encerram o dia.**
- **5 contratos até o fim da prova.** A mão não volta a 10 quando o acumulado zerar (o plano
  de 11/11 previa a volta). O risco por trade desce junto: R$ 265 (265 pts com 5 contratos).

Com isso o pior dia custa perto de R$ 530 e a folga até os R$ 6.500 (R$ 2.948 no bruto,
R$ 2.796 no líquido da mesa) aguenta 5 dias ruins seguidos, contra 2 no ritmo anterior.

### Ajuste de 23/11/2026: só a hora das 10, só o setup das 10

Decisão do operador ("castigo, preciso entrar na linha"), vale só para a prova:

- **Entrada só das 10:00 às 10:59**, só o setup das 10 (MAV). Sem continuidade, sem RHT, sem
  3ª hora. 2 trades no dia; 2 stops encerram; 5 contratos.

**O trade, passo a passo** (Setup C do `Estudo_Barra_das_10.md`, itens 7 e 8):

1. **Marcar a barra das 10** (15 min, 10:00–10:14): máxima e mínima.
2. **Esperar a varrida.** O preço passa da máxima ou da mínima da barra das 10 (C1), ou a
   barra das 10 passa de um topo/fundo de 15 min anterior (C2). Antes da varrida, nada: em
   16/11 a compra das 10:00 entrou antes de a mínima ser varrida.
3. **Dupla varrida** (varreu um lado e depois o outro, 35 de 109 dias em abr–set): vale só a
   **última**. Em 16/11 a 2ª compra foi contra a última varrida, que era de venda.
4. **Gatilho no 1 min:** quebra de estrutura (MSS) contra a varrida + FVG. Sem MSS, sem trade.
5. **Stop atrás do extremo varrido.** Se a distância passa de 200 pts (R$ 400 com 10
   contratos, desde 03/12; era 265 pts com 5), não entra: o trade não cabe na mão.
6. **Alvo escrito antes de clicar:** o outro lado da barra das 10 (alcançado em 65–70% das
   varridas nos 5 anos, item 8); se a estrutura deixar, a próxima liquidez acima ou abaixo.
7. **Stop no zero só depois de 1R.** Em 9 dos 16 trades da prova o preço andou 200+ pts a
   favor e o trade saiu no zero.

Base: o gatilho de 1 min deu +0,21R por trade em 5 meses (86 trades, t 1,8), o dobro da base,
ainda não significativo. Entrar no fechamento do 15 min, sem o 1 min, fica abaixo do empate.
O contexto da 1ª hora (reversão × continuação) não separou nos 5 anos: não serve de filtro.

**Confirmações em teste (anotar, não usar como gatilho):** saldo de agressão na varrida
(indicador "TR - Volume de Agressão - Saldo": agressão forte a favor da varrida e o preço não
segue = absorção) e o saldo das corretoras na hora da varrida (a maior compradora/vendedora
continua ou para). Nenhuma das duas tem teste; viram regra só se 20 trades mostrarem diferença.

### Ajuste de 03/12/2026: janela 09:00–12:00, um setup por hora, RPP com filtro das 09:10

Decisão do operador, vale para a prova: **1 RPP na 1ª hora · 2 MAV na 2ª · 1 CSI a partir das
11:30, no máximo 3 trades no dia**; 2 stops encerram; 5 contratos. O passo a passo do setup das 10
(acima) continua valendo.

**RPP só se a perna fizer 800 pts até 09:10.** Medido nos candles de 1 min (800 pts a partir da
abertura, volta de 75% até 12:00):

| A perna faz 800 pts... | abr–set | 26/09–13/11 | 16/11–03/12 |
|---|---|---|---|
| até 09:10 | voltou 56 de 70 | 12 de 16 | 7 de 7 |
| 09:11–09:59 | 15 de 23 | 6 de 6 | 0 de 3 |
| 10:00 ou depois | 10 de 14 | 4 de 5 | 0 de 3 |

A perna rápida reverte em ~80% dos dias desde abril (2 de cada 3 dias têm perna rápida). A lenta,
desde 16/11, virou tendência de 1.600 a 5.800 pts em todos os dias. Cuidado: parte das voltas
completa em 1–2 minutos depois do extremo (27/11, 30/11, 03/12) e não dá entrada; desde 16/11, 4
das 7 deram 5 minutos ou mais. Script: `profit/rpp_primeira_perna.py profit` (rodar depois de
`profit/ler_cache_profit.py WINZ26 1`). Checklist do RPP no banco: `migration_rpp_0910.sql`.

O custo de manter 5 contratos: de −R$ 3.552 até a saída em R$ 5.100 faltam R$ 8.652, e com 5
contratos cada ponto vale R$ 1, então são 8.652 pontos líquidos. Com a volta a 10 contratos
no zero seriam 6.102. O alvo de 8 pregões do plano de 11/11 deixa de valer; o prazo da mesa é
ilimitado.

### Ajuste de 03/12/2026, fim do dia: 10 contratos, stop de 200 pts, −R$ 800 / +R$ 1.700

Decisão do operador depois de 01–03/12 (dois dias no stop do dia, leitura ruim e sem controle;
hoje +R$ 2.219): **10 contratos fixos até o fim da prova, stop de até 200 pts = R$ 400 por
trade, o dia acaba em −R$ 800 (2 stops) ou na meta do dia de +R$ 1.700.** Continuam: 3 trades
no dia, 2 stops encerram, um setup por hora (ajuste acima). O recuo da mão está desligado.

| | Antes (16/11) | Agora (03/12) |
|---|---|---|
| Contratos | 5 | 10 (R$ 2 por ponto) |
| Stop máximo | 265 pts = R$ 265 | 200 pts = R$ 400 |
| Perda máxima do dia | R$ 1.200 | R$ 800 (a mesa corta em R$ 1.247) |
| Fim do dia por ganho | R$ 2.400 | meta do dia, R$ 1.700 (a mesa conta até R$ 2.498,50) |

O que muda na execução: o stop máximo encurtou de 265 para 200 pts. Setup das 10 e RPP com
o extremo varrido a mais de 200 pts da entrada ficam de fora (passo 5): menos trades, não
stop apertado. A meta de R$ 1.700 = 850 pts com 10 contratos, ~4R de 200 pts: é teto, não alvo
de cada trade. Código: `cockpit/lib/prova.ts` (`CORTE_PERDA_DIA_RS`, `TETO_GANHO_DIA_RS`,
`RECUO_ATIVO`) e `cockpit/supabase/migration_prova_10ctt.sql`.

### Ajuste de 04/12/2026: stop variável até 300 pts dentro dos R$ 800 do dia

O stop de cada trade não é mais fixo em 200 pts: ele vai até onde o setup pede, **até R$ 600
(300 pts com 10 contratos) e nunca maior do que falta dos R$ 800 do dia**. Só as perdas consomem
essa margem; o lucro do dia não abre espaço para um stop maior. O dia acaba quando as perdas
somam R$ 800, mesmo que tenha havido gain no meio.

| Situação do dia | Stop máximo do próximo trade |
|---|---|
| Nenhuma perda | R$ 600 (300 pts) |
| Um stop de R$ 300 | R$ 500 (250 pts) |
| Um stop de R$ 600 | R$ 200 (100 pts) |
| Stop de R$ 400 e gain de R$ 900 | R$ 400 (200 pts): o gain não devolve margem |

Continuam: 10 contratos, 3 trades, 2 stops seguidos encerram, meta do dia de R$ 1.700, um setup
por hora. Com stop de 300 pts no primeiro trade, sobram 100 pts para o segundo: o tamanho do
primeiro stop decide se haverá segunda chance. Código: `cockpit/lib/prova.ts`
(`perdaConsumidaDia`) e `cockpit/supabase/migration_prova_stop600.sql`.

## 3. Timeframes

| Papel | Timeframe |
|---|---|
| **HTF** — liquidez, sweep, PD array | **60m e 15m** |
| **LTF** — reação, confirmação, gatilho | **1m** |

> No índice, o HTF é 60m/15m. **Não é o diário.** Derivar para o diário é sair do
> sistema.

O LTF existe para uma coisa só: ver **como é a briga dentro da região** marcada
no HTF. Mesma lógica de leitura que o campeão do Robbins World Cup descreve —
ele olha absorção e troca de dominância; aqui se olha estrutura, indução e MSS.

---

# RPP — Reversão da Primeira Perna *(desde 01/10/2026; era "Setup V")*

O único trade antes das 10:00.

## Regras
1. A primeira perna anda **800 pts ou mais** a partir da abertura das 09:00.
2. Marcar o **nível dos 75%** da perna: alvo = extremo − 75% × (extremo − abertura).
3. Direção **contra a perna**, depois que o preço parar de fazer extremo novo.
4. Gatilho de reversão no 1 min: MSS + FVG, BPR, iFVG ou risk entry.
   **Perdeu a entrada, perdeu o trade.**
5. **Stop além do topo/fundo da perna** + 1 tick (não na estrutura curta do gatilho).
6. **Alvo fixo nos 75%. Sai lá, sempre.**
7. Um trade por dia, antes das 10:00. Stopou: esperar as 10:00.
8. **Pagou 1R: stop no zero a zero** (02/11/2026). A 1ª hora está em padrão de tendência
   e a reversão vem depois das 10:00; não pagar para ver o preço voltar contra. Mover o
   stop pelo plano **não** é "antecipou o stop" (não é desvio). Saída no zero a zero zera a
   contagem de stops seguidos.

Pontos de qualidade (pesos estimados): perna chegou aos 800 até 09:29 (40) — no estudo,
a perna rápida volta mais em todos os anos; rejeição clara no extremo (30); alvo a 2R+ (30).

## Evidência e o que falta
- O padrão: [[Estudo_Reversao_Abertura_Vista]] itens 7 e 9 — 75% dos dias em 2026.
- **Ainda não testado como trade** (entrada + stop no extremo + alvo nos 75%). Próximo
  estudo: rodar essa regra exata nos 5 meses de 1 min.

---

# RHT — Reversão HTF *(era "Setup A"; qualquer hora de 09:00 a 12:00, dentro da cota da hora)*

Opera contra o movimento que acabou de acontecer, depois que ele varreu
liquidez.

## Sequência

```
1. Liquidez HTF mapeada (60m / 15m)
2. PD array HTF marcado como destino (FVG / OB / BPR, 60m ou 15m)
3. SWEEP dessa liquidez HTF
4. Desce para o 1m e lê a reação DENTRO da região
5. Encontra um dos três sinais de reversão (abaixo)
6. MSS no 1m
7. Reteste de FVG ou BPR → entrada
```

## O que se procura no 1 minuto

Três coisas. Qualquer uma delas serve; juntas valem mais.

**1. Estrutura de rompimento induzindo players**
Rompimento que convida o player a comprar ou vender o rompimento, **dentro da
região de sweep**. O rompimento existe para capturar quem entrou nele.

**2. AMD na região**
Acumulação, manipulação e distribuição revertendo o movimento depois do sweep na
liquidez HTF. A sequência completa visível dentro da região.

**3. Swing + reversão forte**
O mercado deixa um swing low (ou high) depois do sweep e reverte **forte, com
barras grandes e consecutivas**, realiza o MSS, e volta a retestar um FVG ou BPR.

> "Barras grandes e consecutivas" é o critério. Reversão arrastada não conta.

## Entrada

No **reteste** do FVG ou BPR deixado pela perna do MSS. Nunca perseguindo.

## Stop

Além do extremo do swing que originou o MSS. **Não** na barra do FVG.

---

# CSI — Continuação por Sweep de Indução *(era "Setup B — Continuidade de Tendência")*

Opera a favor do movimento, entrando na correção.

## Compra — tendência de alta clara

```
1. Tendência de alta clara no HTF
2. Mercado cria um SWING HIGH
3. Mercado CAPTURA O FUNDO desse swing high
4. Entrada em FVG ou bloco de ordem
   (ou em FVG na retomada da próxima perna)
```

## Venda — tendência de baixa clara

```
1. Tendência de baixa clara no HTF
2. Mercado cria um SWING LOW
3. Mercado CAPTURA O ÚLTIMO TOPO
4. Entrada em bloco de ordem ou FVG
```

## A lógica

A captura do extremo oposto do swing é o mesmo mecanismo do sweep, em escala
menor: pega a liquidez de quem entrou na correção, e devolve o preço para a
direção da tendência. O array (FVG ou OB) é onde se entra depois disso.

## Atenção: 50% da perna *(observação do operador, 07/10/2026)*

No índice, a retração de **50% da perna** é uma região muito forte de reação. Operando a
continuação **de uma correção**, considerar o 50% da perna anterior como o lugar provável de
o preço virar — mesmo com um PD array mais acima. Em 07/10, duas compras de continuação da
correção pararam ali (−R$ 220). Não medido em backtest (decisão do operador).

## Diferença essencial para o Setup A

| | Setup A — Reversão | Setup B — Continuidade |
|---|---|---|
| Direção | **contra** a perna que varreu | **a favor** da tendência |
| Gatilho | sweep de liquidez HTF | captura do extremo do swing |
| Contexto exigido | PD array HTF como destino | tendência clara no HTF |
| Confirmação | MSS no 1m | array na região da captura |

**Não se mistura os dois.** Ou o dia é de reversão em array HTF, ou é de
continuidade em tendência. Escolher na pré-sessão, não no calor.

---

# MAV — Manipulação do À Vista *(era "Setup C — Varrida da Barra das 10", em teste desde 23/09/2026)*

Observado pelo operador no gráfico de 15 min: *"a barra das 10 ou manipula ou é
manipulada, deixando máxima e mínima"*. A abertura do à vista é o momento da
manipulação — em dois modos.

## Os dois modos

| Modo | O que acontece | Direção | Evidência |
|---|---|---|---|
| **C1 — é manipulada** | entre 10:15 e 11:14, o preço passa da máxima/mínima **da barra das 10** (sweep) | contra o lado varrido | 1 min: +0,21R, 2× a base; 5 anos: reversão e continuação iguais |
| **C2 — manipula** | **a própria barra das 10** varre o topo/fundo de uma **barra de 15 min anterior** e devolve (na mesma barra ou nas seguintes; não precisa romper) | contra o lado varrido | 1 min: +0,20R, 2× a base, menos estável |

Os dois cenários do C2 (descritos pelo operador):

- **Continuação:** 1ª hora em tendência (3 das 4 barras de 15 min na mesma direção,
  ou domínio claro de um lado). O índice deixa uma máxima (ou mínima) contra a tendência;
  o à vista abre, varre essa liquidez e o preço segue a tendência.
  Exemplo (25/09): 1ª hora de baixa; a barra das 10 subiu e varreu o topo da barra das
  09:15; a barra das 10:15 fechou de baixa, para dentro → venda.
  É o cenário principal do C2 para o operador: a barra das 10 vem papar os stops do
  último topo (tendência de baixa) ou do último fundo (tendência de alta) e o preço
  segue. Medido (5 meses de 1 min): 36 trades, +0,17R (t 1,0), metades +0,44 / 0,00;
  base +0,11R. Em 5 anos de 15 min, anda igual à mesma confirmação sem o sweep.
- **Reversão:** o à vista abre perto de um BSL/SSL, varre na barra das 10 e devolve —
  com barras contrárias depois, ou já na própria barra das 10 (sweep e início da
  reversão na mesma barra).

## Regras

```
1. NÍVEL      às 10:15, máxima e mínima da barra de 15 min das 10:00
              (linhas douradas do indicador Barra10H)
2. SWEEP
   C1         entre 10:15 e 11:14, o preço PASSA da linha da barra das 10
   C2         dentro da barra das 10, o preço PASSA do topo/fundo de uma
              barra de 15 min anterior
   Direção    topo varrido -> VENDA   |   fundo varrido -> COMPRA
   NÃO esperar a barra de 15 min fechar: o sweep já libera olhar o 1 min.
   Se o preço seguir e romper, não aparece o MSS (ou o stop pega).
3. GATILHO    no 1 min: sinal de atuação institucional e MSS de reversão
              em até 30 min depois do sweep, e antes de 11:15
4. ENTRADA    reteste do FVG ou do BLOCO DE ORDEM da pernada do MSS
              OB = último candle contrário antes da pernada; entrada na
              abertura dele. No C2, preferir o FVG (OB pior no teste)
5. STOP       no extremo da pernada do MSS
              (no C2, NUNCA no extremo da barra das 10: fica largo demais)
6. ALVO       próximo BSL/SSL; trailing: zero a zero em 1R, depois
              atrás dos swings de 1 min
```

**Registrar C1 ou C2 em cada trade.** Os dois são medidos separados.

| | Estrutura (5 anos, 15 min) | Gatilho de 1 min (5 meses) |
|---|---|---|
| C1 | volta ao outro lado 52% × 44% da barra das 11 (z = 3,7) | 86 trades, **+0,21R** (t 1,8), metades +0,23 / +0,20 |
| C2 | só se destaca na **reversão contra a tendência da 1ª hora** (3R 16% × 10%) | 95 trades, **+0,20R** (t 1,8), metades +0,36 / +0,05 |
| Base: todo gatilho 10:00–11:14 | — | 484 trades, +0,11R |

Gatilho de 1 min testado **como se opera ao vivo**: sweep → MSS + FVG de reversão, sem
esperar o 15 min fechar (`profit/backtest_c_ao_vivo.py`). Recorte mais forte: **C1 contra a
tendência da 1ª hora, 36 trades, +0,43R (t 2,2), metades +0,48 / +0,40** — achado depois
de olhar os dados, precisa confirmar ao vivo.

> **Correção de 25/09/2026.** Os números de 1 min publicados antes (C1 +0,35R, C2
> +0,30R, 64 trades +0,39R) estavam errados: o backtest exigia que a barra de 15 min
> fechasse de volta, mas deixava a entrada acontecer antes desse fechamento. Detalhes:
> [[Estudo_Barra_das_10]] itens 6 e 7.

- **Um trade do Setup C por dia.** Dentro da janela de entrada 10:00–11:30, só WIN,
  limites do dia valendo.
- **As duas direções valem**, e os dois cenários também. Em 5 meses de 1 min, a reversão
  contra a 1ª hora foi o melhor recorte do C1 (+0,43R), mas **nos 5 anos de 15 min
  reversão e continuação andam igual** (C1 2R 18% × 21%; C2 21% × 22%). Anotar o cenário
  em cada trade, sem dar prioridade a nenhum.
- **Tamanho calculado para o stop** (mediana do backtest: ~420 pts).

## Evidência

| Parte | Função | Base |
|---|---|---|
| Barra das 10 varrida | onde e quando | 5 anos de 15 min: varrida em ~2/3 dos dias todo ano; volta ao outro lado 52% × 44% da barra das 11, em todos os 6 anos (z = 3,7) |
| MSS + FVG no 1 min | entrada com stop curto | 5 meses de 1 min, sweep → gatilho sem esperar o 15 min: C1 +0,21R, C2 +0,20R, o dobro da base (+0,11R); 3 contratos: C1 +R$ 2.583, C2 +R$ 1.695 |
| Alvo BSL/SSL + trailing | o ganho | a gestão do operador |

**Operar a varrida no fechamento do 15 min NÃO funciona** (5 anos: 41% de acerto, payoff
1,12, −0,08R/trade). O ganho vem do **gatilho de 1 min logo depois do sweep**. Ainda não é
prova (t 1,8, 5 meses; a diferença para a base não é significativa): os trades reais do
cockpit decidem.

Detalhes: [[Estudo_Barra_das_10]].

## Critério de manutenção (definido antes do teste)

- Registrar cada trade no cockpit com o **R final** e o tipo do dia (lateral/tendência).
- **20–30 trades:** média acima de zero → fica; perto do backtest (+0,3R ou mais) →
  setup principal.
- **Negativo depois de 30 trades → sai.** Sem ajustar regra para salvar o setup.
- Cenário novo durante o teste (ex.: rompimento seguido de continuidade, 23/09): anotar,
  **não mudar a regra**. Mudança só no fim, com os números.

---

## 4. O que NÃO faz parte deste sistema

Registrado explicitamente para não voltar por acidente:

- **Diário como HTF** — o HTF aqui é 60m/15m
- **CE / 50% do array como regra** — a região é que vale, não a linha
- **SMT WIN × WDO** — não é usado
- **Quarterly Theory / Quarter Sequence** — material de estudo, não operacional
- **GEX, order flow, volume profile** — outro operacional, do campeão, não deste
- **BPR como ponto de entrada isolado** — BPR entra como array de reteste no
  Setup A, não como gatilho próprio fora da sequência
- **Qualquer entrada fora de 10:00–11:30** (09:00–10:00 é leitura; 11:30–12:00 é gestão)
- **WDO, Bitcoin e outros ativos** — só WIN
- **Operar depois das 12:00** — nas duas contas, a tarde deu prejuízo

---

## 5. Rotina — pré-mercado

Antes das 09:00, com a cabeça fria. Nada disso se faz com o preço andando.

**1. Liquidez HTF** — marcar no 60m e no 15m:
- PDH e PDL
- topos e fundos relevantes
- EQH / EQL

**2. PD arrays HTF** — marcar os não mitigados, 60m e 15m:
- FVG
- order blocks
- BPR

**3. Contexto** — decidir e escrever:
- tendência clara? qual direção?
- ou preço chegando em array HTF com liquidez varrida?
- **qual setup está disponível hoje: A, B, ou nenhum**

**4. Agenda** — eventos do dia e horário. Notícia dentro da janela muda o
tamanho, não a leitura.

**5. Estado próprio** — sono, tilt, pressão. Honesto, não otimista.

**6. Limites do dia** — confirmar: 3 perdas, 5 operações.

> Se ao fim da pré-sessão a resposta do item 3 for "nenhum", o dia é de não
> operar. Isso é uma decisão válida e é a mais barata que existe.

---

## 6. Rotina — durante

- 09:00–10:00: só leitura — marcar o lado manipulado e a liquidez
- Entradas só de 10:00 a 11:29, só WIN; de 11:30 a 12:00 só gestão
- 12:00: fecha o Profit
- Um setup por vez, o escolhido na pré-sessão
- Checklist preenchido **antes** da ordem, sempre
- Fechou o trade, registra e sai do gráfico — não fica caçando o próximo

## 7. Rotina — pós

Ao fechar cada trade, classificar a **execução**, separado do resultado:

| | |
|---|---|
| **A** | fiz exatamente o que devia. Sem hesitar, sem perseguir, sem antecipar |
| **B** | executei, mas com ruído. Hesitei, entrei torto, saí cedo |
| **C** | forcei. Entortei a regra, antecipei sem confirmação, quis recuperar |

Trade vencedor pode ser C. Vitória com processo C é o resultado mais perigoso
que existe, porque reforça o comportamento errado.

A métrica que importa não é winrate. É **frequência de C**.

---

## 8. Princípio

> Consistência não vem de mais sessões A. Vem de **eliminar as C**.
> Você não controla quantos setups bons o mercado oferece.
> Controla as perdas burras.

---

**Ver também:** [[CRT_e_Quarterly_Theory]] (estudo, fora do operacional) ·
[[FVG_e_MSS]] · [[Draw_on_Liquidity]]
