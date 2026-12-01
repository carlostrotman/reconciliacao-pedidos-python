# DECISOES

**Como rodar:** `python reconciliar.py`, na pasta com os dois CSVs originais.
O script gera `relatorio\\\_divergencias.csv` e imprime as contagens e o impacto em dinheiro.

\---

## 1\. Decisões tomadas

### 1.1 Ordem dos eventos

* **Situação:** O log da origem chega fora de ordem cronológica.
* **Decisão:** Ordenei os registros pelo carimbo de data e hora do evento (atualizado\_em), e não pela posição da linha no CSV.
* **Descartei:** Considerar a última linha física do arquivo como o estado final. No pedido 10138, por exemplo, a linha CANCELADO aparece depois de PAGO no arquivo, mas pelo horário PAGO é o evento mais recente.

### 1.2 Linhas 100% repetidas

* **Origem (5 linhas):** Removi antes da análise, porque a fila de mensagens pode entregar o mesmo evento mais de uma vez e o log funciona apenas como histórico.
* **Destino (1 caso, o pedido 10002):** Removi a cópia extra para não enviesar a comparação campo a campo, mas registrei no relatório como duplicado\_identico\_no\_destino. O destino deveria ter apenas uma linha por pedido, e quem soma a coluna de valor diretamente acaba contando o pedido 10002 duas vezes (+R$ 1.912,59).

### 1.3 Estado atual do pedido

* **Decisão:** Assumi como estado vigente o último evento cronológico de cada pedido. Quando o último evento é uma exclusão (D), considero que o pedido não deve existir no destino.
* **Pedidos recriados após exclusão (10011, 10029, 10126):** Vale o evento mais recente, mesmo que tenha ocorrido depois de um D. O próprio destino também reflete essa recriação. Descartei ignorar eventos posteriores a uma exclusão porque eles fazem parte do histórico válido registrado no log.

### 1.4 Fuso horário

* **Situação:** A origem registra o fuso -03:00, enquanto o destino grava as datas sem indicação de fuso, mas em UTC.
* **Decisão:** Converti ambas as colunas para UTC antes de comparar. Sem esse ajuste, todas as 122 datas pareceriam divergentes; após a conversão, 112 coincidem e apenas 10 divergem de fato.

### 1.5 Status

* **Situação:** O destino apresenta valores com espaços sobrando ou em letras minúsculas (como  PAGO e pago).
* **Decisão:** Padronizei os textos removendo espaços nas pontas e convertendo para maiúsculas antes da comparação.
* **Efeito:** As divergências de status caíram de 20 para 4, evitando 16 falsos positivos que eram apenas diferença de formatação.

### 1.6 Valor

* **Situação:** Comparei o valor exato com duas casas decimais, sem aplicar margem de tolerância.
* **Decisão:** Diferenças de centavos (4 pedidos). Reportei como divergência normal (dif\_valor), sem criar uma regra arbitrária de tolerância (como R$ 0,05), deixando o critério de aceite para a gestão.
* **Situação:** Valor vazio na origem contra `0.00` no destino (10064, 10098, 10119):  na origem.
* **Decisão:** Reportado como `dif\\\\\\\_valor`, mostrando `(vazio)`

### 1.7 Formato do relatório

* **Decisão:** Gerei uma linha por campo divergente, e não uma linha consolidada por pedido. Assim o relatório fica mais detalhado: o pedido 10050 aparece em 3 linhas (status, valor, data).
* **Motivo:** Dá mais visibilidade ao que precisa ser corrigido. O pedido 10050, por exemplo, aparece em 3 linhas separadas (status, valor e data). Por isso o relatório tem 44 linhas distribuídas em 37 pedidos distintos. Descartei agrupar tudo em um rótulo genérico como dif\_multiplos, porque esconderia quais campos realmente falharam.

### 1.8 Denominador

* **Decisão:** Adotei 150 como denominador total, abrangendo todos os pedidos que aparecem no log da origem. Assim, cada pedido cai em um único grupo sem sobreposição: 113 corretos e 37 com algum tipo de divergência (24,7%).
* **Observação:** Esse total de 150 inclui 12 pedidos excluídos na origem que também não estão no destino; caso o cálculo fosse feito apenas sobre os 138 pedidos ativos/reportáveis, a taxa de divergência seria de 26,8%.

