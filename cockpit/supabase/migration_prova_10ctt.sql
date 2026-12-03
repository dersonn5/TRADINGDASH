-- =============================================================================
-- MIGRACAO - PROVA COM 10 CONTRATOS, STOP DE 200 PTS (03/12/2026)
-- =============================================================================
-- Decisao do operador em 03/12/2026: 10 contratos fixos ate o fim da prova, stop de ate
-- 200 pts = R$ 400 por trade. 2 stops = R$ 800, a perda maxima do dia; meta do dia de
-- R$ 1.700 (as duas ficam no app, lib/prova.ts). Continuam: 3 trades no dia, 2 stops encerram.
-- Idempotente: pode rodar mais de uma vez.

UPDATE copa_contas
   SET max_contratos = 10,
       max_risco_trade_rs = 400,
       max_perdas_seguidas = 2,
       max_operacoes_dia = 3
 WHERE tipo = 'PROVA';

-- Conferencia: a conta da prova com 10 / 400 / 2 / 3.
SELECT nome, tipo, status, max_contratos, max_risco_trade_rs, max_perdas_seguidas, max_operacoes_dia
  FROM copa_contas
 WHERE tipo = 'PROVA';
