import pandas as pd

# =====================================================
# PARTE 1A: TRATAR A ORIGEM (log de eventos)
# =====================================================

# Lê tudo como string para o pandas não alterar formatos ou tipos automaticamente
origem = pd.read_csv("pedidos_origem.csv", dtype=str, keep_default_na=False)

# Padroniza o timestamp em UTC para comparar eventos no mesmo fuso
origem["momento"] = pd.to_datetime(origem["atualizado_em"], utc=True)

# Ordena por pedido e em ordem cronológica de atualização
origem = origem.sort_values(["id_pedido", "momento"])

# Remove linhas exatamente iguais (duplicidade exata de evento)
origem_sem_repetidas = origem.drop_duplicates()

# Identifica pedidos com mais de um evento no mesmo instante (keep=False marca todos do grupo)
eventos_empatados = origem_sem_repetidas[
    origem_sem_repetidas.duplicated(subset=["id_pedido", "momento"], keep=False)
]

# Extrai os IDs únicos dos pedidos empatados
ids_empatados_origem = eventos_empatados["id_pedido"].unique()

# Isola esses pedidos para análise manual em vez de assumir qual evento vale
origem_sem_empatados = origem_sem_repetidas[
    origem_sem_repetidas["id_pedido"].isin(ids_empatados_origem) == False
]

# Pega o último registro cronológico de cada pedido como estado atual
estado_atual_origem = origem_sem_empatados.drop_duplicates(
    subset=["id_pedido"], keep="last"
)

# Conta quantos pedidos terminaram com operação de exclusão (D) antes de filtrar
qtd_excluidos = (estado_atual_origem["operacao"] == "D").sum()

# Remove pedidos cujo último evento é exclusão (D)
estado_atual_origem = estado_atual_origem[estado_atual_origem["operacao"] != "D"]

print("ORIGEM")
print("  linhas lidas:", len(origem))
print("  depois de tirar repetidas idênticas:", len(origem_sem_repetidas))
print("  pedidos empatados:", list(ids_empatados_origem))
print("  pedidos cujo último evento é D:", qtd_excluidos)
print("  pedidos que existem hoje:", len(estado_atual_origem))

# Garante unicidade do id_pedido no estado final da origem
repetidos_origem = estado_atual_origem["id_pedido"].duplicated().sum()
assert repetidos_origem == 0, "ERRO: ainda há pedido repetido na origem"

# =====================================================
# PARTE 1B: TRATAR O DESTINO (tabela consolidada)
# =====================================================

# Mantém como string para preservar zeros à esquerda e formatação numérica original
destino = pd.read_csv("pedidos_destino.csv", dtype=str, keep_default_na=False)

# Remove linhas 100% idênticas
destino_sem_repetidas = destino.drop_duplicates()

# Registra quais pedidos tinham cópias exatas no destino (a partir da segunda ocorrência)
destino_copias_identicas = destino[destino.duplicated(keep="first")]
ids_identicos_destino = destino_copias_identicas["id_pedido"].unique()

# Busca pedidos que ainda aparecem mais de uma vez com dados diferentes
destino_duplicado = destino_sem_repetidas[
    destino_sem_repetidas.duplicated(subset=["id_pedido"], keep=False)
]
ids_duplicados_destino = destino_duplicado["id_pedido"].unique()

# Retira pedidos com múltiplas linhas divergentes para evitar ambiguidade no cruzamento
destino_tratado = destino_sem_repetidas[
    destino_sem_repetidas["id_pedido"].isin(ids_duplicados_destino) == False
]

print("DESTINO")
print("  linhas lidas:", len(destino))
print("  depois de tirar repetidas idênticas:", len(destino_sem_repetidas))
print("  pedidos duplicados:", list(ids_duplicados_destino))
print("  pedidos tratados:", len(destino_tratado))

# Garante que sobrou no máximo uma linha por pedido no destino tratado
repetidos_destino = destino_tratado["id_pedido"].duplicated().sum()
assert repetidos_destino == 0, "ERRO: ainda há pedido repetido no destino"

# =====================================================
# PARTE 2: COMPARAR ORIGEM x DESTINO
# =====================================================

