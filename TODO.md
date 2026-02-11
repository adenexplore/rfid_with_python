# RFID App Fix Plan

- [x] Add `set_region` method to `rfid/reader_client.py`
- [x] Update `disconnect` method in `rfid/reader_client.py` to stop inventory loop thread
- [x] Update `handle_connect` in `ui_main.py` to handle connect/disconnect toggle properly
- [x] Fix antenna and power setting issues for inventory start
