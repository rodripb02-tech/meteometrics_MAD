import requests
#añadimos esto en el punto 2
import pandas as pd

api_url = "https://meteometrics.rlopez.org/historical-data/MAD"

try:
	# Realiza la petición y lanza una excepción si el status no es 200
	response = requests.get(api_url)
	response.raise_for_status()

	# Guardamos los datos en bruto en una variable en la memoria
	raw_data = response.json()

	# añadimos esto en el punto 2
	df = pd.json_normalize(raw_data)
	print(df)

except requests.exceptions.RequestException as e:
	print(f"Error en la petición: {e}")