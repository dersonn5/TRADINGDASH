-- RPP: a perna precisa fazer 800 pts ATE 09:10 (03/12/2026). Pode rodar de novo.
--
-- Por que (candles de 1 min, perna de 800 pts a partir das 09:00, volta de 75% ate 12:00):
--   perna que faz 800 pts ate 09:10: voltou em 56 de 70 dias (abr-set), 12 de 16
--   (26/09-13/11) e 7 de 7 (16/11-03/12);
--   perna mais lenta: 0 de 6 desde 16/11, todos viraram tendencia de 1.600 a 5.800 pts.
-- Vale para a prova e para a conta real (o checklist do RPP e um so).

UPDATE copa_strategy_items i
   SET label = 'A primeira perna fez 800 pts ou mais ATE 09:10 (a partir da abertura das 09:00)',
       ajuda = 'Anotar a abertura das 09:00 e a hora em que a perna passou dos 800 pts. Depois das 09:10 nao e este setup: desde 16/11 a perna lenta virou tendencia em 6 de 6 dias.'
  FROM copa_strategy_versions v
 WHERE v.id = i.version_id
   AND v.strategy_id = 'primeira_perna'
   AND i.item_id = 'k1';

-- Conferencia: o k1 com o texto novo
SELECT v.versao, i.item_id, i.tipo, i.label
  FROM copa_strategy_items i JOIN copa_strategy_versions v ON v.id = i.version_id
 WHERE v.strategy_id = 'primeira_perna' AND i.item_id = 'k1';
