import serial
import time

# ===================== Configuración =====================
PORT = "COM10"        # Cambia por el puerto RS485 real
BAUDRATE = 19200      # Debe coincidir con el PIC

# Constantes del ADC
VREF_V = 5.0          # referencia 5V
ADC_RES = 4095        # resolución de 10 bits

# ===================== Funciones =====================
def crc16_modbus(data: bytes) -> int:
    """Calcula CRC16 estilo Modbus (polinomio 0xA001)."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 0x0001:
                crc >>= 1
                crc ^= 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def construir_trama(id_dev, funcion, periferico, dato):
    """Construye una trama de 7 bytes con CRC16."""
    trama = bytearray(7)
    trama[0] = id_dev
    trama[1] = funcion
    trama[2] = periferico
    trama[3] = (dato >> 8) & 0xFF
    trama[4] = dato & 0xFF
    crc = crc16_modbus(trama[:5])
    trama[5] = crc & 0xFF
    trama[6] = (crc >> 8) & 0xFF
    return bytes(trama)


def validar_trama(trama):
    """Valida CRC y retorna (id, funcion, periferico, dato) si es correcta."""
    if len(trama) != 7:
        return None
    crc_calc = crc16_modbus(trama[:5])
    crc_recv = trama[5] | (trama[6] << 8)
    if crc_calc != crc_recv and crc_recv != 0x0000:  # aceptar CRC válido o 0x0000
        return None
    id_dev = trama[0]
    funcion = trama[1]
    periferico = trama[2]
    dato = (trama[3] << 8) | trama[4]
    return id_dev, funcion, periferico, dato

# ===================== Maestro =====================
def maestro():
    with serial.Serial(PORT, BAUDRATE, timeout=1) as ser:
        print("Modo Maestro iniciado... (Solicitando mediciones al esclavo)")
        while True:
            # 1) Enviar solicitud de medición (ID=0x02, FUNC=0x10, PER=0x05)
            solicitud = construir_trama(0x02, 0x10, 0x05, 0x1111)
            ser.write(solicitud)
            print(">> Trama enviada:", solicitud.hex())
            time.sleep(0.05)

            # 2) Leer respuesta del esclavo
            resp = ser.read(7)
            if len(resp) == 7:
                datos = validar_trama(resp)
                if datos:
                    id_dev, func, per, dato = datos
                    # Convertir a voltaje (0 a 5 V con decimales)
                    voltaje = dato /1000
                    print(f"<< Respuesta válida: ID={id_dev}, FUNC={func}, PER={per}, "
                          f"Dato={dato} cuentas, Voltaje={voltaje:.2f} V")
                else:
                    print("<< Respuesta inválida (CRC)")
            else:
                print("<< No se recibió respuesta")

            time.sleep(1)  # periodo entre solicitudes

# ===================== MAIN =====================
if __name__ == "__main__":
    maestro()
