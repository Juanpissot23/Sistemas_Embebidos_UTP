from time import ticks_ms, ticks_diff
from config import *
from control_pi import PIIncremental
from adc_reader import ADCReader
from duty_sender import DutySender
from web_server import start_web_server

# ===== OLED SH1106 =====
from sh1106 import SH1106
from machine import Pin, I2C

# ===== Node-RED Client =====
import urequests
import utime
import ujson
import network

NODE_RED_URL = "http://10.253.54.220:1880/telemetry"

import _thread

# Inicializar OLED (SDA=21, SCL=22)
i2c = I2C(0, scl=Pin(21), sda=Pin(18))
oled = SH1106(i2c)


def oled_update(vref, vout, duty, kp, ki):
    """Actualiza la pantalla OLED con los valores actuales."""
    oled.fill(0)

    oled.text("Vref: {:.1f} V".format(vref), 0, 0)
    oled.text("Vout: {:.2f} V".format(vout), 0, 10)
    oled.text("Duty: {:.1f}%".format(duty), 0, 20)

    oled.text("Kp: {:.3f}".format(kp), 0, 40)
    oled.text("Ki: {:.3f}".format(ki), 0, 50)

    oled.show()


print("Inicializando módulos...")

pi = PIIncremental()
adc = ADCReader()
sender = DutySender()

# =======================================
#   VALORES DEL CONTROL (SIEMPRE AUTO)
# =======================================
ref = 0.0
q0 = 0.0
q1 = 0.0
pi.set_gains(q0, q1)

# Variables solo para telemetría
last_vout = 0.0
last_duty = 0.0

# Suavizado
vout_window = []

# =======================================
#   NODE-RED
# =======================================
def send_to_node_red():
    """Hilo que envía los datos cada 10 segundos sin bloquear nada."""
    global last_duty, ref, last_vout, q0, q1

    # Esperar WiFi
    sta = network.WLAN(network.STA_IF)
    while not sta.isconnected():
        print("Esperando WiFi...")
        utime.sleep(1)

    print("WiFi lista → Enviando a Node-RED cada 10s...")

    while True:
        try:
            data = {
                "duty": last_duty,
                "vref": ref,
                "vout": last_vout,
                "kp": q0,
                "ki": q1
            }

            resp = urequests.post(NODE_RED_URL, json=data)
            resp.close()
            print("ENVIADO → Node-RED:", data)

        except Exception as e:
            print("ERROR enviando:", e)

        utime.sleep(10)


# =======================================
#       HANDLER WEB (PARÁMETROS)
# =======================================
def http_handler(request):
    global q0, q1, ref

    # --- Cambiar Kp ---
    if "/set_kp" in request:
        v = float(request.split("value=")[1].split(" ")[0])
        q0 = v
        pi.set_gains(q0, q1)
        return "Kp actualizado"

    # --- Cambiar Ki ---
    if "/set_ki" in request:
        v = float(request.split("value=")[1].split(" ")[0])
        q1 = v
        pi.set_gains(q0, q1)
        return "Ki actualizado"

    # --- Cambiar referencia ---
    if "/set_ref" in request:
        v = float(request.split("value=")[1].split(" ")[0])
        ref = v
        pi.reset()
        return "Referencia actualizada"

    return "Comando no reconocido"


# =======================================
#         TELEMETRÍA ROBUSTA
# =======================================
def get_telemetry():
    global last_vout, last_duty, vout_window

    try:
        vout_raw = adc.read_voltage()

        vout_window.append(vout_raw)
        if len(vout_window) > 4:
            vout_window.pop(0)

        vout_avg = sum(vout_window) / len(vout_window)
        duty = pi.u

        last_vout = vout_avg
        last_duty = duty

        return "{:.2f},{:.2f},{:.2f}".format(ref, vout_avg, duty)

    except:
        return "{:.2f},{:.2f},{:.2f}".format(ref, last_vout, last_duty)


# =======================================
#         LOOP PRINCIPAL
# =======================================
def main_loop():
    global last_vout, last_duty

    last_ctrl = ticks_ms()

    while True:
        now = ticks_ms()

        # Control PI AUTOMÁTICO SIEMPRE
        if ticks_diff(now, last_ctrl) >= TS_MS:
            last_ctrl = now

            try:
                vout = adc.read_voltage()
                duty = pi.update(ref, vout, DUTY_MAX)
                sender.send(duty)

                # ---- ACTUALIZAR OLED ----
                oled_update(ref, vout, duty, q0, q1)

            except:
                pass  # evita bloqueos por errores momentáneos


_thread.start_new_thread(send_to_node_red, ())

# =======================================
#  LANZAR SERVIDOR WEB
# =======================================
_thread.start_new_thread(start_web_server, (http_handler, get_telemetry))

# =======================================
#  INICIAR LOOP PRINCIPAL
# =======================================
main_loop()
