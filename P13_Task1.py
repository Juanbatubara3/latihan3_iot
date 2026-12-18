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
DATA_PATH = "test/mqttfirebase/task1"

EMAIL = "kael@gmail.com"
PASSWORD_AUTH = "mikroskil"

id_token = None


MQTT_SERVER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "ESP32-IOT-TASK1"

MQTT_TOPIC_SUB = b"iot/lampu/command"
MQTT_TOPIC_PUB = b"iot/lampu/task1"


BLINK_INTERVAL = 2

led_merah = Pin(18, Pin.OUT)
led_hijau = Pin(4, Pin.OUT)
led_kuning = Pin(2, Pin.OUT)

led_merah.value(0)
led_hijau.value(0)
led_kuning.value(0)

lamp_state = 0


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)

    while not wlan.isconnected():
        print("Connecting to WiFi...")
        time.sleep(0.5)

    print("WiFi connected!")
    print("IP Address:", wlan.ifconfig()[0])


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

    headers = {
        "Content-Type": "application/json"
    }

    r = urequests.post(
        url,
        data=ujson.dumps(payload),
        headers=headers
    )

    try:
        data = r.json()
    finally:
        r.close()

    if "idToken" in data:
        id_token = data["idToken"]
        print("Firebase login success!")
    else:
        raise Exception("Firebase login failed: " + str(data))


def firebase_set_lamp(data_led):
    url = "{}/{}/lampu.json?auth={}".format(
        DATABASE_URL.rstrip("/"),
        DATA_PATH,
        id_token
    )

    headers = {
        "Content-Type": "application/json"
    }

    try:
        r = urequests.put(
            url,
            data=ujson.dumps(data_led),
            headers=headers
        )

        try:
            if r.status_code == 200:
                print("Firebase updated:", data_led)
            else:
                print("Firebase error:", r.status_code)
        finally:
            r.close()

    except Exception as e:
        print("Firebase error:", e)


def mqtt_callback(topic, msg):
    print("MQTT received:", msg.decode())


def connect_mqtt():
    client = MQTTClient(
        MQTT_CLIENT_ID,
        MQTT_SERVER,
        port=MQTT_PORT,
        keepalive=60
    )

    client.set_callback(mqtt_callback)
    client.connect()
    client.subscribe(MQTT_TOPIC_SUB)

    print("MQTT connected!")
    print("Subscribed to:", MQTT_TOPIC_SUB.decode())

    return client


def send_mqtt_status(mqtt, color, status):
    if color == "merah":
        nama = "Merah"

    elif color == "hijau":
        nama = "Hijau"

    else:
        nama = "Kuning"

    message = "LED " + nama + " " + status

    try:
        mqtt.publish(
            MQTT_TOPIC_PUB,
            message.encode()
        )

        print("MQTT sent:", message)

    except Exception as e:
        print("MQTT error:", e)


def update_led_status(mqtt):
    global lamp_state

    lamp_state = 1 - lamp_state

    led_merah.value(lamp_state)
    led_hijau.value(1 - lamp_state)
    led_kuning.value(lamp_state)

    status_merah = "on" if led_merah.value() == 1 else "off"
    status_hijau = "on" if led_hijau.value() == 1 else "off"
    status_kuning = "on" if led_kuning.value() == 1 else "off"

    data_firebase = {
        "merah": status_merah,
        "hijau": status_hijau,
        "kuning": status_kuning
    }

    print("-----------------------------")
    print("LED Merah :", status_merah)
    print("LED Hijau :", status_hijau)
    print("LED Kuning:", status_kuning)
    print("-----------------------------")

    firebase_set_lamp(data_firebase)

    send_mqtt_status(mqtt, "merah", status_merah)
    send_mqtt_status(mqtt, "hijau", status_hijau)
    send_mqtt_status(mqtt, "kuning", status_kuning)


connect_wifi()

firebase_login()

mqtt = connect_mqtt()

print("System ready - 3 LED Mode started")

while True:
    try:
        update_led_status(mqtt)
        mqtt.check_msg()
        time.sleep(BLINK_INTERVAL)

    except Exception as e:
        print("System error:", e)
        time.sleep(3)
