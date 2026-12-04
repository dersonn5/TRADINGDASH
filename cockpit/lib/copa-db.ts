import { supabase } from "./supabase";
import { modoDemo, tradesDemo, tradesDemoDoMes, tradesDemoProva } from "./demo";
import { ESTRATEGIA_PRIMEIRA_PERNA, Janela, contarPerdasSeguidas, mercadoPermitido } from "./gate";
import { contaAtivaId, getContaAtiva } from "./contas";
import { calcularProva, riscoDoTradeRs, ResumoProva } from "./prova";

/** Restringe uma consulta de copa_sessions a conta ativa. Sem conta (banco antigo), nao filtra. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function daConta(q: any): any {
  const id = contaAtivaId();
  return id ? q.eq("conta_id", id) : q;
}

export type GatilhoTrade = "MSS_FVG" | "MSS_OB" | "CISD_OB" | "BPR" | "IFVG" | "RISK_ENTRY" | "FVG_POS_SWING";
export type Contexto1h = "CONTINUACAO" | "REVERSAO" | "LATERAL";
export type SetupCModo = "C1" | "C2";

export interface TradeInput {
  strategy_id: string;
  mercado: "WIN" | "WDO";
  direcao: "COMPRA" | "VENDA";
  janela: Janela;
  score: number;
  score_minimo: number;
  grade: string;
  entrada: number;
  stop: number;
  alvo: number;
  contratos: number;
  rr_planejado: number;
  itens: Array<{ item_id: string; tipo: "KILL" | "PONTO"; checked: boolean; peso_no_momento: number }>;
  notas?: string;
  screenshot_path?: string | null;
  gatilho?: GatilhoTrade | string | null;
  contexto_1h?: Contexto1h | string | null;
  setup_c_modo?: SetupCModo | string | null;
}

export function validarCamposNovosTrade(input: {
  strategy_id: string;
  gatilho?: string | null;
  contexto_1h?: string | null;
  setup_c_modo?: string | null;
  contratos?: number;
}): void {
  const maxContratos = getContaAtiva().max_contratos;
  if (input.contratos !== undefined && input.contratos > maxContratos) {
    throw new Error(`máximo de ${maxContratos} contratos por trade`);
  }
  if (!input.gatilho) {
    throw new Error("gatilho é obrigatório para registrar o trade");
  }
  const GATILHOS_VALIDOS: GatilhoTrade[] = ["MSS_FVG", "MSS_OB", "CISD_OB", "BPR", "IFVG", "RISK_ENTRY", "FVG_POS_SWING"];
  if (!GATILHOS_VALIDOS.includes(input.gatilho as GatilhoTrade)) {
    throw new Error(`gatilho inválido: ${input.gatilho}`);
  }

  // O trade contra a primeira perna acontece antes das 10:00: a 1a hora ainda nao terminou
  if (!input.contexto_1h && input.strategy_id === ESTRATEGIA_PRIMEIRA_PERNA) {
    return;
  }
  if (!input.contexto_1h) {
    throw new Error("contexto da 1ª hora é obrigatório para registrar o trade");
  }
  const CONTEXTOS_VALIDOS: Contexto1h[] = ["CONTINUACAO", "REVERSAO", "LATERAL"];
  if (!CONTEXTOS_VALIDOS.includes(input.contexto_1h as Contexto1h)) {
    throw new Error(`contexto da 1ª hora inválido: ${input.contexto_1h}`);
  }

  if (input.strategy_id === "varrida_barra_10") {
    if (!input.setup_c_modo) {
      throw new Error("modo da MAV (C1 ou C2) é obrigatório");
    }
    const MODOS_VALIDOS: SetupCModo[] = ["C1", "C2"];
    if (!MODOS_VALIDOS.includes(input.setup_c_modo as SetupCModo)) {
      throw new Error(`modo da MAV inválido: ${input.setup_c_modo}`);
    }
  }
}

export interface ResumoDoDia {
  session_id: string | null;
  trades_fechados: number;
  trades_abertos: number;
  operacoes_hoje: number; // fechados + abertos
  operacoes_por_hora: { ABERTURA: number; PRIME: number; VALIDA: number }; // trades abertos em cada hora (cotas 1 · 3 · 2)
  perdas_hoje: number;
  perdas_seguidas: number; // perdas no fim da sequência; 3 encerram o dia (gate)
  pnl_dia: number;
  perdas_dia_rs: number; // soma das perdas fechadas de hoje (R$, positivo): consome o corte do dia na prova
  ultimo_loss_em: Date | null;
  trade_aberto_id: string | null;
  /** So na conta de prova: a conta inteira (acumulado, pregoes, recuo). Null na conta real. */
  resumo_prova: ResumoProva | null;
}

