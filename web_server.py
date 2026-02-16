import socket
import network
import _thread

def start_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect("UTP", "tecnologica")

    print("Conectando WiFi...")
    while not wlan.isconnected():
        pass

    ip = wlan.ifconfig()[0]
    print("\nESP32 listo en: http://" + ip)
    return ip


def start_web_server(handler, telemetry_fn):

    ip = start_wifi()
    addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]

    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(addr)
    s.listen(5)

    print("Servidor HTTP escuchando en puerto 80")

    def server_thread():
        while True:
            cl, remote = s.accept()
            req = cl.recv(1024).decode()

            # ----------- HTML -----------
            if "GET / " in req or "GET /CtrlPWM.html" in req:
                try:
                    with open("CtrlPWM.html") as f:
                        html = f.read()
                    cl.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n")
                    cl.send(html)
                except:
                    cl.send("HTTP/1.1 404 Not Found\r\n\r\nArchivo HTML no encontrado")
                cl.close()
                continue

            # ----------- TELEMETRÍA -----------
            if "GET /telemetry" in req:
                data = telemetry_fn()
                cl.send("HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n")
                cl.send(data)
                cl.close()
                continue

            # ----------- CONTROL KP/KI/VREF -----------
            response = handler(req)
            cl.send("HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n")
            cl.send(response)
            cl.close()

    _thread.start_new_thread(server_thread, ())
