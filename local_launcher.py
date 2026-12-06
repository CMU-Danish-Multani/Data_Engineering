"""Start the local dashboard: python local_launcher.py. Ctrl+C stops both servers."""

import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
BACKEND_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://127.0.0.1:5173"


def check_port(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(f"Port {port} is already in use. Stop that server before launching.") from exc


def wait_ready(process, url, label, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{label} exited before becoming ready (code {process.returncode}).")
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError, OSError):
            pass
        time.sleep(0.25)
    raise RuntimeError(f"{label} was not ready within {timeout}s. Check the server logs above.")


def stop(process):
    # npm spawns Vite as a child. Signal the entire process group on macOS/Linux.
    if os.name == "posix":
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    elif process.poll() is None:
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    process.wait(timeout=5)


def main():
    processes = []
    previous_handlers = {}

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    try:
        python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not python.exists():
            raise RuntimeError("Missing .venv. Run `uv sync --locked` from the repository root first.")
        npm = shutil.which("npm")
        if not npm or not shutil.which("node"):
            raise RuntimeError("Node.js/npm is not on PATH. Install Node.js 22+ and open a new terminal.")
        if not (ROOT / "frontend/node_modules/vite/bin/vite.js").exists():
            raise RuntimeError("Frontend dependencies are missing. Run `cd frontend && npm ci` first.")
        for port in (8000, 5173):
            check_port(port)
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous_handlers[sig] = signal.signal(sig, interrupt)

        def start(command, cwd):
            process = subprocess.Popen(command, cwd=cwd, start_new_session=os.name == "posix")
            processes.append(process)
            return process

        print("Starting backend…", flush=True)
        backend = start([str(python), "-m", "uvicorn", "main:app", "--app-dir", "src",
                         "--host", "127.0.0.1", "--port", "8000"], ROOT)
        wait_ready(backend, BACKEND_URL + "/api/ready", "Backend/database")
        print("Backend ready. Starting frontend…", flush=True)
        frontend = start([npm, "run", "dev"], ROOT / "frontend")
        wait_ready(frontend, FRONTEND_URL, "Frontend")
        print(f"\nDashboard: {FRONTEND_URL}\nAPI docs:  {BACKEND_URL}/docs\nPress Ctrl+C to stop both servers.\n", flush=True)
        while True:
            for name, process in (("Backend", backend), ("Frontend", frontend)):
                if process.poll() is not None:
                    raise RuntimeError(f"{name} exited (code {process.returncode}); stopping both servers.")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping local servers…", flush=True)
        return 0
    except (RuntimeError, OSError) as exc:
        print(f"Launcher: {exc}", file=sys.stderr, flush=True)
        return 1
    finally:
        # A second Ctrl+C must not interrupt cleanup and leave Vite running.
        for sig in previous_handlers:
            signal.signal(sig, signal.SIG_IGN)
        try:
            for process in reversed(processes):
                stop(process)
        finally:
            for sig, handler in previous_handlers.items():
                signal.signal(sig, handler)


if __name__ == "__main__":
    sys.exit(main())
