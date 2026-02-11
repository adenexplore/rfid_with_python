from PySide6.QtCore import QThread, Signal
from rfid.crc16 import crc16

class InventoryThread(QThread):
    epc_signal = Signal(str)

    def __init__(self, reader):
        super().__init__()
        self.reader = reader
        self.running = True
        self.buffer = b""

    def run(self):
        sock = self.reader.sock
        sock.settimeout(1)

        while self.running:
            try:
                data = sock.recv(4096)
                if data:
                    print("RECV STREAM:", data.hex())
                    self.buffer += data

                self.buffer += data

                while len(self.buffer) >= 5:
                    length = self.buffer[0]
                    frame_len = length + 1

                    if len(self.buffer) < frame_len:
                        break

                    frame = self.buffer[:frame_len]
                    self.buffer = self.buffer[frame_len:]

                    self.parse_frame(frame)

            except:
                pass

    def parse_frame(self, resp):
        if len(resp) < 8:
            return

        if crc16(resp[:-2]) != (resp[-2] | (resp[-1] << 8)):
            return

        cmd = resp[2]

        # heartbeat / system frame
        if cmd == 0x00:
            return

        # real-time inventory response
        if cmd != 0x80:
            return

        status = resp[3]
        if status != 0x00:
            return

        ant = resp[4]
        epc_len = resp[5]

        epc = resp[6:6 + epc_len].hex().upper()
        rssi = resp[6 + epc_len]

        self.epc_signal.emit(epc)



    def stop(self):
        self.running = False
        self.quit()
        self.wait()
