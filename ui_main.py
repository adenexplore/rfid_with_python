import winsound
from PySide6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QListWidget, QHBoxLayout, QVBoxLayout, QGroupBox, QComboBox, QCheckBox
)

from rfid.reader_client import RFIDReader
from rfid.inventory_thread import InventoryThread


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.reader = RFIDReader()
        self.inv_thread = None

        self.setWindowTitle("RFID Inventory System")
        self.setGeometry(300, 150, 650, 500)

        self.ant_select = QComboBox()
        self.ant_select.addItems(["ANT 1", "ANT 2", "ANT 3", "ANT 4"])
        self.power_input = QLineEdit("30")
        self.buzzer_checkbox = QCheckBox("Enable Buzzer Sound")
        self.buzzer_checkbox.setChecked(True)

        # ===== Connection =====
        self.ip_input = QLineEdit("192.168.0.250")
        self.port_input = QLineEdit("27011")
        self.btn_connect = QPushButton("Connect")
        self.status = QLabel("Status: Disconnected")

        self.btn_connect.clicked.connect(self.handle_connect)

        conn_layout = QHBoxLayout()
        conn_layout.addWidget(QLabel("IP"))
        conn_layout.addWidget(self.ip_input)
        conn_layout.addWidget(QLabel("Port"))
        conn_layout.addWidget(self.port_input)
        conn_layout.addWidget(self.btn_connect)

        conn_group = QGroupBox("Connection")
        conn_group.setLayout(conn_layout)

        # ===== Inventory =====
        self.btn_start = QPushButton("Start Inventory")
        self.btn_stop = QPushButton("Stop")
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(False)

        self.btn_start.clicked.connect(self.start_inventory)
        self.btn_stop.clicked.connect(self.stop_inventory)

        self.epc_list = QListWidget()

        inv_btn_layout = QHBoxLayout()
        inv_btn_layout.addWidget(QLabel("Antenna"))
        inv_btn_layout.addWidget(self.ant_select)
        inv_btn_layout.addWidget(QLabel("Power (dBm)"))
        inv_btn_layout.addWidget(self.power_input)
        inv_btn_layout.addWidget(self.btn_start)
        inv_btn_layout.addWidget(self.btn_stop)

        inv_layout = QVBoxLayout()
        inv_layout.addLayout(inv_btn_layout)
        inv_layout.addWidget(self.epc_list)

        inv_group = QGroupBox("Inventory EPC")
        inv_group.setLayout(inv_layout)

        main_layout = QVBoxLayout()
        main_layout.addWidget(conn_group)
        main_layout.addWidget(self.status)
        main_layout.addWidget(inv_group)
        self.setLayout(main_layout)

    # ================= LOGIC =================

    def handle_connect(self):
        if not self.reader.connected:
            success, msg = self.reader.connect(
                self.ip_input.text(),
                self.port_input.text()
            )

            if success:
                # WAJIB SET REGION DULU
                if not self.reader.set_region(0x01):  # China / ganti ETSI kalau perlu
                    self.status.setText("Failed set region")
                    return

                self.status.setText("Status: Connected")
                self.btn_start.setEnabled(True)
                self.btn_connect.setText("Disconnect")
        else:
            if self.inv_thread:
                self.inv_thread.stop()
                self.inv_thread = None
            self.reader.disconnect()
            self.status.setText("Status: Disconnected")
            self.btn_start.setEnabled(False)
            self.btn_connect.setText("Connect")


    def start_inventory(self):
        # Stop any existing inventory loop
        self.reader.stop_inventory_loop()

        ant = self.ant_select.currentIndex() + 1
        power = int(self.power_input.text())

        # 1️⃣ set antenna
        if not self.reader.set_antenna(ant):
            self.status.setText("Set antenna failed")
            return

        # 2️⃣ set power
        if not self.reader.set_power(power):
            self.status.setText("Set power failed")
            return

        # 3️⃣ start inventory
        self.reader.start_inventory()

        self.inv_thread = InventoryThread(self.reader)
        self.inv_thread.epc_signal.connect(self.add_epc)
        self.inv_thread.start()

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)

    def stop_inventory(self):
        if self.inv_thread:
            self.inv_thread.stop()
            self.inv_thread = None

        self.reader.stop_inventory()
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.status.setText("Inventory stopped")

    def add_epc(self, epc):
        # Check for duplicates
        for i in range(self.epc_list.count()):
            if self.epc_list.item(i).text() == epc:
                return  # Already exists

        self.epc_list.addItem(epc)

        # Play buzzer if enabled
        if self.buzzer_checkbox.isChecked():
            winsound.Beep(800, 200)  # Frequency 800Hz, duration 200ms
