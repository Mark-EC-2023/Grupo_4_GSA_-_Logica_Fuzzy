"""Configurações da API e dos adaptadores de comunicação."""

import os
from math import isfinite
from pathlib import Path

INFLUX_TOKEN_FILE = Path(__file__).resolve().parents[2] / "Data" / "token.txt"


def _load_influx_token() -> str | None:
    token = os.getenv("INFLUX_TOKEN")
    if token:
        return token
    if INFLUX_TOKEN_FILE.is_file():
        return INFLUX_TOKEN_FILE.read_text(encoding="utf-8").strip() or None
    return None


INFLUX_URL = os.getenv("INFLUX_URL", "http://3.148.220.249:8086")
INFLUX_TOKEN = _load_influx_token()

INFLUX_ORG = os.getenv("INFLUX_ORG", "minha_org")

INFLUX_SOURCE_BUCKET = os.getenv("INFLUX_SOURCE_BUCKET", "wsn")
INFLUX_OUTPUT_BUCKET = os.getenv("INFLUX_OUTPUT_BUCKET", "teste")

INFLUX_SOURCE_MEASUREMENT = os.getenv("INFLUX_SOURCE_MEASUREMENT", "sensores")
INFLUX_TEMPERATURE_FIELD = os.getenv("INFLUX_TEMPERATURE_FIELD", "temp")
INFLUX_HUMIDITY_FIELD = os.getenv("INFLUX_HUMIDITY_FIELD", "umid")

INFLUX_NODE_TAG = os.getenv("INFLUX_NODE_TAG", "node")

INFLUX_NODE_IDS = ("1", "2", "3", "4", "5", "6")
INFLUX_TOPIC_TAG = os.getenv("INFLUX_TOPIC_TAG", "topic")
INFLUX_SENSOR_TOPIC = os.getenv(
    "INFLUX_SENSOR_TOPIC",
    "wsn/central/sensores",
)

JANELA_CONSULTA_SEGUNDOS = 300
INTERVALO_SEGUNDOS = 120
AFTERNOON_COOLING_BOOST_PERCENT_POINTS = float(
    os.getenv("AFTERNOON_COOLING_BOOST_PERCENT_POINTS", "10") # uusar caso precisar compensar resfriamento em horario de alta temperatura externa e muita ocupação
)
if (
    not isfinite(AFTERNOON_COOLING_BOOST_PERCENT_POINTS)
    or AFTERNOON_COOLING_BOOST_PERCENT_POINTS < 0
):
    raise ValueError(
        "AFTERNOON_COOLING_BOOST_PERCENT_POINTS deve ser finito e não negativo"
    )

# MQTT_HOST = os.getenv("MQTT_HOST", "172.31.4.252")
# MQTT_HOST = os.getenv("MQTT_HOST", "3.135.246.204")
MQTT_HOST = os.getenv("MQTT_HOST", "3.148.220.249")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "adm_mqtt")
MQTT_PASS = os.getenv("MQTT_PASS")
MQTT_COMMAND_TOPIC = os.getenv("MQTT_COMMAND_TOPIC", "/server/level")
