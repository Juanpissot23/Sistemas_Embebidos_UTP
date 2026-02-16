import sys, time
import serial
from serial.tools import list_ports

# === Config básica ===
PORT = "COM10"           # Cambia si hace falta
BAUD = 19200
READ_TIMEOUT = 0.05
WRITE_TIMEOUT = 0.5
BYTES_PER_FRAME = 7
ID_WHITELIST = {0x01, 0x02}  # IDs válidos de esclavos


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def to_hex_line(b: bytes) -> str:
    return " ".join(f"{x:02X}" for x in b)


def pick_port(explicit_port=None) -> str:
    if explicit_port:
        return explicit_port
    ports = list(list_ports.comports())
    if not ports:
        print("[ERROR] No hay puertos. Conecta el RS485-USB.")
        sys.exit(1)
    for p in ports:
        desc = (p.description or "").lower()
        if any(k in desc for k in ("usb", "serial", "ch340", "cp210", "ftdi")):
            return p.device
    return ports[0].device


def open_serial(port: str) -> serial.Serial:
    ser = serial.Serial(
        port=port,
        baudrate=BAUD,
        bytesize=serial.EIGHTBITS,
        parity=serial.PARITY_NONE,
        stopbits=serial.STOPBITS_ONE,
        timeout=READ_TIMEOUT,
        write_timeout=WRITE_TIMEOUT,
        rtscts=False,
        dsrdtr=False,
        xonxoff=False,
    )
    try:
        ser.setDTR(False)
        ser.setRTS(False)  # Arranca en RX
    except Exception:
        pass
    return ser


def parse_frame(frame: bytes):
    if len(frame) != BYTES_PER_FRAME:
        return None
    dev_id = frame[0]
    func = frame[1]
    perif = frame[2]
    data_hi = frame[3]
    data_lo = frame[4]
    data16 = (data_hi << 8) | data_lo
    tail16 = (frame[5] | (frame[6] << 8))  # CRC recibido (LSB | MSB<<8)
    return dev_id, func, perif, data16, data_hi, data_lo, tail16


def find_frame_start(buf: bytearray, id_whitelist: set[int] | None):
    if id_whitelist:
        upto = len(buf) - BYTES_PER_FRAME
        for i in range(max(0, upto+1)):
            if buf[i] in id_whitelist:
                return i
        return -1
    else:
        return 0 if len(buf) >= BYTES_PER_FRAME else -1


def frames_from_buffer(rx_buf: bytearray, id_whitelist: set[int] | None):
    frames = []
    while len(rx_buf) >= BYTES_PER_FRAME:
        start = find_frame_start(rx_buf, id_whitelist)
        if start == -1:
            if rx_buf:
                ts = time.strftime('%H:%M:%S')
                print(f"{ts} [RAW] {to_hex_line(bytes(rx_buf))}")
                rx_buf.clear()
            break
        if start > 0:
            ts = time.strftime('%H:%M:%S')
            print(f"{ts} [RAW] {to_hex_line(bytes(rx_buf[:start]))}")
            del rx_buf[:start]
        if len(rx_buf) < BYTES_PER_FRAME:
            break
        frame = bytes(rx_buf[:BYTES_PER_FRAME])
        del rx_buf[:BYTES_PER_FRAME]
        frames.append(frame)
    return frames


def main():
    if __file__.endswith("serial.py"):
        print("[ERROR] Renombra este archivo. 'serial.py' choca con pyserial.")
        sys.exit(1)

    port = pick_port(PORT if PORT else None)
    ser = open_serial(port)
    print(f"[OK] Escuchando {port} @ {BAUD}. Teclas: r (toggle RTS), d (toggle DTR), q (salir)\n")

    try:
        import msvcrt
        have_kbd = True
    except Exception:
        have_kbd = False

    rx_buf = bytearray()
    last_any_rx = time.time()
    last_data16 = None  # <<--- Guarda el último valor DATA

    try:
        while True:
            chunk = ser.read(512)
            if chunk:
                last_any_rx = time.time()
                rx_buf.extend(chunk)
                for frame in frames_from_buffer(rx_buf, ID_WHITELIST):
                    parsed = parse_frame(frame)
                    if not parsed:
                        continue

                    dev_id, func, perif, data16, dhi, dlo, tail16 = parsed

                    # --- Clasificación maestro/esclavo ---
                    role = "MAESTRO"
                    if func & 0x80:
                        role = "ESCLAVO (ERROR)"
                    elif func in (3, 4):  # Lectura
                        if dhi > 0 and dhi < 0x20:
                            role = "ESCLAVO"
                    elif func in (6, 16):  # Escritura
                        if perif != 0 or data16 != 0:
                            role = "ESCLAVO"

                    # --- CRC ---
                    crc_calc = crc16_modbus(frame[:-2])
                    crc_recv = tail16
                    crc_ok = (crc_calc == crc_recv)
                    extra = f" CRC_RECV={crc_recv:04X} CRC_CALC={crc_calc:04X} OK={crc_ok}"

                    # --- Solo imprime si cambia DATA ---
                    if last_data16 != data16:
                        ts = time.strftime('%H:%M:%S')
                        print(f"{ts} [{role}] {to_hex_line(frame)} "
                              f"ID={dev_id:02X} F={func:02X} P={perif:02X} "
                              f"DATA={data16:04X} (HI={dhi:02X} LO={dlo:02X}){extra}")
                        last_data16 = data16

            else:
                time.sleep(0.003)

            # --- Teclas para control ---
            if have_kbd and msvcrt.kbhit():
                ch = msvcrt.getch().decode(errors="ignore").lower()
                if ch == 'r':
                    try:
                        ser.setRTS(not ser.rts)
                        print(f"[INFO] RTS -> {int(ser.rts)}")
                    except Exception as e:
                        print(f"[WARN] No se pudo cambiar RTS: {e!r}")
                elif ch == 'd':
                    try:
                        ser.setDTR(not ser.dtr)
                        print(f"[INFO] DTR -> {int(ser.dtr)}")
                    except Exception as e:
                        print(f"[WARN] No se pudo cambiar DTR: {e!r}")
                elif ch == 'q':
                    break

            if time.time() - last_any_rx > 3.0:
                print("[TIP] No hay RX. Prueba 'r' para alternar RTS, verifica A/B y GND común.")
                last_any_rx = time.time()

    except KeyboardInterrupt:
        pass
    finally:
        try:
            ser.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
