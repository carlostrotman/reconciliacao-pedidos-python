# Resumo: conferência entre o sistema de pedidos e o relatório comercial

## O tamanho do problema

Analisei **150 pedidos**. **37 deles (cerca de 25%)** aparecem no relatório de forma
diferente da que estão no sistema de pedidos. Os outros 113 estão corretos.

| Problema | Pedidos |
|---|---|
| Existe no sistema e **não aparece** no relatório | 5 |
| Foi **excluído** no sistema e **continua aparecendo** no relatório | 5 |
| Aparece **duas vezes** no relatório | 4 |
| Aparece com **informação diferente** do sistema (valor, data, status ou cliente) | 20 |
| **Não dá para saber** qual é o estado correto (dois registros no mesmo minuto) | 3 |
| **Total** | **37** |

## Impacto em dinheiro

Considerando que pedido cancelado não entra no faturamento, o relatório mostra
**R$ 7.487,00 a mais** do que o faturamento real, cerca de 3,4%.

Esse total líquido engana, porque os erros se compensam:

- **R$ 20,6 mil a mais** no relatório (pedidos excluídos que continuam aparecendo e pedidos duplicados).
- **R$ 13,1 mil a menos** no relatório (pedidos que não aparecem e pedidos com informação diferente).

Três ressalvas sobre esse número:

- Os 3 pedidos de estado indeterminável podem mover a diferença para algo entre **R$ 4,1 mil e R$ 8,3 mil**.
- Se pedido cancelado **contasse** no faturamento, a diferença seria de **R$ 17,4 mil**.
- Três pedidos não têm valor registrado no sistema e não entram na conta, então o faturamento real pode ser maior.

## Por onde começar

Eu começaria pelos **5 pedidos que existem no sistema e não aparecem no relatório**.
São **R$ 11,2 mil em vendas que o comercial não enxerga**, o maior efeito negativo
entre todos os problemas. Os outros erros aparecem no relatório, ainda que com
valor errado. Uma venda que não aparece não pode nem ser questionada.

## O que depende de decisão da gestão

- Qual dos dois registros vale nos 3 pedidos de estado indeterminável.
- Se pedido cancelado entra ou não no faturamento.
- O que fazer com os 3 pedidos sem valor e com as diferenças de poucos centavos.

O relatório completo, pedido a pedido, está em `relatorio_divergencias.csv`.
