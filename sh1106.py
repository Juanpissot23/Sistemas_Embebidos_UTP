# Driver SH1106 para MicroPython
# Funciona con ESP32 + OLED 128x64 I2C
# Pines recomendados: SDA=21, SCL=22

from micropython import const
import framebuf

SH1106_I2C_ADDR = const(0x3C)   # Tu módulo usa 0x3C

class SH1106(framebuf.FrameBuffer):
    def __init__(self, i2c, width=128, height=64, addr=SH1106_I2C_ADDR):
        self.i2c = i2c
        self.addr = addr
        self.width = width
        self.height = height

        self.pages = self.height // 8
        self.buffer = bytearray(self.width * self.pages)

        super().__init__(self.buffer, self.width, self.height, framebuf.MONO_VLSB)

        self.init_display()

    def write_cmd(self, cmd):
        self.i2c.writeto(self.addr, b'\x00' + bytearray([cmd]))

    def write_data(self, buf):
        self.i2c.writeto(self.addr, b'\x40' + buf)

    def init_display(self):
        init_cmds = [
            0xAE,
            0xD5, 0x80,
            0xA8, 0x3F,
            0xD3, 0x00,
            0x40,
            0xAD, 0x8B,
            0xA1,
            0xC8,
            0xDA, 0x12,
            0x81, 0x7F,
            0xD9, 0xF1,
            0xDB, 0x40,
            0xA4,
            0xA6,
            0xAF,
        ]

        for cmd in init_cmds:
            self.write_cmd(cmd)

        self.fill(0)
        self.show()

    def show(self):
        for page in range(self.pages):
            self.write_cmd(0xB0 + page)
            self.write_cmd(0x02)
            self.write_cmd(0x10)

            start = page * self.width
            end = start + self.width
            self.write_data(self.buffer[start:end])
