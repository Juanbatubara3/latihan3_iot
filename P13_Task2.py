
import network
import time
import ujson
import urequests
from machine import Pin, PWM, time_pulse_us
from umqtt.simple import MQTTClient

SSID = "Wokwi-GUEST"
PASSWORD = ""

API_KEY = "AIzaSyBHluSZmoLD4u38XMkFPJZd8TqR45pGQZs"
DATABASE_URL = "https://iot-projectkel-default-rtdb.asia-southeast1.firebasedatabase.app"
DATA_PATH = "test/mqttfirebase/task2"

EMAIL = "kael@gmail.com"
PASSWORD_AUTH = "mikroskil"

id_token = None

MQTT_SERVER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "ESP32-IOT-TASK2"

MQTT_TOPIC_SUB = b"iot/lampu/command"
MQTT_TOPIC_PUB = b"iot/lampu/task2"

BATAS_JARAK = 20
INTERVAL = 2

trig = Pin(5, Pin.OUT)
echo = Pin(18, Pin.IN)

led = Pin(19, Pin.OUT)
buzzer = PWM(Pin(21), freq=1000, duty=0)

trig.value(0)
led.value(0)


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)

    while not wlan.isconnected():
        print("Connecting WiFi...")
        time.sleep(0.5)

    print("WiFi connected!")
    print("IP:", wlan.ifconfig()[0])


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

    if "idToken" in data:
        id_token = data["idToken"]
        print("Firebase login success!")
    else:
        raise Exception("Firebase login failed: " + str(data))


def firebase_update(data_sensor):
    url = "{}/{}.json?auth={}".format(
        DATABASE_URL.rstrip("/"),
        DATA_PATH,
        id_token
    )

    try:
        response = urequests.put(
            url,
            data=ujson.dumps(data_sensor),
            headers={"Content-Type": "application/json"}
        )

        try:
            if response.status_code == 200:
                print("Firebase updated:", data_sensor)
            else:
                print("Firebase error:", response.status_code)
        finally:
            response.close()

    except Exception as e:
        print("Firebase error:", e)


def read_distance():
    trig.value(0)
    time.sleep_us(2)

    trig.value(1)
    time.sleep_us(10)

    trig.value(0)

    duration = time_pulse_us(echo, 1, 30000)

    if duration < 0:
        return None

    distance = duration / 58.0

    return round(distance, 1)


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
    print("Subscribed:", MQTT_TOPIC_SUB.decode())

    return client


def control_led_buzzer(distance):
    if distance is not None and distance < BATAS_JARAK:

        led.value(1)
        buzzer.duty(512)

        status_led = "on"
        status_buzzer = "on"
        kondisi = "TERDETEKSI"

    else:

        led.value(0)
        buzzer.duty(0)

        status_led = "off"
        status_buzzer = "off"
        kondisi = "AMAN"

    return status_led, status_buzzer, kondisi


def send_mqtt(mqtt, data):
    message = (
        "Jarak: {} cm | LED: {} | Buzzer: {}"
        .format(
            data["jarak_cm"],
            data["led"],
            data["buzzer"]
        )
    )

    mqtt.publish(
        MQTT_TOPIC_PUB,
        message.encode()
    )

    print("MQTT sent:", message)


connect_wifi()
firebase_login()
mqtt = connect_mqtt()

print("System ready - Ultrasonic Task 2 started")

while True:

    try:
        distance = read_distance()

        status_led, status_buzzer, kondisi = control_led_buzzer(distance)

        if distance is None:
            print("Ultrasonic: No echo detected")
        else:
            print("Distance:", distance, "cm")

        data_firebase = {
            "jarak_cm": distance,
            "led": status_led,
            "buzzer": status_buzzer,
            "kondisi": kondisi
        }

        firebase_update(data_firebase)

        send_mqtt(mqtt, data_firebase)

        mqtt.check_msg()

        print("LED:", status_led)
        print("Buzzer:", status_buzzer)
        print("----------------------------")

        time.sleep(INTERVAL)

    except Exception as e:
        print("System error:", e)
        time.sleep(1)
