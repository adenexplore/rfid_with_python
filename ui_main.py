import winsound
from PySide6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QListWidget, QHBoxLayout, QVBoxLayout, QGroupBox, QComboBox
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

        # ===== CONTROL =====
        self.ant_select = QComboBox()
        self.ant_select.addItems(["ANT 1", "ANT 2", "ANT 3", "ANT 4"])
        self.power_input = QLineEdit("30")

        # ===== CONNECTION =====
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

        # ===== INVENTORY =====
        self.btn_start = QPushButton("Start Scan")
        self.btn_stop = QPushButton("Stop Scan")
        self.btn_clear = QPushButton("Refresh")

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(False)

        self.btn_start.clicked.connect(self.start_scan)
        self.btn_stop.clicked.connect(self.stop_scan)
        self.btn_clear.clicked.connect(self.clear_epc)

        self.count_label = QLabel("Total Tag: 0")
        self.epc_list = QListWidget()

        inv_btn_layout = QHBoxLayout()
        inv_btn_layout.addWidget(QLabel("Antenna"))
        inv_btn_layout.addWidget(self.ant_select)
        inv_btn_layout.addWidget(QLabel("Power (dBm)"))
        inv_btn_layout.addWidget(self.power_input)
        inv_btn_layout.addWidget(self.btn_start)
        inv_btn_layout.addWidget(self.btn_stop)
        inv_btn_layout.addWidget(self.btn_clear)

        inv_layout = QVBoxLayout()
        inv_layout.addLayout(inv_btn_layout)
        inv_layout.addWidget(self.count_label)
        inv_layout.addWidget(self.epc_list)

        inv_group = QGroupBox("Inventory EPC")
        inv_group.setLayout(inv_layout)

        main_layout = QVBoxLayout()
        main_layout.addWidget(conn_group)
        main_layout.addWidget(self.status)
        main_layout.addWidget(inv_group)
        self.setLayout(main_layout)

    # ===== LOGIC =====

    def handle_connect(self):
        if not self.reader.connected:
            ok, msg = self.reader.connect(
                self.ip_input.text(),
                self.port_input.text()
            )
            if not ok:
                self.status.setText(msg)
                return

            self.reader.set_region()
            self.reader.enable_antenna_check(True)

            self.status.setText("Connected - Ready")
            self.btn_start.setEnabled(True)
            self.btn_connect.setText("Disconnect")

        else:
            self.stop_scan()
            self.reader.disconnect()
            self.status.setText("Disconnected")
            self.btn_start.setEnabled(False)
            self.btn_connect.setText("Connect")

    def start_scan(self):
        self.epc_list.clear()
        self.count_label.setText("Total Tag: 0")

        ant = self.ant_select.currentIndex() + 1
        power = int(self.power_input.text())

        self.reader.set_antenna(ant)
        self.reader.set_power(power)

        self.reader.start_fast_inventory()

        self.inv_thread = InventoryThread(self.reader)
        self.inv_thread.epc_signal.connect(self.add_epc)
        self.inv_thread.start()

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.status.setText("Scanning...")

    def stop_scan(self):
        if self.inv_thread:
            self.inv_thread.stop()
            self.inv_thread.wait()
            self.inv_thread = None

        self.reader.stop_fast_inventory()

        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.status.setText("Scan stopped")

    def clear_epc(self):
        self.epc_list.clear()
        self.count_label.setText("Total Tag: 0")

    def add_epc(self, epc):
        for i in range(self.epc_list.count()):
            if self.epc_list.item(i).text() == epc:
                return

        self.epc_list.addItem(epc)
        self.count_label.setText(f"Total Tag: {self.epc_list.count()}")
        winsound.Beep(800, 100)
