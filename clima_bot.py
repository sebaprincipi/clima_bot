import os
import json
import requests
from datetime import datetime

# Credenciales desde GitHub Secrets
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

CODIGOS_CLIMA = {
    0: "☀️ Despejado",
    1: "🌤 Mayormente despejado",
    2: "⛅ Algo nublado",
    3: "☁️ Nublado",
    45: "🌫 Niebla",
    48: "🌫 Niebla",
    51: "🌦 Llovizna leve",
    53: "🌦 Llovizna",
    55: "🌧 Llovizna intensa",
    61: "🌧 Lluvia leve",
    63: "🌧 Lluvia",
    65: "🌧 Lluvia fuerte",
    80: "🌦 Chaparrones leves",
    81: "🌧 Chaparrones",
    82: "⛈ Chaparrones fuertes",
    95: "⛈ Tormenta",
    96: "⛈ Tormenta con granizo",
    99: "⛈ Tormenta fuerte",
}


def cargar_config(ruta="config.json"):
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def obtener_clima(config):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": config["lat"],
        "longitude": config["lon"],
        "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": config.get("timezone", "America/Argentina/Buenos_Aires"),
        "forecast_days": 1,
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def armar_mensaje(data, config):
    temp_max = round(data["daily"]["temperature_2m_max"][0])
    temp_min = round(data["daily"]["temperature_2m_min"][0])

    horas = data["hourly"]["time"]
    temps = data["hourly"]["temperature_2m"]
    probs = data["hourly"]["precipitation_probability"]
    mm = data["hourly"]["precipitation"]
    codes = data["hourly"]["weather_code"]

    horas_clave = config["horas_clave"]
    umbral = config["umbral_lluvia"]
    inicio = config.get("franja_aviso_inicio", 6)
    fin = config.get("franja_aviso_fin", 23)

    detalle_horas = []
    horas_lluvia = []

    for h_str, temp, p, cant_mm, code in zip(horas, temps, probs, mm, codes):
        hora = int(h_str.split("T")[1].split(":")[0])

        if hora in horas_clave:
            estado = CODIGOS_CLIMA.get(code, "🌤 Variable")
            temp_red = round(temp)
            extra_lluvia = f" ({p}% lluvia)" if p >= umbral else ""
            detalle_horas.append(f"• *{hora:02d}:00* — {temp_red}°C | {estado}{extra_lluvia}")

        if inicio <= hora <= fin and (p >= umbral or cant_mm > 0.1):
            horas_lluvia.append(f"{hora:02d} hs ({p}%)")

    fecha_hoy = datetime.now().strftime("%d/%m")
    mensaje = f"🌤 *Pronóstico {fecha_hoy}*\n"
    mensaje += f"🌡 Mín: *{temp_min}°C* | Máx: *{temp_max}°C*\n\n"

    mensaje += "🕒 *Detalle del día:*\n"
    mensaje += "\n".join(detalle_horas) + "\n\n"

    if horas_lluvia:
        mensaje += "☔ *Llevá paraguas.* Lluvia prevista en:\n"
        mensaje += ", ".join(horas_lluvia)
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
    config = cargar_config()
    datos = obtener_clima(config)
    texto = armar_mensaje(datos, config)
    enviar_telegram(texto)
    print("Mensaje enviado:\n", texto)