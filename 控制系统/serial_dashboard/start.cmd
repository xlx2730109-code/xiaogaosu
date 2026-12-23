@echo off
setlocal
set "DASHBOARD_LAUNCHER=%~f0"
set "dashboard_python=%USERPROFILE%\.platformio\penv\Scripts\python.exe"
if not exist "%dashboard_python%" set "dashboard_python=python"
"%dashboard_python%" -c "import os; from pathlib import Path; p = Path(os.environ['DASHBOARD_LAUNCHER']); exec(compile(p.read_text(encoding='utf-8').partition('\n# DASHBOARD PYTHON\n')[2], str(p), 'exec'), {'__file__': str(p), '__name__': '__main__'})"
set "dashboard_exit=%ERRORLEVEL%"
if not "%dashboard_exit%"=="0" pause
exit /b %dashboard_exit%

# DASHBOARD PYTHON
import os
import socket
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener


HOST = "127.0.0.1"
PORT = 8765
ROOT = Path(__file__).resolve().parent / "dist"


class DashboardServer(ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def is_dashboard(url, expected):
    try:
        with build_opener(ProxyHandler({})).open(url, timeout=2) as response:
            return response.read(len(expected) + 1) == expected
    except (URLError, OSError):
        return False


def open_edge(url):
    try:
        os.startfile("microsoft-edge:" + url)
    except OSError as error:
        print(f"Could not open Microsoft Edge: {error}", flush=True)
        print(f"Open this address in Edge: {url}", flush=True)


def main():
    url = f"http://{HOST}:{PORT}/"
    expected = (ROOT / "index.html").read_bytes()
    handler = partial(SimpleHTTPRequestHandler, directory=ROOT)

    try:
        server = DashboardServer((HOST, PORT), handler)
    except OSError:
        if not is_dashboard(url, expected):
            raise SystemExit(f"Cannot start the dashboard. Port {PORT} is in use.")
        print(f"Using the running dashboard at {url}", flush=True)
        open_edge(url)
        return

    with server:
        url = f"http://{HOST}:{server.server_port}/"
        print(f"Dashboard: {url}", flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        open_edge(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
