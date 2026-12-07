import requests

api_url = "https://meteometrics.rlopez.org/historical-data/MAD"

try:
	# Realiza la petición y lanza una excepción si el status no es 200
	response = requests.get(api_url)
	response.raise_for_status()

	# Guardamos los datos en bruto en una variable en la memoria
	raw_data = response.json()
	print(raw_data)
except requests.exceptions.RequestException as e:
	print(f"Error en la petición: {e}")