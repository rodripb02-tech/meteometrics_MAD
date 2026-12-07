import pandas as pd
import requests

url_mad = "https://meteometrics.rlopez.org/historical-data/MAD"
url_lon = "https://meteometrics.rlopez.org/historical-data/LON"

try:
	# Realiza la petición para Madrid
	response = requests.get(url_mad)
	response.raise_for_status()
	raw_data_madrid = response.json()
	datos_madrid = pd.json_normalize(raw_data_madrid)
	datos_madrid["city"] = "Madrid"

	# Realiza la petición para Londres
	response = requests.get(url_lon)
	response.raise_for_status()
	raw_data_londres = response.json()
	datos_londres = pd.json_normalize(raw_data_londres)
	datos_londres["city"] = "London"

	datos_combinados = pd.concat([datos_madrid, datos_londres], ignore_index=True)

	columnas_unidad = [
		"metrics.temperature.unit",
		"metrics.precipitation.unit",
	]
	columnas_metricas = [
		columna
		for columna in datos_combinados.columns
		if columna.startswith("metrics.") and columna not in columnas_unidad
	]
	datos_combinados[columnas_metricas] = datos_combinados[columnas_metricas].replace(
		",", ".", regex=True
	)

	columnas_texto = columnas_unidad + ["city"]
	columnas_numericas = [
		columna
		for columna in datos_combinados.columns
		if columna not in columnas_texto
	]
	datos_combinados[columnas_numericas] = datos_combinados[columnas_numericas].apply(
		pd.to_numeric
	)

	print(datos_combinados)
except requests.exceptions.RequestException as e:
	print(f"Error en la petición: {e}")