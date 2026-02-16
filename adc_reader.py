# ==========================
# LECTOR ADC
# ==========================
from machine import ADC, Pin
from config import *

class ADCReader:

    def __init__(self, adc_pin=ADC_PIN):
        self.adc = ADC(Pin(adc_pin))
        self.adc.atten(ADC.ATTN_11DB)
        self.adc.width(ADC.WIDTH_12BIT)

    def read_voltage(self):
        raw = self.adc.read()
        v_adc = raw * VREF_ADC / ADC_RES    # tensión en el pin ADC (0–3.3 V)

        # --- Calibración corregida ---
        v_out = M_CAL * v_adc + B_CAL

        if v_out < 0:
            v_out = 0.0                     # por seguridad

        return v_out
