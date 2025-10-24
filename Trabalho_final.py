import pandas as pd
import numpy as np
import os
import random  
from math import radians, cos, sin, asin, sqrt 

#CONFIGURAÇÕES DE CÁLCULO DE COMBUSTÍVEL 
PRECO_MEDIO_GASOLINA_LITRO = 6.50  # Preço simulado do litro de gasolina (R$)
FATOR_CORRECAO_RUA = 1.35 # Fator para estimar distância real (rua) a partir da linha reta

# Mapeamento MANUAL de consumo de KM/L por MODELO DE CARRO BASE
# Esta lista será usada para definir o consumo, mas os nomes aceitos virão do CSV.
CONSUMO_KM_POR_LITRO = {
    'HB20': 12.5,
    'ONIX': 13.0,
    'ETIOS': 11.5,
    'LOGAN': 11.0,
    'ARGO': 13.5,
    'GOL': 11.8,
    'CORSA': 11.5, # Adicionado, pois você digitou 'Chevrolet Corsa 2018'
    'CARRO PADRÃO': 12.0 # Valor de fallback
}

def haversine_distance_meters(lat1, lon1, lat2, lon2):
#Calcula a distância em METROS (m) entre dois pontos de coordenadas (fórmula de Haversine).
    R = 6371000 # Raio da Terra em METROS
    
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    
    return R * c

def calcular_distancia_e_gasto(origem_lat, origem_lon, destino_lat, destino_lon, modelo_carro):
    """ Calcula a distância estimada e o gasto com gasolina. """
# 1. Obter o consumo do carro
    modelo_carro_upper = modelo_carro.upper()
    
    consumo_km_l = CONSUMO_KM_POR_LITRO.get('CARRO PADRÃO')
    
# Procura o modelo base (HB20, ONIX, etc.) dentro da string digitada
    for key, value in CONSUMO_KM_POR_LITRO.items():
        if key != 'CARRO PADRÃO' and key in modelo_carro_upper:
            consumo_km_l = value
            break
            
#Calcular Distância
    distancia_linha_reta_m = haversine_distance_meters(origem_lat, origem_lon, destino_lat, destino_lon)
    distancia_km = (distancia_linha_reta_m / 1000) * FATOR_CORRECAO_RUA
    
#Calcular Gasto
    litros_necessarios = distancia_km / consumo_km_l
    gasto_gasolina_rs = litros_necessarios * PRECO_MEDIO_GASOLINA_LITRO
    return distancia_km, gasto_gasolina_rs

#Carregar dataset existente
arquivo = "uber_curitiba_completo.csv"

if not os.path.exists(arquivo):
    print(f"Arquivo '{arquivo}' não encontrado no diretório atual.")
    print("Coloque o arquivo .csv na mesma pasta do programa e tente novamente.")
    exit()

df = pd.read_csv(arquivo, parse_dates=["data"], dayfirst=True, low_memory=False)
print("-"*200)
print(df.head())
print("-"*200)
print("")
print(df.isnull())

# 2. Limpeza e conversão de dados numéricos

cols_num = ["valor", "gastos_gasolina"]
for col in cols_num:
    df[col] = (
        df[col].astype(str)
        .str.replace(",", ".", regex=False)
        .replace("", np.nan)
    )
    df[col] = pd.to_numeric(df[col], errors="coerce")

#Calcular métricas existentes e Lista de Carros Aceitos
df["lucro"] = df["valor"] - df["gastos_gasolina"]
df["pct_lucro_sobre_custo"] = np.where(
    df["gastos_gasolina"] > 0, (df["lucro"] / df["gastos_gasolina"]) * 100, np.nan
)

# GERAÇÃO DA LISTA DE CARROS VÁLIDOS A PARTIR DO CSV
# Remove duplicatas e exibe a lista completa de carros do arquivo.
CARROS_DO_CSV = df['carro'].astype(str).str.strip().unique().tolist()
CARROS_DO_CSV.sort() # Para uma exibição ordenada

# Médias gerais do dataset
print("="*50)
media_valor = df["valor"].mean()
media_gastos_gasolina = df["gastos_gasolina"].mean()
print(f"Média geral de Valor de corrida: R$ {media_valor:.2f}")
print(f"Média geral gasto com gasolina: R$ {media_gastos_gasolina:.2f}")
print("-"*50)
desvio_padrao_valor = df["valor"].std() 
desvio_padrao_gastos_gasolina = df["gastos_gasolina"].std()
print(f"O desvio padrão do valor de corrida: R$ {desvio_padrao_valor:.2f} ")
print(f"O desvio padrão de gastos com gasolina: R${desvio_padrao_gastos_gasolina:.2f}")