### 1.9 Impacto em dinheiro

* **Premissa de faturamento:** Soma do valor dos pedidos não cancelados.
* **Base comparada:** O valor "real" vem do estado atual da origem; o valor de "relatório" reflete as 137 linhas do destino exatamente como são somadas hoje (incluindo repetições). Valores vazios entram como zero na conta, o que deixa o faturamento real conservador/subestimado.
* **Resultado:** O destino apresenta R$ 7.487,00 a mais que o real. Os 3 casos de empate na origem ficam fora dessa soma e geram uma faixa de variação de −R$ 3.378,80 a +R$ 793,43. Se os pedidos cancelados entrassem na conta, a diferença subiria para R$ 17.380,01.

### 1.10 Pedidos ausentes: atraso de carga?

* **Análise:** Verifiquei se os 5 pedidos ausentes no destino poderiam ser apenas atraso na carga. Não parece ser o caso, porque o destino já possui registros até 21/07, enquanto o último evento desses 5 pedidos ocorreu entre 15/05 e 02/07.

### 1.11 Pedidos sem evento de criação (10013, 10059, 10081, 10103)

* **Decisão:** A captura do log provavelmente começou depois que esses pedidos já haviam sido criados. Considerei o último evento registrado normalmente e não os apontei como erro.

\---

## 2\. Casos sem resposta única

### 2.1 Empate de horário na origem (10054, 10105, 10149)

* **Cenário:** Dois eventos do mesmo pedido registrados no mesmo minuto, mas com status ou valores diferentes. Como ambos os sistemas gravam apenas até o minuto (todos os segundos são :00), o horário não serve para desempatar.
* **Decisão:** Optei por não forçar um desempate automático (empate\_na\_origem) e deixei esses 3 pedidos fora do cálculo financeiro. Descartei usar a última linha física do arquivo porque a fila não garante ordem de chegada, e também descartei criar uma hierarquia artificial de status para não correr o risco de contabilizar como faturado um pedido que foi cancelado.
* **Observação:** O destino chegou a gravar uma das duas linhas em cada caso (e em 2 deles não foi a linha PAGO), mas usar o destino para validar a própria origem seria circular. Como são apenas 3 pedidos em 150 (2%), a revisão manual é totalmente viável.

### 2.2 Pedidos duplicados no destino com conteúdo conflitante (10032, 10079, 10127)

* **Decisão:** Há duas linhas para o mesmo pedido no mesmo minuto com status diferentes no destino. Em vez de escolher arbitrariamente uma das linhas, removi o pedido da base limpa do destino e o reportei como duplicado\_no\_destino.

### 2.3 Valor vazio (10064, 10098, 10119)

* **Decisão:** O último evento da origem veio sem valor preenchido (embora eventos anteriores tivessem), enquanto o destino gravou 0.00. Como o valor final real é desconhecido, optei por reportar a divergência em vez de repetir o valor anterior ou assumir zero automaticamente.

### 2.4 Diferenças de centavos (10020, 10031, 10045, 10141)

* **Decisão:** Diferenças entre R$ 0,01 e R$ 0,03 com sinais positivos e negativos (saldo líquido de −R$ 0,02), o que indica possível arredondamento entre sistemas. Reportei sem aplicar tolerância para que a gestão decida o tratamento.

### 2.5 Cliente que muda no histórico (10004, 10027, 10114, 10128)

* **Decisão:** A alteração de cliente ocorre em um evento de atualização (U), sem exclusão (D) ou nova inserção (I) prévia, acompanhada de mudança de status ou valor. Pode ser uma edição cadastral ou reaproveitamento de identificador sem registro de exclusão. Como o estado final da origem coincide com o destino, não apontei como divergência.

### 2.6 Cliente diferente nos dois lados (10001, 10003, 10140)

