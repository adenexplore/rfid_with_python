import socket
from rfid.crc16 import crc16


class RFIDReader:
    def __init__(self):
        self.sock = None
        self.connected = False

    # ===== UTIL =====
    def _build_frame(self, cmd, data=b""):
        length = len(data) + 4
        frame = bytes([length, 0x00, cmd]) + data
        crc = crc16(frame)
        return frame + bytes([crc & 0xFF, crc >> 8])

    # ===== CONNECTION =====
    def connect(self, ip, port):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(2)
            self.sock.connect((ip, int(port)))
            self.connected = True

            # realtime inventory param (sekali saja)
            self.set_realtime_param()

            return True, "Connected"
        except Exception as e:
            self.connected = False
            self.sock = None
            return False, str(e)

    def disconnect(self):
        self.connected = False
        if self.sock:
            self.sock.close()
        self.sock = None

    # ===== CONFIG =====
    def set_region(self, region=0x01):
        frame = self._build_frame(0x22, bytes([region, 0x01]))
        self.sock.sendall(frame)
        self.sock.recv(32)

    def enable_antenna_check(self, enable=True):
        frame = self._build_frame(0x66, bytes([0x01 if enable else 0x00]))
        self.sock.sendall(frame)
        self.sock.recv(32)

    def set_realtime_param(self):
        data = bytes([
            0x00,  # EPC C1G2
            0x00,  # ReadPauseTime 10ms
            0x00,  # FilterTime OFF
            0x04,  # QValue
            0x01   # Session S1
        ])
        frame = self._build_frame(0x75, data)
        self.sock.sendall(frame)
        self.sock.recv(32)

    def set_antenna(self, ant):
        ant_mask = 1 << (ant - 1)
        frame = self._build_frame(0x3F, bytes([ant_mask, 0x00]))
        self.sock.sendall(frame)
        self.sock.recv(64)

    def set_power(self, power):
        power = max(5, min(power, 33))  # clamp aman
        frame = self._build_frame(0x2F, bytes([power]))
        self.sock.sendall(frame)
        self.sock.recv(32)

    # ===== FAST INVENTORY =====
    def start_fast_inventory(self):
        frame = self._build_frame(0x50, bytes([0x00]))  # Target A
        self.sock.sendall(frame)
        self.sock.recv(32)

    def stop_fast_inventory(self):
        frame = self._build_frame(0x51)
        self.sock.sendall(frame)
        self.sock.recv(32)
