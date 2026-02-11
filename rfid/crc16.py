PRESET_VALUE = 0xFFFF
POLYNOMIAL = 0x8408

def crc16(data: bytes):
    PRESET = 0xFFFF
    POLY = 0x8408
    crc = PRESET

    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ POLY
            else:
                crc >>= 1

    return crc & 0xFFFF

