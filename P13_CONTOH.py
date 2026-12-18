import network
import time
import ujson
import urequests
from machine import Pin
from umqtt.simple import MQTTClient

SSID = "Wokwi-GUEST"
PASSWORD = ""

API_KEY = "AIzaSyBHluSZmoLD4u38XMkFPJZd8TqR45pGQZs"
DATABASE_URL = "https://iot-projectkel-default-rtdb.asia-southeast1.firebasedatabase.app"
DATA_PATH = "test/mqttfirebase/contoh"

EMAIL = "kael@gmail.com"
PASSWORD_AUTH = "mikroskil"

id_token = None

MQTT_SERVER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "ESP32-IOT-CONTOH"

MQTT_TOPIC_SUB = b"iot/lampu/command"
MQTT_TOPIC_PUB = b"iot/lampu/status"

BLINK_INTERVAL = 2

led = Pin(2, Pin.OUT)
led.value(0)

lamp_state = 0


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)

    while not wlan.isconnected():
        time.sleep(0.5)

    print("WiFi connected")


def firebase_login():
    global id_token

    url = (
        "https://identitytoolkit.googleapis.com/v1/"
        "accounts:signInWithPassword?key=" + API_KEY
    )

    payload = {
        "email": EMAIL,
        "password": PASSWORD_AUTH,
        "returnSecureToken": True
    }

    response = urequests.post(
        url,
        data=ujson.dumps(payload),
        headers={"Content-Type": "application/json"}
    )

    try:
        data = response.json()
    finally:
        response.close()

    id_token = data["idToken"]

    print("Firebase login success")


def firebase_set_lamp(value):
    url = "{}/{}/lampu.json?auth={}".format(
        DATABASE_URL,
        DATA_PATH,
        id_token
    )

    try:
        urequests.put(
            url,
            data=ujson.dumps(value),
            headers={"Content-Type": "application/json"}
        ).close()

        print("Firebase updated:", value)

    except Exception as e:
        print("Firebase error:", e)


def mqtt_callback(topic, msg):
    print("MQTT received:", msg.decode())


def connect_mqtt():
    client = MQTTClient(
        MQTT_CLIENT_ID,
        MQTT_SERVER,
        port=MQTT_PORT
    )

    client.set_callback(mqtt_callback)
    client.connect()
    client.subscribe(MQTT_TOPIC_SUB)

    print("MQTT connected")

    return client


connect_wifi()
firebase_login()
mqtt = connect_mqtt()

print("System ready - Blinking mode started")
print("LED will toggle every {} second(s)".format(BLINK_INTERVAL))

while True:

    lamp_state = 1 - lamp_state

    led.value(lamp_state)

    firebase_set_lamp(lamp_state)

    status_msg = "lampu on" if lamp_state == 1 else "lampu off"

    mqtt.publish(
        MQTT_TOPIC_PUB,
        status_msg.encode()
    )

    print("LED:", "ON" if lamp_state == 1 else "OFF")

    mqtt.check_msg()

    time.sleep(BLINK_INTERVAL)
