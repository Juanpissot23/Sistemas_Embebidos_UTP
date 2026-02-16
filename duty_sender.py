from machine import UART
from config import *

class DutySender:

    def __init__(self):
        self.uart = UART(PIC_UART_ID, baudrate=PIC_BAUD, tx=PIC_TX, rx=PIC_RX)

    def send(self, duty_percent):
        # Saturación
        if duty_percent < 0:
            duty_percent = 0
        if duty_percent > DUTY_MAX:
            duty_percent = DUTY_MAX

        # Convertir a entero
        value = int(duty_percent)

        # Formato esperado por el PIC
        msg = "{}\r".format(value)
        self.uart.write(msg)
