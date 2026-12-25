"""Lecture 2.4: this file plays the delivery company. Start it and leave it running.

You do not need to read it. Run it in its own terminal:  python parcel_service.py
Then open http://127.0.0.1:9000/parcels/10483 in your browser. Stop it with Ctrl + C.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PARCELS = {
    "10480": {"order_id": 10480, "status": "delivered", "city": "Leeds", "arrives": "Monday"},
    "10481": {"order_id": 10481, "status": "delivered", "city": "York", "arrives": "Friday"},
    "10482": {"order_id": 10482, "status": "delivered", "city": "Bath", "arrives": "Thursday"},
    "10483": {"order_id": 10483, "status": "in transit", "city": "Leeds", "arrives": "Tuesday"},
}


class ParcelService(BaseHTTPRequestHandler):
    def do_GET(self):
        number = self.path.removeprefix("/parcels/")
        found = self.path.startswith("/parcels/") and number in PARCELS
        code, answer = (200, PARCELS[number]) if found else (404, {"error": "I do not know this parcel"})

        body = json.dumps(answer).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *parts):
        print("Question:", self.command, self.path, "-> answer", parts[2])


if __name__ == "__main__":
    print("The delivery company is open at http://127.0.0.1:9000 (stop with Ctrl + C)")
    try:
        ThreadingHTTPServer(("127.0.0.1", 9000), ParcelService).serve_forever()
    except KeyboardInterrupt:
        print("Closed")