# Seleciona apenas as colunas de negócio relevantes para o batimento
colunas = ["id_pedido", "id_cliente", "status", "valor_total", "atualizado_em"]

# Faz outer join por id_pedido para mapear correspondências e ausências em ambos os lados
# how="outer": mantém registros exclusivos da origem ou do destino
# suffixes: diferencia colunas homônimas com _origem e _destino
# indicator=True: gera _merge para classificar a presença do registro
comparacao = estado_atual_origem[colunas].merge(
    destino_tratado[colunas],
    on="id_pedido",
    how="outer",
    suffixes=("_origem", "_destino"),
    indicator=True,
)

print("COMPARAÇÃO")
print(comparacao["_merge"].value_counts())

# =====================================================
# PARTE 3: SEPARAR OS PEDIDOS QUE EXISTEM DE UM LADO SÓ
# =====================================================

# Filtra pedidos presentes apenas na origem ou apenas no destino após o filtro inicial
so_origem = comparacao[comparacao["_merge"] == "left_only"]
so_destino = comparacao[comparacao["_merge"] == "right_only"]

# Separa ausências reais no destino dos casos removidos por duplicidade conflitante
ausentes_no_destino = so_origem[
    so_origem["id_pedido"].isin(ids_duplicados_destino) == False
]
duplicados_no_destino = so_origem[
    so_origem["id_pedido"].isin(ids_duplicados_destino)
]

# Separa registros extras no destino dos casos excluídos da origem por empate de horário
fantasmas_no_destino = so_destino[
    so_destino["id_pedido"].isin(ids_empatados_origem) == False
]
empatados_na_origem = so_destino[
    so_destino["id_pedido"].isin(ids_empatados_origem)
]

print("DIVERGÊNCIAS DE EXISTÊNCIA")
print("  ausentes no destino:", len(ausentes_no_destino))
print("  fantasmas no destino:", len(fantasmas_no_destino))
print("  duplicados no destino:", len(duplicados_no_destino))
print("  empatados na origem:", len(empatados_na_origem))

# =====================================================
# PARTE 4: OLHAR OS PEDIDOS QUE EXISTEM NOS DOIS LADOS
# =====================================================

# Trabalha sobre uma cópia dos pedidos presentes nos dois lados para adicionar colunas auxiliares
# .copy() evita SettingWithCopyWarning e mantém o DataFrame de comparação intacto
em_comum = comparacao[comparacao["_merge"] == "both"].copy()

# Converte ambas as datas para UTC para comparar instantes reais
# A origem traz offset explícito (-03:00); datas sem timezone no destino são tratadas em UTC
em_comum["momento_origem"] = pd.to_datetime(em_comum["atualizado_em_origem"], utc=True)
em_comum["momento_destino"] = pd.to_datetime(em_comum["atualizado_em_destino"], utc=True)

# Verifica quantos pedidos mantêm o mesmo instante após normalizar o fuso
datas_iguais = (em_comum["momento_origem"] == em_comum["momento_destino"]).sum()
print("PEDIDOS EM COMUM:", len(em_comum))
print("  datas iguais:", datas_iguais)
print("  datas diferentes:", len(em_comum) - datas_iguais)

# Normaliza espaços e caixa do status em colunas auxiliares para não perder o valor bruto
# .str.strip() remove espaços nas pontas
# .str.upper() padroniza em maiúsculas
em_comum["status_origem_limpo"] = em_comum["status_origem"].str.strip().str.upper()
em_comum["status_destino_limpo"] = em_comum["status_destino"].str.strip().str.upper()

# Compara divergências brutas vs. divergências reais após padronização de texto
status_dif_antes = (em_comum["status_origem"] != em_comum["status_destino"]).sum()
status_dif_depois = (
    em_comum["status_origem_limpo"] != em_comum["status_destino_limpo"]
).sum()

print("STATUS")
print("  diferentes comparando o texto cru:", status_dif_antes)
print("  diferentes depois de arrumar a forma:", status_dif_depois)

# Exibe os pedidos que continuam com status diferente mesmo após normalização
status_diferente = em_comum[
    em_comum["status_origem_limpo"] != em_comum["status_destino_limpo"]
]
print(status_diferente[
    ["id_pedido", "status_origem", "status_destino",
     "valor_total_origem", "valor_total_destino"]
])

