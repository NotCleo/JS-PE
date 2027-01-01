# Serves the built page on this computer only. usage: serve.py [port] [folder]
import functools, http.server, os, sys

WWW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "sim", "www")


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


def server(port=0, folder=WWW):
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=folder))


if __name__ == "__main__":
    try:
        s = server(int(sys.argv[1]) if len(sys.argv) > 1 else 8000, *sys.argv[2:3])
    except OSError as e:
        sys.exit("cannot use this port: %s; choose another one with PORT=" % e)
    print("The simulator: http://localhost:%d/   Ctrl-C ends it." % s.server_port, flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print()