# 4. Interação com o motorista (Nova Lógica)
while True:
    print("="*50)
    print("Análise de Nova Corrida (ou 'sair' para encerrar)")
    print("="*50)
    
#ENTRADA E VALIDAÇÃO DO MODELO DO CARRO 
    while True:
        modelo = input("Modelo do seu carro (Ex: Chevrolet Onix 2021): ").strip()
        if modelo.lower() == "sair": exit()

        # Validação: Checa se o modelo digitado está na lista de modelos do CSV
        if modelo in CARROS_DO_CSV:
            break
        else:
            print("\nERRO: Modelo de carro inválido ou não encontrado na sua lista.")
            print("\nModelos Válidos (do seu CSV):")
            print("-"*50)
            print('\n'.join(CARROS_DO_CSV))
            print("-"*50)
            print(f"Por favor, digite um dos modelos listados acima ou 'sair'.")
            continue
            
#OUTRAS ENTRADAS
    valor = input("Valor da corrida (R$): ").strip()
    if valor.lower() == "sair": break
    
    bairro_origem = input("Bairro de Origem: ").strip()
    if bairro_origem.lower() == "sair": break

    bairro_destino = input("Bairro de Destino: ").strip()
    if bairro_destino.lower() == "sair": break
    
#VALIDAÇÃO DE VALOR
    try:
        valor = float(valor.replace(",", "."))
    except ValueError:
        print("Por favor, digite um valor de corrida válido!")
        continue
    if valor <= 0:
        print("O valor deve ser maior que zero!")
        continue
    
#ENCONTRAR COORDENADAS (Sorteio)
    bairro_origem_upper = bairro_origem.upper()
    bairro_destino_upper = bairro_destino.upper()
    
    coordenadas_origem = df[
        (df['bairros_curitiba'].str.upper() == bairro_origem_upper)
    ]
    
    coordenadas_destino = df[
        (df['bairros_curitiba'].str.upper() == bairro_destino_upper)
    ]
    
    if coordenadas_origem.empty or coordenadas_destino.empty:
        print(f"ERRO: Um ou ambos os bairros ('{bairro_origem}' ou '{bairro_destino}') não foram encontrados no dataset. Tente novamente.")
        continue
        
    origem_coords = coordenadas_origem.sample(1).iloc[0]
    destino_coords = coordenadas_destino.sample(1).iloc[0]
    
    origem_lat = origem_coords['latitude_inicial']
    origem_lon = origem_coords['longitude_inicial']
    destino_lat = destino_coords['latitude_final']
    destino_lon = destino_coords['longitude_final']
    
#CÁLCULO DE GASTO
    distancia_km, gastos_calculado = calcular_distancia_e_gasto(
        origem_lat, origem_lon, destino_lat, destino_lon, modelo
    )
    
#ANÁLISE DE LUCRATIVIDADE 
    lucro = valor - gastos_calculado
    pct_lucro = (lucro / gastos_calculado) * 100 if gastos_calculado > 0 else 0
    
#Decisão
    if pct_lucro > media_valor:
        decisao_msg = "Excelente! Essa corrida está ACIMA da média geral de lucro."
    elif pct_lucro == media_valor:
        decisao_msg = "Essa corrida está na média geral."
    else:
        decisao_msg = "Essa corrida está ABAIXO da média geral de lucro."
        
    print("\n" + "—"*50)
    print(f"** NOVA CHAMADA **")
    print(f"VALOR TOTAL: R$ {valor:.2f}")
    print(f"DE: {bairro_origem}")
    print(f"PARA: {bairro_destino}")
    print("—"*50)
    
    print("\n--- ANÁLISE DE LUCRATIVIDADE ---")
    print(f"-Carro: {modelo}")
    print(f"-Distância Estimada: {distancia_km:.2f} km")
    print(f"-Gasto de Gasolina Calculado: R$ {gastos_calculado:.2f}")
    print(f"-Lucro Líquido: R$ {lucro:.2f}")
    print(f"-Percentual de lucro sobre o custo: {pct_lucro:.2f}%")
    print("")
    print("-"*50)
    print(f"DECISÃO: {decisao_msg}")

#Encerramento
print("\nEncerrando o assistente. Boa sorte nas próximas corridas!")