# Filtra pedidos com diferença no campo valor_total entre origem e destino
valor_diferente = em_comum[
    em_comum["valor_total_origem"] != em_comum["valor_total_destino"]
].copy()

# Calcula a variação financeira (destino - origem)
# errors="coerce": converte valores inválidos ou vazios em NaN sem interromper a execução
valor_diferente["diferenca"] = (
    pd.to_numeric(valor_diferente["valor_total_destino"])
- pd.to_numeric(valor_diferente["valor_total_origem"], errors="coerce")
)

print("VALOR")
print("  pedidos com valor diferente:", len(valor_diferente))
print(valor_diferente[
    ["id_pedido", "status_origem", "status_destino",
     "valor_total_origem", "valor_total_destino", "diferenca"]
])

# Filtra pedidos onde o cliente divergiu entre origem e destino
cliente_diferente = em_comum[
    em_comum["id_cliente_origem"] != em_comum["id_cliente_destino"]
]

print("CLIENTE")
print("  pedidos com cliente diferente:", len(cliente_diferente))
print(cliente_diferente[["id_pedido", "id_cliente_origem", "id_cliente_destino"]])

# =====================================================
# PARTE 5: MONTAR O RELATÓRIO DE DIVERGÊNCIAS
# =====================================================

# Seleciona pedidos em comum com timestamp diferente após conversão para UTC
data_diferente = em_comum[em_comum["momento_origem"] != em_comum["momento_destino"]]

# ---------- 5A: pedidos que existem de um lado só ----------

div_ausentes = pd.DataFrame({
    "id_pedido": ausentes_no_destino["id_pedido"],
    "tipo_divergencia": "ausente_no_destino",
    "valor_origem": ausentes_no_destino["status_origem"] + " | " + ausentes_no_destino["valor_total_origem"],
    "valor_destino": "(não existe)",
})

div_fantasmas = pd.DataFrame({
    "id_pedido": fantasmas_no_destino["id_pedido"],
    "tipo_divergencia": "fantasma_no_destino",
    "valor_origem": "(excluído na origem)",
    "valor_destino": fantasmas_no_destino["status_destino"] + " | " + fantasmas_no_destino["valor_total_destino"],
})

div_duplicados = pd.DataFrame({
    "id_pedido": duplicados_no_destino["id_pedido"],
    "tipo_divergencia": "duplicado_no_destino",
    "valor_origem": duplicados_no_destino["status_origem"] + " | " + duplicados_no_destino["valor_total_origem"],
    "valor_destino": "(2 linhas conflitantes)",
})

div_empatados = pd.DataFrame({
    "id_pedido": empatados_na_origem["id_pedido"],
    "tipo_divergencia": "empate_na_origem",
    "valor_origem": "(2 eventos no mesmo minuto)",
    "valor_destino": empatados_na_origem["status_destino"] + " | " + empatados_na_origem["valor_total_destino"],
})

div_identicos = pd.DataFrame({
    "id_pedido": ids_identicos_destino,
    "tipo_divergencia": "duplicado_identico_no_destino",
    "valor_origem": "1 linha",
    "valor_destino": "2 linhas idênticas",
})

# ---------- 5B: pedidos que existem nos dois lados, mas diferem ----------

div_cliente = pd.DataFrame({
    "id_pedido": cliente_diferente["id_pedido"],
    "tipo_divergencia": "dif_cliente",
    "valor_origem": cliente_diferente["id_cliente_origem"],
    "valor_destino": cliente_diferente["id_cliente_destino"],
})

div_status = pd.DataFrame({
    "id_pedido": status_diferente["id_pedido"],
    "tipo_divergencia": "dif_status",
    "valor_origem": status_diferente["status_origem_limpo"],
    "valor_destino": status_diferente["status_destino_limpo"],
})

div_valor = pd.DataFrame({
    "id_pedido": valor_diferente["id_pedido"],
    "tipo_divergencia": "dif_valor",
    "valor_origem": valor_diferente["valor_total_origem"].replace("", "(vazio)"),
    "valor_destino": valor_diferente["valor_total_destino"],
})

