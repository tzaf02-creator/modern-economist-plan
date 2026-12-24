import requests

# 1. Endpoint (πίνακας ημερήσιας ισοτιμίας USD/EUR της ΕΚΤ)
url = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A"

# 2. Query Parameters (φίλτρα μετά το ? στο URL)
params = {
    "lastNObservations": 3,
    "format": "jsondata"
}

# 3. Αποστολή αιτήματος HTTP GET
response = requests.get(url, params=params, timeout=(5, 15))

print(f"Status Code: {response.status_code}")

# 4. Έλεγχος 200 OK & ανάγνωση JSON Payload
if response.status_code == 200:
    payload = response.json()
    print("Επιτυχία! Κύρια κλειδιά του JSON:", list(payload.keys()))

    # Εξαγωγή των 3 τελευταίων τιμών ισοτιμίας
    observations = payload["dataSets"][0]["series"]["0:0:0:0:0"]["observations"]
    for idx, values in observations.items():
        print(f"Παρατήρηση {idx}: 1 EUR = {values[0]} USD")
else:
    print("Αποτυχία αιτήματος.")
