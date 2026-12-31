"""notify_api — the Supplier Notification REST API (a local stand-in for an enterprise service; provided).

    GET  /health                                              200
    POST /v2/notifications   header X-API-Key, header Idempotency-Key
         {"invoice_number": "INV-88004", "template": "RECEIPT_MISSING"}
         201 {"notification_id": "NTF-0001", "status": "queued"}   200 the same body when the key was seen before
         401 bad key · 422 unknown template or field · 503 when NOTIFY_FAIL=1

Run:  NOTIFY_API_KEY=... python notify_api.py        (port NOTIFY_PORT, default 8702)
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("NOTIFY_API_KEY", "")
TEMPLATES = {"RECEIPT_MISSING", "PRICE_VARIANCE", "DUPLICATE_INVOICE"}
SENT = {}


class Handler(BaseHTTPRequestHandler):
    def _reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._reply(200, {"status": "ok"}) if self.path == "/health" else self._reply(404, {"detail": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path != "/v2/notifications":
            return self._reply(404, {"detail": "not found"})
        if not KEY or self.headers.get("X-API-Key") != KEY:
            return self._reply(401, {"detail": "invalid API key"})
        if os.environ.get("NOTIFY_FAIL") == "1":
            return self._reply(503, {"detail": "temporarily unavailable"})
        if set(body) != {"invoice_number", "template"} or body["template"] not in TEMPLATES:
            return self._reply(422, {"detail": f"expected invoice_number and template in {sorted(TEMPLATES)}"})
        idem = self.headers.get("Idempotency-Key", "")
        if not idem:
            return self._reply(422, {"detail": "Idempotency-Key header is required"})
        if idem in SENT:
            return self._reply(200, SENT[idem])
        SENT[idem] = {"notification_id": f"NTF-{len(SENT) + 1:04d}", "status": "queued"}
        return self._reply(201, SENT[idem])

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("NOTIFY_PORT", "8702"))), Handler).serve_forever()
