import requests
import pandas as pd

api_url = "https://meteometrics.rlopez.org/historical-data/MAD"


def clean_weather_data(df: pd.DataFrame) -> pd.DataFrame:
	"""Limpia métricas y conserva el registro más completo de cada mes."""
	unit_columns = ["metrics.temperature.unit", "metrics.precipitation.unit"]
	metric_columns = df.filter(regex=r"^metrics\.").columns.drop(
		unit_columns, errors="ignore"
	)

	# Normaliza el separador decimal antes de convertir los valores.
	df.loc[:, metric_columns] = df.loc[:, metric_columns].replace(",", ".", regex=True)

	# Todas las columnas salvo las unidades representan valores numéricos.
	numeric_columns = df.columns.drop(unit_columns, errors="ignore")
	df[numeric_columns] = df[numeric_columns].apply(
		pd.to_numeric, errors="coerce"
	)

	# Los valores negativos de las métricas son sentinelas, no mediciones válidas.
	df.loc[:, metric_columns] = df.loc[:, metric_columns].mask(
		df.loc[:, metric_columns] < 0
	)

	# Ordena por cantidad de nulos para que cada mes conserve su fila más completa.
	df["_null_count"] = df.isna().sum(axis=1)
	df = df.sort_values("_null_count", kind="stable")
	df = df.drop_duplicates(subset=["year", "month"], keep="first")
	df = df.drop(columns="_null_count")

	return df.sort_values(["year", "month"], kind="stable").reset_index(drop=True)


try:
	# Realiza la petición y lanza una excepción si el status no es 200
	response = requests.get(api_url)
	response.raise_for_status()

	raw_data = response.json()
	df = pd.json_normalize(raw_data)
	initial_records = len(df)
	df = clean_weather_data(df)
	deleted_records = initial_records - len(df)

	# Deja constancia de cuántas filas se recibieron y eliminaron.
	with open("informe_limpieza.txt", "w", encoding="utf-8") as report:
		report.write(f"Registros iniciales: {initial_records}\n")
		report.write(f"Registros borrados: {deleted_records}\n")

	print(df)

except requests.exceptions.RequestException as e:
	print(f"Error en la petición: {e}")