export interface FechamentoInput {
  saida: number;
  motivo_saida: "ALVO" | "STOP" | "MANUAL";
  desfecho_plano?: "BATEU_ALVO" | "BATEU_STOP" | "NAO_SEI";
  execucao: "A" | "B" | "C";
  respeitou_plano: boolean;
  antecipou_stop: boolean;
  parcial_emocional: boolean;
  mudou_alvo: boolean;
  notas?: string;
}

/**
 * Retorna a data corrente em America/Sao_Paulo no formato YYYY-MM-DD.
 * Nunca usar toISOString() do navegador, pois após as 21h em SP dá o dia seguinte em UTC.
 */
export function getDataSaoPaulo(data: Date = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(data);
  return parts;
}

/**
 * Converte um score numérico na régua padrão de grade (A+, A, B, C, D).
 */
export function gradeFor(score: number): string {
  if (score >= 80) return "A+";
  if (score >= 65) return "A";
  if (score >= 50) return "B";
  if (score >= 35) return "C";
  return "D";
}

/**
 * Retorna a versão vigente (UUID da linha em copa_strategy_versions com maior versao)
 * de uma estratégia.
 */
export async function getVersaoVigente(strategyId: string): Promise<string | null> {
  const { data, error } = await supabase
    .from("copa_strategy_versions")
    .select("id, versao")
    .eq("strategy_id", strategyId)
    .order("versao", { ascending: false })
    .limit(1)
    .maybeSingle();

  if (error) {
    throw new Error(`Erro ao buscar versão vigente: ${error.message}`);
  }

  return data?.id ?? null;
}

/**
 * Localiza a sessão do dia para o usuário autenticado em America/Sao_Paulo.
 * Não cria mais sessão implicitamente: exige que a pré-sessão esteja fechada.
 */
/**
 * Devolve o id da sessao de hoje, e SO se ela estiver fechada.
 *
 * Nao cria sessao. Criar sessao e ato do ritual de pre-sessao, nunca efeito
 * colateral de registrar trade — se criasse, a pre-sessao deixaria de ser
 * obrigatoria na pratica.
 */
export async function getSessaoFechadaDoDia(): Promise<string> {
  const hoje = getDataSaoPaulo();

  const { data: session, error: errSelect } = await daConta(supabase
    .from("copa_sessions")
    .select("id, fechada_em")
    .eq("data", hoje))
    .maybeSingle();

  if (errSelect) {
    throw new Error(`Erro ao buscar sessão do dia: ${errSelect.message}`);
  }

  if (!session || !session.fechada_em) {
    throw new Error("pré-sessão do dia não foi fechada");
  }

  return session.id;
}

/**
 * A conta de prova inteira, para o gate: acumulado, pregoes operados, recuo. Os trades
 * fechados da conta ativa, em ordem de saida. Conta real: null (nao precisa).
 */
async function getResumoProva(): Promise<ResumoProva | null> {
  const conta = getContaAtiva();
  const id = contaAtivaId();
  if (conta.tipo !== "PROVA" || !id) return null;

  const { data, error } = await supabase
    .from("copa_trades")
    .select("pnl_real, pontos_real, hora_saida, copa_sessions!inner(data)")
    .eq("status", "FECHADO")
    .eq("copa_sessions.conta_id", id)
    .order("hora_saida", { ascending: true, nullsFirst: false });

  if (error) {
    throw new Error(`Erro ao buscar o acumulado da prova: ${error.message}`);
  }

  return calcularProva(
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (data || []).map((t: any) => ({
      data: t.copa_sessions?.data ?? "",
      pnl_real: t.pnl_real === null ? null : Number(t.pnl_real),
      pontos_real: t.pontos_real === null ? null : Number(t.pontos_real),
    })),
    conta
  );
}

