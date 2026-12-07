from pathlib import Path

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
	registros_iniciales = len(datos_combinados)

	columnas_unidad = [
		"metrics.temperature.unit",
		"metrics.precipitation.unit",
	]

	# 1. Normaliza los separadores decimales en las métricas.
	es_metrica = datos_combinados.columns.str.startswith("metrics.")
	columnas_metricas = datos_combinados.columns[
		es_metrica & ~datos_combinados.columns.isin(columnas_unidad)
	]
	datos_combinados[columnas_metricas] = datos_combinados[columnas_metricas].replace(
		",", ".", regex=True
	)

	# 2-3. Convierte a números; los valores no válidos pasan a nulos.
	columnas_numericas = datos_combinados.drop(
		columns=columnas_unidad + ["city"]
	).columns
	datos_combinados[columnas_numericas] = datos_combinados[columnas_numericas].apply(
		pd.to_numeric, errors="coerce"
	)

	# 4. Sustituye el valor sentinela por nulos.
	datos_combinados[columnas_numericas] = datos_combinados[columnas_numericas].mask(
		datos_combinados[columnas_numericas].eq(-999.0), float("nan")
	)

	# 5. Conserva un registro por ciudad, año y mes.
	datos_combinados = datos_combinados.drop_duplicates(
		subset=["city", "year", "month"]
	)
	registros_borrados = registros_iniciales - len(datos_combinados)

	# 6. Ordena cronológicamente dentro de cada ciudad.
	datos_combinados = datos_combinados.sort_values(
		by=["city", "year", "month"], kind="stable"
	).reset_index(drop=True)

	# 7. Convierte las unidades imperiales con operaciones vectorizadas.
	es_fahrenheit = datos_combinados["metrics.temperature.unit"].eq("F")
	columnas_temperatura = [
		"metrics.temperature.max",
		"metrics.temperature.avg",
		"metrics.temperature.min",
	]
	datos_combinados.loc[es_fahrenheit, columnas_temperatura] = (
		datos_combinados.loc[es_fahrenheit, columnas_temperatura] - 32
	) * 5 / 9
	datos_combinados.loc[es_fahrenheit, "metrics.temperature.unit"] = "C"

	es_pulgadas = datos_combinados["metrics.precipitation.unit"].eq("inches")
	datos_combinados.loc[es_pulgadas, "metrics.precipitation.avg"] = (
		datos_combinados.loc[es_pulgadas, "metrics.precipitation.avg"] * 25.4
	)
	datos_combinados.loc[es_pulgadas, "metrics.precipitation.unit"] = "mm"

	# 9. Guarda un resumen con los registros recibidos y eliminados.
	informe = (
		f"Registros iniciales: {registros_iniciales}\n"
		f"Registros borrados (duplicados): {registros_borrados}\n"
	)
	Path(__file__).with_name("informe_limpieza.txt").write_text(
		informe, encoding="utf-8"
	)

	print(datos_combinados)
except requests.exceptions.RequestException as e:
	print(f"Error en la petición: {e}")