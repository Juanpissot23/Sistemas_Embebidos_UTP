# ==========================
# CONFIGURACIÓN GENERAL
# ==========================

ADC_PIN = 34                    # ADC boost
VREF_ADC = 3.3
ADC_RES  = 4095
GAIN_DIV = 5.7                  # Divisor 47k / 10k

DUTY_MAX = 50.0                 # %

TS_MS = 100                     # Ts = 0.1 s
TELEMETRY_MS = 40               # 25 Hz

# UART hacia el PIC
PIC_UART_ID = 2
PIC_TX = 17
PIC_RX = 16
PIC_BAUD = 115200

# Calibración lineal Vout = M_CAL * Vadc + B_CAL
M_CAL = 7.299       # pendiente nueva
B_CAL = -4.26     # offset nuevo