/**
 * Retorna o resumo operacional do pregão de hoje.
 */
export async function getResumoDoDia(): Promise<ResumoDoDia> {
  const hoje = getDataSaoPaulo();

  const { data: session, error: errSession } = await daConta(supabase
    .from("copa_sessions")
    .select("id")
    .eq("data", hoje))
    .maybeSingle();

  if (errSession) {
    throw new Error(`Erro ao buscar sessão do dia: ${errSession.message}`);
  }

  const resumoProva = await getResumoProva();

  if (!session) {
    return {
      session_id: null,
      trades_fechados: 0,
      trades_abertos: 0,
      operacoes_hoje: 0,
      operacoes_por_hora: { ABERTURA: 0, PRIME: 0, VALIDA: 0 },
      perdas_hoje: 0,
      perdas_seguidas: 0,
      pnl_dia: 0,
      perdas_dia_rs: 0,
      ultimo_loss_em: null,
      trade_aberto_id: null,
      resumo_prova: resumoProva,
    };
  }

  const { data: trades, error: errTrades } = await supabase
    .from("copa_trades")
    .select("id, status, pnl_real, hora_entrada, hora_saida, created_at")
    .eq("session_id", session.id);

  if (errTrades) {
    throw new Error(`Erro ao buscar trades da sessão: ${errTrades.message}`);
  }

  const lista = trades || [];
  let tradesFechados = 0;
  let tradesAbertos = 0;
  let perdasHoje = 0;
  let pnlDia = 0;
  let perdasDiaRs = 0;
  let tradeAbertoId: string | null = null;
  let ultimoLossEm: Date | null = null;
  const horaSP = (iso: string) =>
    new Intl.DateTimeFormat("en-GB", { timeZone: "America/Sao_Paulo", hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date(iso));
  const porHora = { ABERTURA: 0, PRIME: 0, VALIDA: 0 };
  for (const t of lista) {
    if (!t.hora_entrada) continue;
    const h = horaSP(t.hora_entrada);
    if (h >= "09:00" && h < "10:00") porHora.ABERTURA++;
    else if (h >= "10:00" && h < "11:00") porHora.PRIME++;
    else if (h >= "11:00" && h < "12:00") porHora.VALIDA++;
  }

  const perdasSeguidas = contarPerdasSeguidas(
    lista
      .filter((t) => t.status === "FECHADO")
      .sort((a, b) => String(a.hora_saida || a.created_at).localeCompare(String(b.hora_saida || b.created_at)))
      .map((t) => Number(t.pnl_real) || 0)
  );

  for (const t of lista) {
    if (t.status === "ABERTO") {
      tradesAbertos++;
      if (!tradeAbertoId) {
        tradeAbertoId = t.id;
      }
    } else if (t.status === "FECHADO") {
      tradesFechados++;
      const pnl = Number(t.pnl_real) || 0;
      pnlDia += pnl;

      if (pnl < 0) {
        perdasHoje++;
        perdasDiaRs += -pnl;
        const lossTimeStr = t.hora_saida || t.created_at;
        if (lossTimeStr) {
          const lossDate = new Date(lossTimeStr);
          if (!ultimoLossEm || lossDate.getTime() > ultimoLossEm.getTime()) {
            ultimoLossEm = lossDate;
          }
        }
      }
    }
  }

  return {
    session_id: session.id,
    trades_fechados: tradesFechados,
    trades_abertos: tradesAbertos,
    operacoes_hoje: tradesFechados + tradesAbertos,
    operacoes_por_hora: porHora,
    perdas_hoje: perdasHoje,
    perdas_seguidas: perdasSeguidas,
    pnl_dia: Number(pnlDia.toFixed(2)),
    perdas_dia_rs: Number(perdasDiaRs.toFixed(2)),
    ultimo_loss_em: ultimoLossEm,
    trade_aberto_id: tradeAbertoId,
    resumo_prova: resumoProva,
  };
}

/**
 * Busca dados de um trade específico.
 */
export async function getTrade(id: string) {
  const { data, error } = await supabase
    .from("copa_trades")
    .select("*")
    .eq("id", id)
    .maybeSingle();

  if (error) {
    throw new Error(`Erro ao buscar trade ${id}: ${error.message}`);
  }
  return data;
}

export interface TradeHistorico {
  id: string;
  data: string;
  strategy_id: string;
  mercado: string;
  direcao: "COMPRA" | "VENDA";
  janela: string;
  status: "ABERTO" | "FECHADO";
  hora_entrada: string;
  hora_saida: string | null;
  score: number;
  grade: string;
  entrada: number;
  stop: number | null;
  alvo: number | null;
  contratos: number;
  rr_planejado: number | null;
  saida: number | null;
  motivo_saida: string | null;
  pontos_real: number | null;
  pnl_real: number | null;
  pnl_plano: number | null;
  respeitou_plano: boolean | null;
  antecipou_stop: boolean | null;
  parcial_emocional: boolean | null;
  mudou_alvo: boolean | null;
  notas: string | null;
  gatilho?: GatilhoTrade | null;
  contexto_1h?: Contexto1h | null;
  setup_c_modo?: SetupCModo | null;
  origem?: "CHECKLIST" | "PROFIT" | "SQL" | null;
  profit_chave?: string | null;
  erro_tipo?: string | null;
  escalonado?: boolean | null;
  risco_inicial_rs?: number | null;
  execucao?: "A" | "B" | "C" | null;
}

/**
 * Todos os trades registrados pelo checklist, do mais recente para o mais antigo.
 */
export async function listarTrades(): Promise<TradeHistorico[]> {
  if (modoDemo()) return tradesDemoDaConta(getDataSaoPaulo());
  return buscarTrades({ campoOrdem: "hora_entrada", asc: false });
}

/**
 * Trades do banco da conta ativa, com a data da sessão e a estratégia. Uma consulta só para as
 * três listagens: o filtro de conta (e o de datas) vai pela sessão do trade.
 */
async function buscarTrades(o: {
  fechados?: boolean;
  de?: string;
  ate?: string;
  campoOrdem: "hora_entrada" | "hora_saida";
  asc: boolean;
}): Promise<TradeHistorico[]> {
  const conta = contaAtivaId();
  const filtraSessao = Boolean(conta || o.de || o.ate);
  const ordem = o.asc ? { ascending: true, nullsFirst: false } : { ascending: false };
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const mapear = (t: any) => ({
    ...t,
    data: t.copa_sessions?.data ?? t.hora_entrada?.slice(0, 10) ?? "",
    strategy_id: t.copa_strategy_versions?.strategy_id ?? "",
  });

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  let q: any = supabase
    .from("copa_trades")
    .select(`*, copa_sessions${filtraSessao ? "!inner" : ""}(data), copa_strategy_versions(strategy_id)`);
  if (o.fechados) q = q.eq("status", "FECHADO");
  if (conta) q = q.eq("copa_sessions.conta_id", conta);
  if (o.de) q = q.gte("copa_sessions.data", o.de);
  if (o.ate) q = q.lte("copa_sessions.data", o.ate);
  const { data, error } = await q.order(o.campoOrdem, ordem);

  if (!error) return (data || []).map(mapear);
  if (!filtraSessao) throw new Error(`Erro ao buscar trades: ${error.message}`);

  // Fallback caso o filtro em join dê erro na sintaxe: busca tudo e filtra aqui
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  let f: any = supabase.from("copa_trades").select("*, copa_sessions(data, conta_id), copa_strategy_versions(strategy_id)");
  if (o.fechados) f = f.eq("status", "FECHADO");
  const { data: todos, error: errFallback } = await f.order(o.campoOrdem, ordem);
  if (errFallback) throw new Error(`Erro ao buscar trades: ${errFallback.message}`);

  return (todos || [])
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    .filter((t: any) => !conta || t.copa_sessions?.conta_id === conta)
    .map(mapear)
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    .filter((t: any) => (!o.de || t.data >= o.de) && (!o.ate || t.data <= o.ate));
}

/**
 * Todos os trades fechados, ordenados por hora_saida ASC (o "Tudo" da Visão Geral).
 */
export async function listarTradesFechados(): Promise<TradeHistorico[]> {
  const ordem = (a: TradeHistorico, b: TradeHistorico) => (a.hora_saida ?? "￿").localeCompare(b.hora_saida ?? "￿");
  if (modoDemo()) return tradesDemoDaConta(getDataSaoPaulo()).filter((t) => t.status === "FECHADO").sort(ordem);
  return buscarTrades({ fechados: true, campoOrdem: "hora_saida", asc: true });
}

/**
 * Trades fechados do mês especificado (ano, mês 1..12), ordenados por hora_saida ASC.
 * Filtra pela data da sessão (copa_sessions.data) entre o primeiro e o último dia do mês.
 */
export async function listarTradesDoMes(
  ano: number,
  mes: number
): Promise<TradeHistorico[]> {
  const mesStr = String(mes).padStart(2, "0");
  const dataInicio = `${ano}-${mesStr}-01`;
  const ultimoDia = new Date(ano, mes, 0).getDate();
  const dataFim = `${ano}-${mesStr}-${String(ultimoDia).padStart(2, "0")}`;
  if (modoDemo()) {
    const hoje = getDataSaoPaulo();
    if (getContaAtiva().tipo !== "PROVA") return tradesDemoDoMes(ano, mes, hoje);
    return tradesDemoProva(hoje)
      .filter((t) => t.data >= dataInicio && t.data <= dataFim)
      .sort((a, b) => String(a.hora_saida).localeCompare(String(b.hora_saida)));
  }
  return buscarTrades({ fechados: true, de: dataInicio, ate: dataFim, campoOrdem: "hora_saida", asc: true });
}

/**
 * Trades fictícios do modo demonstração para a conta ativa. A conta real mostra os três meses
 * de sempre (do mais recente para o mais antigo); a prova, os pregões curtos de uma prova em
 * andamento. A listagem mensal só filtra o que sobra.
 */
function tradesDemoDaConta(hoje: string): TradeHistorico[] {
  return getContaAtiva().tipo === "PROVA" ? tradesDemoProva(hoje) : tradesDemo(hoje);
}

/**
 * Registra a abertura de um trade em duas etapas:
 * 1. insere em copa_trades
 * 2. insere todos os itens em copa_trade_items
 * Se o passo 2 falhar, apaga o trade do passo 1 e propaga o erro.
 */
export async function registrarTrade(input: TradeInput): Promise<string> {
  // Trava na gravacao, e nao so na tela: nenhum caminho da interface consegue
  // registrar um mercado fora do operacional.
  if (!mercadoPermitido(input.mercado)) {
    throw new Error(`${input.mercado} fora do operacional: so WIN`);
  }

  // Trava na gravação para os novos campos obrigatórios (FR-005)
  validarCamposNovosTrade(input);

  // Prova da mesa: o risco por trade tem teto (SPEC_CONTAS.md). O resto dos limites da prova
  // (dia, total, meta) depende do acumulado e fica no gate da tela.
  const conta = getContaAtiva();
  if (conta.tipo === "PROVA") {
    const risco = riscoDoTradeRs(input.entrada, input.stop, input.contratos);
    if (risco > conta.max_risco_trade_rs) {
      throw new Error(`risco de R$ ${Math.round(risco)} acima do máximo de R$ ${conta.max_risco_trade_rs} por trade`);
    }
  }

  const sessionId = await getSessaoFechadaDoDia();
  const versionId = await getVersaoVigente(input.strategy_id);

  if (!versionId) {
    throw new Error(`Nenhuma versão vigente encontrada para a estratégia: ${input.strategy_id}`);
  }

  const { data: trade, error: errTrade } = await supabase
    .from("copa_trades")
    .insert({
      session_id: sessionId,
      version_id: versionId,
      mercado: input.mercado,
      direcao: input.direcao,
      janela: input.janela,
      hora_entrada: new Date().toISOString(),
      score: input.score,
      score_minimo: input.score_minimo,
      grade: input.grade,
      entrada: input.entrada,
      stop: input.stop,
      alvo: input.alvo,
      contratos: input.contratos,
      rr_planejado: input.rr_planejado,
      status: "ABERTO",
      notas: input.notas || "",
      screenshot_path: input.screenshot_path || null,
      gatilho: input.gatilho,
      contexto_1h: input.contexto_1h,
      setup_c_modo: input.setup_c_modo || null,
    })
    .select("id")
    .single();

  if (errTrade) {
    throw new Error(errTrade.message);
  }

  const tradeId = trade.id;

  const itemsToInsert = input.itens.map((it) => ({
    trade_id: tradeId,
    item_id: it.item_id,
    tipo: it.tipo,
    checked: it.checked,
    peso_no_momento: it.peso_no_momento,
  }));

  const { error: errItems } = await supabase
    .from("copa_trade_items")
    .insert(itemsToInsert);

  if (errItems) {
    // Apaga o trade criado no passo 1 e propaga o erro real
    await supabase.from("copa_trades").delete().eq("id", tradeId);
    throw new Error(errItems.message);
  }

  return tradeId;
}

/**
 * Fecha um trade aberto calculando pontos_real, pnl_real, pnl_plano, gravando a nota da
 * execucao na coluna execucao e prefixando as notas com [EXEC:A], [EXEC:B] ou [EXEC:C].
 */
export async function fecharTrade(id: string, f: FechamentoInput): Promise<void> {
  const { data: trade, error: errFetch } = await supabase
    .from("copa_trades")
    .select("id, entrada, stop, alvo, contratos, mercado, direcao, notas")
    .eq("id", id)
    .single();

  if (errFetch || !trade) {
    throw new Error(`Trade ${id} não encontrado: ${errFetch?.message || "Registro inexistente"}`);
  }

  const sinal = trade.direcao === "COMPRA" ? 1 : -1;
  const valorPonto = trade.mercado === "WIN" ? 0.2 : 10.0;
  const pontosReal = (f.saida - trade.entrada) * sinal;
  const pnlReal = Number((pontosReal * trade.contratos * valorPonto).toFixed(2));

  let pnlPlano = pnlReal;
  if (f.motivo_saida === "ALVO" || f.motivo_saida === "STOP") {
    pnlPlano = pnlReal;
  } else if (f.motivo_saida === "MANUAL") {
    if (f.desfecho_plano === "BATEU_ALVO") {
      const pontosPlano = (trade.alvo - trade.entrada) * sinal;
      pnlPlano = Number((pontosPlano * trade.contratos * valorPonto).toFixed(2));
    } else if (f.desfecho_plano === "BATEU_STOP") {
      const pontosPlano = (trade.stop - trade.entrada) * sinal;
      pnlPlano = Number((pontosPlano * trade.contratos * valorPonto).toFixed(2));
    } else {
      pnlPlano = pnlReal;
    }
  }

  const prefixo = `[EXEC:${f.execucao}]`;
  const notasFinal = f.notas && f.notas.trim() ? `${prefixo} ${f.notas.trim()}` : prefixo;

  const campos = {
    status: "FECHADO",
    saida: f.saida,
    hora_saida: new Date().toISOString(),
    motivo_saida: f.motivo_saida,
    desfecho_plano: f.desfecho_plano ?? null,
    pontos_real: Number(pontosReal.toFixed(2)),
    pnl_real: pnlReal,
    pnl_plano: pnlPlano,
    respeitou_plano: f.respeitou_plano,
    antecipou_stop: f.antecipou_stop,
    parcial_emocional: f.parcial_emocional,
    mudou_alvo: f.mudou_alvo,
    notas: notasFinal,
  };
  let { error: errUpdate } = await supabase
    .from("copa_trades")
    .update({ ...campos, execucao: f.execucao })
    .eq("id", id);

  // Banco sem a coluna execucao (migration_execucao.sql nao rodada): fecha o trade mesmo
  // assim; a nota fica no prefixo [EXEC:X] das notas, que notaExecucao() tambem le.
  if (errUpdate && /execucao/.test(errUpdate.message)) {
    ({ error: errUpdate } = await supabase.from("copa_trades").update(campos).eq("id", id));
  }

  if (errUpdate) {
    throw new Error(errUpdate.message);
  }
}

// -----------------------------------------------------------------------------
// RITUAL DE PRÉ-SESSÃO
// -----------------------------------------------------------------------------

export interface PreSessao {
  id: string | null;
  data: string;
  phase_id: string | null;
  bias_d1: "COMPRA" | "VENDA" | "INDEFINIDO";
  bias_h1: "COMPRA" | "VENDA" | "INDEFINIDO";
  contexto: "TENDENCIA" | "RANGE" | "INDEFINIDO";
  niveis: Array<{ label: string; preco: string }>;
  agenda: Array<{ evento: string; horario: string; impacto: "ALTO" | "MEDIO" | "BAIXO" }>;
  sono: number;
  tilt: number;
  pressao: number;
  setup_do_dia: "POR_HORA" | "reversao_htf" | "continuidade_tendencia" | "varrida_barra_10" | "NENHUM" | null;
  contratos_declarados: number | null;
  screenshot_path: string | null;
  fechada_em: string | null;
  notas: string;
}

/**
 * O que falta para poder fechar. Vazio = pode fechar.
 * Espelha o CHECK chk_presessao_completa do banco.
 */
export function pendenciasDaPreSessao(p: PreSessao): string[] {
  const pendencias: string[] = [];

  if (!p?.screenshot_path) {
    pendencias.push("print do gráfico HTF não anexado");
  }

  if (!p?.bias_h1 || p.bias_h1 === "INDEFINIDO") {
    pendencias.push("bias H1 não definido");
  }

  if (!p?.contexto || p.contexto === "INDEFINIDO") {
    pendencias.push("contexto não definido");
  }

  if (!p?.niveis || p.niveis.length < 2) {
    pendencias.push("marque ao menos 2 níveis de liquidez ou array");
  }

  if (!p?.setup_do_dia) {
    pendencias.push("plano do dia não escolhido");
  }

  if (p?.setup_do_dia !== "NENHUM" && (!p?.contratos_declarados || p.contratos_declarados <= 0)) {
    pendencias.push("tamanho não declarado");
  } else if (p?.contratos_declarados && p.contratos_declarados > getContaAtiva().max_contratos) {
    pendencias.push(`tamanho acima do máximo de ${getContaAtiva().max_contratos} contratos`);
  }

  return pendencias;
}

/**
 * Retorna a pré-sessão de hoje do usuário em America/Sao_Paulo.
 * Se ainda não existir registro no banco, devolve os valores padrão abertos.
 */
export async function getPreSessaoDeHoje(): Promise<PreSessao> {
  const hoje = getDataSaoPaulo();
  const { data, error } = await daConta(supabase
    .from("copa_sessions")
    .select("*")
    .eq("data", hoje))
    .maybeSingle();

  if (error) {
    throw new Error(`Erro ao buscar pré-sessão de hoje: ${error.message}`);
  }

  if (!data) {
    return {
      id: null,
      data: hoje,
      phase_id: null,
      bias_d1: "INDEFINIDO",
      bias_h1: "INDEFINIDO",
      contexto: "INDEFINIDO",
      niveis: [],
      agenda: [],
      sono: 3,
      tilt: 0,
      pressao: 0,
      setup_do_dia: null,
      contratos_declarados: null,
      screenshot_path: null,
      fechada_em: null,
      notas: "",
    };
  }

  return {
    id: data.id,
    data: data.data || hoje,
    phase_id: data.phase_id || null,
    bias_d1: data.bias_d1 || "INDEFINIDO",
    bias_h1: data.bias_h1 || "INDEFINIDO",
    contexto: data.contexto || "INDEFINIDO",
    niveis: Array.isArray(data.niveis) ? data.niveis : [],
    agenda: Array.isArray(data.agenda) ? data.agenda : [],
    sono: data.sono ?? 3,
    tilt: data.tilt ?? 0,
    pressao: data.pressao ?? 0,
    setup_do_dia: data.setup_do_dia || null,
    contratos_declarados: data.contratos_declarados || null,
    screenshot_path: data.screenshot_path || null,
    fechada_em: data.fechada_em || null,
    notas: data.notas || "",
  };
}

/**
 * Salva (cria ou atualiza) os campos da pré-sessão no banco de dados.
 */
export async function salvarPreSessao(p: Partial<PreSessao>): Promise<string> {
  const hoje = getDataSaoPaulo();

  const { data: existing, error: errSelect } = await daConta(supabase
    .from("copa_sessions")
    .select("id, phase_id")
    .eq("data", hoje))
    .maybeSingle();

  if (errSelect) {
    throw new Error(`Erro ao verificar sessão: ${errSelect.message}`);
  }

  const payload: any = {};
  if (p.bias_d1 !== undefined) payload.bias_d1 = p.bias_d1;
  if (p.bias_h1 !== undefined) payload.bias_h1 = p.bias_h1;
  if (p.contexto !== undefined) payload.contexto = p.contexto;
  if (p.niveis !== undefined) payload.niveis = p.niveis;
  if (p.agenda !== undefined) payload.agenda = p.agenda;
  if (p.sono !== undefined) payload.sono = p.sono;
  if (p.tilt !== undefined) payload.tilt = p.tilt;
  if (p.pressao !== undefined) payload.pressao = p.pressao;
  if (p.setup_do_dia !== undefined) payload.setup_do_dia = p.setup_do_dia;
  if (p.contratos_declarados !== undefined) payload.contratos_declarados = p.contratos_declarados;
  if (p.screenshot_path !== undefined) payload.screenshot_path = p.screenshot_path;
  if (p.notas !== undefined) payload.notas = p.notas;

  if (existing?.id) {
    const { error: errUpdate } = await supabase
      .from("copa_sessions")
      .update(payload)
      .eq("id", existing.id);

    if (errUpdate) {
      throw new Error(`Erro ao atualizar pré-sessão: ${errUpdate.message}`);
    }
    return existing.id;
  }

  const { data: inserted, error: errInsert } = await supabase
    .from("copa_sessions")
    .insert({
      data: hoje,
      ...(contaAtivaId() ? { conta_id: contaAtivaId() } : {}),
      ...payload,
    })
    .select("id")
    .single();

  if (errInsert) {
    throw new Error(`Erro ao criar pré-sessão: ${errInsert.message}`);
  }

  return inserted.id;
}

/**
 * Fecha a pré-sessão do dia se não houver pendências.
 */
export async function fecharPreSessao(): Promise<void> {
  const sess = await getPreSessaoDeHoje();
  const pendencias = pendenciasDaPreSessao(sess);
  if (pendencias.length > 0) {
    throw new Error(`Pré-sessão incompleta: ${pendencias.join(", ")}`);
  }

  const agoraIso = new Date().toISOString();
  const hoje = getDataSaoPaulo();

  const { error } = await daConta(supabase
    .from("copa_sessions")
    .update({ fechada_em: agoraIso })
    .eq("data", hoje));

  if (error) {
    throw new Error(`Erro ao fechar pré-sessão: ${error.message}`);
  }
}

/**
 * Zera fechada_em e registra a reabertura no notas da sessão.
 */
export async function reabrirPreSessao(motivo: string): Promise<void> {
  const hoje = getDataSaoPaulo();
  const { data: session, error: errFetch } = await daConta(supabase
    .from("copa_sessions")
    .select("notas")
    .eq("data", hoje))
    .maybeSingle();

  if (errFetch || !session) {
    throw new Error(`Sessão de hoje não encontrada: ${errFetch?.message || ""}`);
  }

  const formatter = new Intl.DateTimeFormat("pt-BR", {
    timeZone: "America/Sao_Paulo",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  const hhmm = formatter.format(new Date());

  const linhaReabertura = `[REABERTA ${hhmm}] ${motivo.trim()}`;
  const notasAtuais = session.notas ? session.notas.trim() : "";
  const novasNotas = notasAtuais ? `${notasAtuais}\n${linhaReabertura}` : linhaReabertura;

  const { error: errUpdate } = await daConta(supabase
    .from("copa_sessions")
    .update({
      fechada_em: null,
      notas: novasNotas,
    })
    .eq("data", hoje));

  if (errUpdate) {
    throw new Error(`Erro ao reabrir pré-sessão: ${errUpdate.message}`);
  }
}