* **Decisão:** A origem mantém o mesmo cliente em todo o histórico, mas o destino registra outro código, sempre com uma diferença exata de +23, sugerindo alguma falha sistemática na integração. Considerei a origem como referência e reportei como dif\_cliente.

### 2.6b Só a data difere (4 pedidos)

* **Decisão:** Cliente, status e valor coincidem nos dois lados, mas a data gravada no destino é diferente. Reportei como dif\_data para dar visibilidade da diferença de timestamp entre os sistemas.

### 2.7 Status que "volta atrás"

* **Cenário:** Casos como o 10029 (ENTREGUE → CANCELADO → ENTREGUE) e o 10004 (ENTREGUE → ENVIADO), que podem refletir tanto o fluxo operacional real quanto um evento recebido fora de janela.
* **Decisão:** Segui estritamente a ordem cronológica do carimbo de data/hora, sem reordenar eventos por suposição de fluxo de negócio.

### 2.8 O que conta como faturamento

* **Decisão:** Considerei apenas os pedidos não cancelados. Como a base não traz confirmação bancária de pagamento efetivado, pedidos com status NOVO também entram na soma. Se todos os registros fossem somados sem filtro de cancelamento, a diferença saltaria de R$ 7,5 mil para R$ 17,4 mil.

### 2.9 Fantasmas (10010, 10024, 10026, 10038, 10056)

* **Decisão:** Foram excluídos na origem (D), mas permanecem ativos no destino com o estado anterior à exclusão (enquanto outras 12 exclusões foram processadas corretamente). Reportei como divergência, levantando a hipótese de falha na propagação do evento de exclusão.

\---

## 3\. Premissas

* A base de origem é a fonte oficial da verdade e o destino deve espelhar seu estado atual.
* O destino armazena datas em UTC mesmo sem exibir o indicador de fuso (validado pela coincidência de 112 das 122 datas após a conversão).
* id\_pedido é a chave única de identificação do pedido entre os dois sistemas.
* Faturamento corresponde à soma dos valores dos pedidos com status diferente de CANCELADO.
* Pedidos excluídos (D) na origem não devem permanecer listados no destino (critério confirmado nos 12 pedidos excluídos que não constam no destino).

\---

## 4\. Limitações

* **Tratamento de empates:** Pedidos com empate de horário foram isolados por inteiro. Nos 3 casos encontrados, o empate ocorreu justamente nos dois últimos eventos, mas se ocorresse no meio do histórico o pedido inteiro seria descartado da comparação.
* **Subestimação por valor vazio:** Como valores vazios na origem entram como zero no cálculo financeiro, o faturamento real calculado representa um piso conservador.
* **Ausência de log de carga do destino:** Sem a data e hora exatas em que cada registro foi gravado no destino, não é possível comprovar tecnicamente atrasos de sincronização além da comparação dos timestamps dos eventos.
* **Causa raiz das falhas:** As hipóteses levantadas (falha na propagação de exclusões e deslocamento de +23 no código do cliente) dependem de inspeção no código do pipeline de integração para confirmação definitiva.
* **Validação:** O script conta com verificações internas (assert) garantindo unicidade de pedido após a limpeza, mas ainda não possui suíte de testes unitários automatizados.
* **Cenário com volume 1.000 vezes maior:** Processar tudo em memória com pandas tornaria ordenações, merge e groupby lentos ou inviáveis. Em escala, eu migraria o processamento para SQL (ou motor distribuído), utilizando funções de janela (ROW\_NUMBER() particionado por id\_pedido e ordenado por atualizado\_em) para extrair o estado mais recente de forma incremental por janela de data, além de substituir a revisão manual de empates por uma regra formal definida com o negócio e monitoramento contínuo da taxa de ocorrências.

\---

## 5\. Uso de IA

* Utilizei ferramentas de apoio (Claude e Gemini) como suporte técnico durante o desenvolvimento para revisar a sintaxe de manipulação em pandas, validar hipóteses exploratórias nos dados e estruturar a organização do código e da documentação.**Gemini**
* Toda a definição das regras de reconciliação, análise dos casos de borda, validação cruzada das contagens (fechando os 150 pedidos sem sobreposição) e conferência do código final foram conduzidas por mim.

