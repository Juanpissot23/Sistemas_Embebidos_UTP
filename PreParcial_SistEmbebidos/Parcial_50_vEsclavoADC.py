import serial
import struct
import time

# ==== Configuración Puerto Serie ====
puerto = "COM10"  # <-- cámbialo según tu PC (ej: "/dev/ttyUSB0" en Linux)
baudrate = 19200
ser = serial.Serial(puerto, baudrate, timeout=0.5)

# ==== Constantes del protocolo ====
SLAVE_ID = 0x02
SLAVE_FUNC = 0x10
SLAVE_PER = 0x05
FRAME_LEN = 7


# ==== Función para enviar respuesta ====
def enviar_trama(valor_mv: int):
    valor_mv = max(0, min(5000, valor_mv))  # limitar entre 0–5000

    hi = (valor_mv >> 8) & 0xFF
    lo = valor_mv & 0xFF

    trama = bytes([
        SLAVE_ID,
        SLAVE_FUNC,
        SLAVE_PER,
        hi,
        lo,
        0x00,  # cola / sin CRC
        0x00
    ])

    ser.write(trama)
    print(f"[PC-ESCLAVO] Respuesta enviada: {trama.hex(' ').upper()} -> {valor_mv} mV")


# ==== Bucle principal ====
print("=== Esclavo Python (modo manual) en ejecución ===")
while True:
    data = ser.read(FRAME_LEN)

    if len(data) == FRAME_LEN:
        id_rx, func_rx, per_rx, d1, d2, c1, c2 = struct.unpack("7B", data)
        print(f"\n[PC-ESCLAVO] Trama recibida del maestro: {data.hex(' ').upper()}")
        print(f"   ID={id_rx:02X}  FUNC={func_rx:02X}  PER={per_rx:02X}  DATA=({d1:02X} {d2:02X})")

        if id_rx == SLAVE_ID and func_rx == SLAVE_FUNC and per_rx == SLAVE_PER:
            try:
                valor = int(input("Ingrese el valor en mV (0–5000): "))
            except ValueError:
                print("⚠ Valor inválido, usando 0 mV.")
                valor = 0

            enviar_trama(valor)

            if valor > 3000:
                print(f"--> LED ENCENDIDO (valor={valor} mV)")
            else:
                print(f"--> LED APAGADO (valor={valor} mV)")
        else:
            print("[PC-ESCLAVO] Trama ignorada (no corresponde al ID/FUNC/PER)")

    time.sleep(0.05)