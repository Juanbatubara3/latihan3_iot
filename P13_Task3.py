import network
import time
import ujson
import urequests
import dht
from machine import Pin, ADC

SSID = "Wokwi-GUEST"
PASSWORD = ""

API_KEY = "AIzaSyBHluSZmoLD4u38XMkFPJZd8TqR45pGQZs"
DATABASE_URL = "https://iot-projectkel-default-rtdb.asia-southeast1.firebasedatabase.app"
DATA_PATH = "test/mqttfirebase/task3"

EMAIL = "kael@gmail.com"
PASSWORD_AUTH = "mikroskil"

id_token = None

PIN_DHT = 15
PIN_LDR = 34
PIN_PIR = 27

BATAS_CAHAYA = 2000
INTERVAL = 3

sensor_dht = dht.DHT22(Pin(PIN_DHT))

sensor_ldr = ADC(Pin(PIN_LDR))
sensor_ldr.atten(ADC.ATTN_11DB)

sensor_pir = Pin(PIN_PIR, Pin.IN)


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


def read_sensors():
    sensor_dht.measure()

    temperature = sensor_dht.temperature()
    humidity = sensor_dht.humidity()

    light_value = sensor_ldr.read()
    motion_value = sensor_pir.value()

    if light_value > BATAS_CAHAYA:
        light_status = "Redup"
    else:
        light_status = "Terang"

    if motion_value == 1:
        motion_status = "Terdeteksi"
    else:
        motion_status = "Tidak ada gerakan"

    data_sensor = {
        "suhu": temperature,
        "kelembapan": humidity,
        "cahaya_adc": light_value,
        "kondisi_cahaya": light_status,
        "gerakan": motion_value,
        "status_gerakan": motion_status
    }

    return data_sensor


def print_sensor_data(data):
    print("-----------------------------")
    print("Suhu:", data["suhu"], "C")
    print("Kelembapan:", data["kelembapan"], "%")
    print("Cahaya ADC:", data["cahaya_adc"])
    print("Kondisi Cahaya:", data["kondisi_cahaya"])
    print("Gerakan:", data["status_gerakan"])
    print("-----------------------------")


connect_wifi()
firebase_login()

print("System ready - Task 3 IoT Monitoring")

while True:
    try:
        data = read_sensors()

        print_sensor_data(data)

        firebase_update(data)

        time.sleep(INTERVAL)

    except Exception as e:
        print("Sensor error:", e)
        time.sleep(3)
