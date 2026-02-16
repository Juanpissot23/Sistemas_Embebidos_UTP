# NodeRed_client.py

import urequests
import utime

NODE_RED_URL = "http://10.253.54.220:1880/telemetry"

# Estos nombres serán reemplazados por main.py
get_last_duty = lambda: 0
get_ref = lambda: 0
get_last_vout = lambda: 0
get_q0 = lambda: 0
get_q1 = lambda: 0

def send_to_node_red(duty, vref, vout, kp, ki):
    data = {
        "duty": duty,
        "vref": vref,
        "vout": vout,
        "kp": kp,
        "ki": ki
    }

    try:
        import ujson

        payload = ujson.dumps(data)  # ← JSON puro
        headers = {
            'Content-Type': 'application/json',
            'Content-Length': str(len(payload))
        }

        resp = urequests.post(NODE_RED_URL, data=payload, headers=headers)
        resp.close()

        print("ENVIADO:", payload)

    except Exception as e:
        print("ERROR enviando a Node-RED:", e)


def loop_sender():
    global get_last_duty, get_ref, get_last_vout, get_q0, get_q1

    # Esperar a que los getters estén listos
    while get_last_duty is None:
        print("Esperando inyección desde main.py...")
        utime.sleep(1)

    # Esperar a que exista conexión WiFi
    import network
    sta = network.WLAN(network.STA_IF)

    while not sta.isconnected():
        print("Esperando conexión WiFi...")
        utime.sleep(1)

    print("Conexión WiFi detectada, iniciando envío a Node-RED...")

    # Comienza el bucle principal
    while True:
        try:
            send_to_node_red(
                duty=get_last_duty(),
                vref=get_ref(),
                vout=get_last_vout(),
                kp=get_q0(),
                ki=get_q1()
            )
        except Exception as e:
            print("Error inesperado en envio:", e)

        utime.sleep(10)
