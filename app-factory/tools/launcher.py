"""
Generic app launcher (Windows). ONE copy of this file is used for every app;
everything app-specific comes from config.json (written by tools/build_app.py).

Lifecycle guarantees
  * One instance per app (named mutex). Launching again (e.g. double-clicking
    another file) just opens another window on the running server.
  * The first instance ("owner") starts the local web server, opens an Edge/Chrome
    app window with a private profile, and waits until the LAST window is closed.
  * It then stops the server and deletes the temporary copies of opened files.
  * The server runs inside a Windows Job Object with KILL_ON_JOB_CLOSE, so even if
    this launcher is killed or crashes, Windows kills the server with it.

Debug:  <app>.exe --debug [file]   opens your default browser (URL bar + F12) and
        keeps the server up until you click OK in the message box.
"""
import ctypes
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from ctypes import wintypes as wt
from pathlib import Path
from urllib.parse import quote

import psutil

# ------------------------------------------------------------------ config
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))  # bundled files
CFG = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
NAME = CFG["name"]
APP_ID = CFG["id"]
PORT = int(CFG["port"])
SERVER_EXE = BASE / CFG["server_exe"]
HOST = "127.0.0.1"                      # must match the Caddyfile (bind 127.0.0.1)

DATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / APP_ID
OPENED = DATA / "opened"                # temp copies of opened files (served at /__opened/)
PROFILE = DATA / "browser-profile"      # private browser profile (keeps the app's own storage)
LOG = DATA / "server.log"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MUTEX_NAME = f"{APP_ID}-launcher"       # installer.iss uses the same name (AppMutex)

k32 = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None
_JOB = None                              # keep the job handle alive for the whole process


# ------------------------------------------------------- Windows job object
class _BasicLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32)]


class _IoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", _BasicLimits),
                ("IoInfo", _IoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


def _create_kill_on_close_job():
    """A job that kills every process in it when its last handle closes
    (which Windows does automatically when this launcher exits, however it exits)."""
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wt.LPCWSTR]
    k32.CreateJobObjectW.restype = wt.HANDLE
    k32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
    k32.SetInformationJobObject.restype = wt.BOOL
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return None
    info = _ExtendedLimits()
    info.BasicLimitInformation.LimitFlags = 0x2000          # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    ok = k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))  # 9 = ExtendedLimitInformation
    return job if ok else None


def _add_to_job(job, proc) -> bool:
    k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    k32.AssignProcessToJobObject.restype = wt.BOOL
    return bool(k32.AssignProcessToJobObject(job, int(proc._handle)))


def _acquire_instance_lock():
    """Returns (handle, is_owner). The first launcher to create the mutex is the owner."""
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
    k32.CreateMutexW.restype = wt.HANDLE
    handle = k32.CreateMutexW(None, False, MUTEX_NAME)
    already_exists = ctypes.get_last_error() == 183          # ERROR_ALREADY_EXISTS
    return handle, not already_exists


# ----------------------------------------------------------------- helpers
def error(msg: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(0, msg, NAME, 0x10)
    except Exception:
        print(msg, file=sys.stderr)


def port_open(timeout: float = 0.3) -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_port(timeout: float, proc=None) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if port_open():
            return True
        if proc is not None and proc.poll() is not None:     # server died (bad config...)
            return False
        time.sleep(0.1)
    return False


def start_server() -> subprocess.Popen:
    env = dict(os.environ, OPENED_DIR=OPENED.as_posix())
    log = open(LOG, "wb")
    try:
        proc = subprocess.Popen(
            [str(SERVER_EXE), "run", "--config", str(BASE / "Caddyfile"), "--adapter", "caddyfile"],
            cwd=str(BASE), env=env, creationflags=NO_WINDOW,
            stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    finally:
        log.close()                                           # the child keeps its own handle
    if _JOB:
        _add_to_job(_JOB, proc)
    return proc


def stop_server(proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                pass


def find_browser():
    roots = [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
             os.environ.get("LOCALAPPDATA")]
    for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for root in roots:
            if root and (Path(root) / rel).exists():
                return str(Path(root) / rel)
    return None


def open_window(url: str) -> bool:
    exe = find_browser()
    if not exe:
        return False
    PROFILE.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={PROFILE}",
                      "--no-first-run", "--no-default-browser-check", "--disable-background-mode"])
    return True


def _browser_processes():
    """Main (non --type=) browser processes that use THIS app's private profile."""
    key = str(PROFILE).lower()
    found = []
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() not in ("msedge.exe", "chrome.exe"):
                continue
            cmd = p.cmdline()
            if any(a.startswith("--type=") for a in cmd):     # helper process, not the browser itself
                continue
            if any(key in a.lower() for a in cmd):
                found.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return found


def wait_until_windows_closed() -> None:
    """Block until every window of this app (this profile) is closed."""
    start = time.time()
    while not _browser_processes():                           # wait for the window to appear
        if time.time() - start > 45:
            return
        time.sleep(0.3)
    misses = 0
    while misses < 2:                                         # ~2 s with no window = closed
        misses = 0 if _browser_processes() else misses + 1
        time.sleep(1)


# -------------------------------------------------------------------- main
def main() -> None:
    global _JOB
    debug = "--debug" in sys.argv[1:]
    args = [a for a in sys.argv[1:] if a != "--debug"]

    DATA.mkdir(parents=True, exist_ok=True)
    lock, owner = _acquire_instance_lock()                    # keep `lock` referenced until exit

    if owner:
        shutil.rmtree(OPENED, ignore_errors=True)             # leftovers from a crashed session
    OPENED.mkdir(parents=True, exist_ok=True)

    # A file passed by Windows (double-click / "Open with") -> served at /__opened/<name>
    query = ""
    if args and Path(args[0]).is_file():
        src = Path(args[0])
        shutil.copyfile(src, OPENED / src.name)
        query = "?file=" + quote(src.name, safe="")
    url = f"http://{HOST}:{PORT}/{query}"

    # ---- not the owner: the server is (being) started by the first instance
    if not owner:
        if not wait_for_port(20):
            error(f"{NAME} could not reach its local server (port {PORT}).")
            return
        if debug:
            os.startfile(url)
        elif not open_window(url):
            error("Microsoft Edge or Google Chrome is required.")
        return

    # ---- owner: run the server, show the window, clean up when it is closed
    server = None
    try:
        if port_open():
            error(f"Port {PORT} is already used by another program.\n"
                  f"Change \"port\" in this app's app.json and rebuild.")
            return
        _JOB = _create_kill_on_close_job()
        server = start_server()
        if not wait_for_port(20, server):
            error(f"The local server could not start.\nSee {LOG}")
            return
        if debug:
            os.startfile(url)
            ctypes.windll.user32.MessageBoxW(
                0, f"Debug mode.\n\nServer: {url}\n\nClick OK to stop the server.", NAME, 0x40)
        else:
            if not open_window(url):
                error("Microsoft Edge or Google Chrome is required.")
                return
            wait_until_windows_closed()
    finally:
        if server is not None:
            stop_server(server)
        shutil.rmtree(OPENED, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:                                  # the job object still kills the server
        error(f"Unexpected error: {exc}")
