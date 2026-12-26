import os
import requests
from datetime import datetime

# Credenciales desde GitHub Secrets
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

# Coordenadas (Ramos Mejía / GBA Oeste). Cambialas si necesitás otra zona.
LAT = -34.64
LON = -58.56
UMBRAL_LLUVIA = 30  # Porcentaje mínimo de probabilidad para avisar


def obtener_clima():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": "precipitation_probability,precipitation",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "America/Argentina/Buenos_Aires",
        "forecast_days": 1,
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def armar_mensaje(data):
    temp_max = round(data["daily"]["temperature_2m_max"][0])
    temp_min = round(data["daily"]["temperature_2m_min"][0])

    horas = data["hourly"]["time"]
    probs = data["hourly"]["precipitation_probability"]
    mm = data["hourly"]["precipitation"]

    # Filtramos solo las horas de la franja útil (de 6 AM a 23 PM) con probabilidad >= umbral
    horas_lluvia = []
    for h_str, p, cant_mm in zip(horas, probs, mm):
        hora = int(h_str.split("T")[1].split(":")[0])
        if 6 <= hora <= 23 and (p >= UMBRAL_LLUVIA or cant_mm > 0.1):
            horas_lluvia.append(f"{hora:02d} hs ({p}%)")

    fecha_hoy = datetime.now().strftime("%d/%m")
    mensaje = f"🌤 *Pronóstico {fecha_hoy}*\n"
    mensaje += f"🌡 Mín: *{temp_min}°C* | Máx: *{temp_max}°C*\n\n"

    if horas_lluvia:
        mensaje += "☔ *Llevá paraguas.* Probabilidad de lluvia en:\n"
        mensaje += "\n".join(f"• {item}" for item in horas_lluvia)
    else:
        mensaje += "✅ Sin lluvias previstas para hoy."

    return mensaje


def enviar_telegram(mensaje):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": mensaje,
        "parse_mode": "Markdown",
    }
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()


if __name__ == "__main__":
    datos = obtener_clima()
    texto = armar_mensaje(datos)
    enviar_telegram(texto)
    print("Mensaje enviado:\n", texto)