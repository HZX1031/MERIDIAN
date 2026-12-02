"""Linux production settings. PORT must be assigned by the server administrator."""

import os


port_value = os.environ.get("PORT", "")
if not port_value.isascii() or not port_value.isdecimal() or not 1 <= int(port_value) <= 65535:
    raise RuntimeError("Set PORT to the assigned internal listening port (1-65535).")

bind = f"0.0.0.0:{port_value}"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
timeout = 30
accesslog = "-"
errorlog = "-"
capture_output = True
