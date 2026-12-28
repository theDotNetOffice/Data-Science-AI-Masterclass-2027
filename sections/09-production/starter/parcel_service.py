"""This file plays the delivery company, like in lecture 2.4. New: every parcel has a tracking code.

Start it in its own terminal, and leave it running:  python parcel_service.py
Then open http://127.0.0.1:9000/parcels/10483 in your browser. Stop it with Ctrl + C.
The live app starts it by itself.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

PARCELS = {  # every other parcel of our shop has been delivered
    10483: {"code": "DL-7", "place": "customs office in Basel", "days": 2},
    10489: {"code": "DL-4", "place": "Corner Shop, 12 Mill Road, Leeds", "days": 1},
    10497: {"code": "DL-9", "place": "parcel centre in Lyon", "days": 1},
}


class ParcelService(BaseHTTPRequestHandler):
    def do_GET(self):
        number = self.path.removeprefix("/parcels/")
        found = number.isdigit() and int(number) in PARCELS
        code, answer = (200, PARCELS[int(number)]) if found else (404, {"error": "I have no open parcel with this number"})
        body = json.dumps(answer).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *parts):
        if __name__ == "__main__":
            print("Question:", self.command, self.path, "-> answer", parts[2])


def open_company():
    return ThreadingHTTPServer(("127.0.0.1", 9000), ParcelService)


class open_in_background:
    """Our app opens the delivery company by itself, and closes it at the end."""

    def __init__(self):
        try:
            self.company = open_company()
            Thread(target=self.company.serve_forever, daemon=True).start()
        except OSError:  # it is already open in another terminal
            self.company = None

    def close(self):
        if self.company:
            self.company.shutdown()
            self.company.server_close()


if __name__ == "__main__":
    print("The delivery company is open at http://127.0.0.1:9000 (stop with Ctrl + C)")
    try:
        open_company().serve_forever()
    except KeyboardInterrupt:
        print("Closed")
