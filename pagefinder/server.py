import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

PAGE = Path(__file__).with_name("page.html")


def make_handler(finder):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            address = urlsplit(self.path)
            if address.path == "/":
                self.reply(PAGE.read_bytes(), "text/html; charset=utf-8")
            elif address.path == "/ask":
                question = parse_qs(address.query).get("q", [""])[0][:500]
                answers = [asdict(answer) for answer in finder.ask(question)]
                self.reply(json.dumps(answers).encode(), "application/json")
            else:
                self.send_error(404)

        def reply(self, body, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *arguments):
            pass

    return Handler


def make_server(finder, port):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(finder))
