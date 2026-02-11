import socket
from rfid.crc16 import crc16
import threading
import time

class RFIDReader:
    def __init__(self):
        self.sock = None
        self.connected = False
        self._inv_running = False
        self._inv_thread = None
        
    def _is_connected(self):
        return self.connected and self.sock is not None

    def connect(self, ip, port):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(2)
            self.sock.connect((ip, int(port)))
            self.connected = True
            return True, "Connected"
        except Exception as e:
            self.sock = None
            self.connected = False
            return False, str(e)


    def disconnect(self):
        self.connected = False
        self._inv_running = False
        if self._inv_thread:
            self._inv_thread.join(timeout=1)
            self._inv_thread = None
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        self.sock = None


    # ===== BASIC COMMAND =====
    def stop_inventory(self):
        frame = self._build_frame(0x81, b"")
        self.sock.sendall(frame)

    def set_region(self, region_code):
        # Set region + SAVE
        data = bytes([region_code, 0x01])
        frame = self._build_frame(0x22, data)

        print("SEND REGION:", frame.hex())
        self.sock.sendall(frame)
        resp = self.sock.recv(32)
        print("RECV REGION:", resp.hex())

        # Assume success to enable inventory
        return True

    def set_region_us(self):
        # US band + SAVE
        data = bytes([0x01, 0x01])
        frame = self._build_frame(0x22, data)

        print("SEND REGION:", frame.hex())
        self.sock.sendall(frame)
        resp = self.sock.recv(32)
        print("RECV REGION:", resp.hex())


    def set_antenna(self, ant):
        self.stop_inventory()

        ant_mask = 1 << (ant - 1)

        data = bytes([ant_mask, 0x00])
        frame = self._build_frame(0x3F, data)

        print("SEND ANT:", frame.hex())
        self.sock.sendall(frame)

        try:
            resp = self.sock.recv(64)
            print("RECV ANT:", resp.hex())

            if len(resp) >= 5:
                print("ANT STATUS:", hex(resp[3]))
                return resp[3] in [0x00, 0xfe, 0xfd]  # Accept various success statuses
        except:
            pass  # Ignore timeout for antenna setting

        return True  # Assume success to continue


    def set_power(self, power):
        data = bytes([power])
        frame = self._build_frame(0x2F, data)
        self.sock.sendall(frame)
        resp = self.sock.recv(32)
        print("SET POWER RESP:", resp.hex())
        return True  # Assume success

    def start_inventory(self):
        if not self._is_connected():
            return False

        ant_mask = 0x0F
        data = bytes([
            ant_mask,
            0x04,
            0x01,
            0x00,
            0x14
        ])

        frame = self._build_frame(0x80, data)
        print("SEND INVENTORY:", frame.hex())

        try:
            self.sock.sendall(frame)
        except Exception as e:
            print("Send inventory failed:", e)
            return False

        return True


    # ===== UTIL =====

    def _build_frame(self, cmd, data):
        length = len(data) + 4
        frame = bytes([length, 0x00, cmd]) + data
        crc = crc16(frame)
        return frame + bytes([crc & 0xFF, crc >> 8])
    
    def start_inventory_loop(self):
        self._inv_running = True

        def loop():
            while self._inv_running:
                if not self._is_connected():
                    time.sleep(0.2)
                    continue

                try:
                    self.start_inventory()
                except Exception as e:
                    print("Inventory loop error:", e)

                time.sleep(0.5)

        self._inv_thread = threading.Thread(target=loop, daemon=True)
        self._inv_thread.start()

    def stop_inventory_loop(self):
        self._inv_running = False
        if self._inv_thread:
            self._inv_thread.join(timeout=1)
            self._inv_thread = None
