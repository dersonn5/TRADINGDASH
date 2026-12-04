-- 04/12/2026 (decisao do operador): na prova, o stop de cada trade varia, ate R$ 600
-- (300 pts com 10 contratos). A perda maxima do dia continua R$ 800, e so as perdas do dia
-- consomem essa margem (o lucro nao devolve espaco): isso fica no codigo, em lib/prova.ts.
-- Era R$ 400 fixo (migration_prova_10ctt.sql). Rodar no SQL Editor do Supabase.

UPDATE copa_contas
   SET max_risco_trade_rs = 600
 WHERE tipo = 'PROVA';

-- Conferencia: a prova deve mostrar 10 contratos e 600
SELECT nome, tipo, status, max_contratos, max_risco_trade_rs, max_perdas_seguidas, max_operacoes_dia
  FROM copa_contas
 ORDER BY criada_em;