div_data = pd.DataFrame({
    "id_pedido": data_diferente["id_pedido"],
    "tipo_divergencia": "dif_data",
    "valor_origem": data_diferente["momento_origem"].dt.strftime("%Y-%m-%d %H:%M UTC"),
    "valor_destino": data_diferente["momento_destino"].dt.strftime("%Y-%m-%d %H:%M UTC"),
})

# ---------- Juntar tudo (uma tabela em cima da outra) ----------
divergencias = pd.concat(
    [div_ausentes, div_fantasmas, div_duplicados, div_empatados,
     div_cliente, div_status, div_valor, div_data, div_identicos],
    ignore_index=True,
)

# Ordena o consolidado e exporta o CSV final de divergências
divergencias = divergencias.sort_values(["id_pedido", "tipo_divergencia"]).reset_index(drop=True)
divergencias.to_csv("relatorio_divergencias.csv", index=False, encoding="utf-8-sig")

print("RELATÓRIO")
print("  linhas:", len(divergencias))
print("  pedidos diferentes:", divergencias["id_pedido"].nunique())
print(divergencias["tipo_divergencia"].value_counts())

# =====================================================
# PARTE 6: IMPACTO EM DINHEIRO (pedido cancelado não conta)
# =====================================================

# ---------- O que é REAL (origem, estado atual) ----------
real = estado_atual_origem[["id_pedido", "status", "valor_total"]].copy()
real["status"] = real["status"].str.strip().str.upper()
# Converte o valor para numérico, tratando vazios ou inválidos como zero
real["valor"] = pd.to_numeric(real["valor_total"], errors="coerce").fillna(0)
# Desconsidera pedidos cancelados conforme regra de negócio
real = real[real["status"] != "CANCELADO"]
# Agrega por pedido para obter o valor real consolidado
real_por_pedido = real.groupby("id_pedido")["valor"].sum()

# ---------- O que o RELATÓRIO mostra (as 137 linhas do destino) ----------
relatorio = destino[["id_pedido", "status", "valor_total"]].copy()
relatorio["status"] = relatorio["status"].str.strip().str.upper()
relatorio["valor"] = pd.to_numeric(relatorio["valor_total"], errors="coerce").fillna(0)
relatorio = relatorio[relatorio["status"] != "CANCELADO"]
# Soma por pedido para refletir exatamente o que está no destino (incluindo duplicidades)
relatorio_por_pedido = relatorio.groupby("id_pedido")["valor"].sum()

# ---------- Juntar lado a lado e calcular o impacto de cada pedido ----------
impacto = pd.DataFrame({"real": real_por_pedido, "relatorio": relatorio_por_pedido}).fillna(0)
impacto["impacto"] = impacto["relatorio"] - impacto["real"]

# ---------- Lista dos pedidos de cada grupo ----------
ids_conteudo = pd.concat([
    cliente_diferente["id_pedido"], status_diferente["id_pedido"],
    valor_diferente["id_pedido"], data_diferente["id_pedido"],
]).unique()

grupos = {
    "Ausentes no destino": ausentes_no_destino["id_pedido"],
    "Fantasmas no destino": fantasmas_no_destino["id_pedido"],
    "Duplicados conflitantes no destino": duplicados_no_destino["id_pedido"],
    "Duplicado idêntico no destino": ids_identicos_destino,
    "Conteúdo diferente (cliente, status, valor, data)": ids_conteudo,
}

# ---------- Mostrar o impacto de cada grupo ----------
print("IMPACTO EM DINHEIRO (pedido cancelado não conta)")
total_pedidos = 0
for nome, ids in grupos.items():
    parte = impacto[impacto.index.isin(ids)]
    total_pedidos += len(ids)
    print(f"  {nome}: {len(ids)} pedidos | impacto R$ {parte['impacto'].sum():,.2f}")

# Soma o impacto excluindo os empates da origem, cujo estado real ficou indefinido
sem_empates = impacto[impacto.index.isin(ids_empatados_origem) == False]
print(f"  TOTAL sem os empates: {total_pedidos} pedidos | impacto R$ {sem_empates['impacto'].sum():,.2f}")