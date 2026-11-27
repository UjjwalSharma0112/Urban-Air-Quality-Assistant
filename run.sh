#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

BACKEND_PID=""
FRONTEND_PID=""
BACKEND_WINPID=""
FRONTEND_WINPID=""
CLEANED_UP=0

is_windows_shell() {
  case "$(uname -s 2>/dev/null || true)" in
    MINGW*|MSYS*|CYGWIN*) return 0 ;;
    *) return 1 ;;
  esac
}

run_windows_job() {
  local workdir="$1"
  shift
  # Wrap the service in a Windows Job Object (JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
  # so the kernel kills all descendants (uvicorn reloader/workers, npm/cmd/next/node)
  # if this wrapper exits or is killed, even if intermediate parents exit on Ctrl+C.
  exec "$PYTHON_BIN" -c '
import ctypes, ctypes.wintypes as w, shutil, subprocess, sys

workdir = sys.argv[1]
cmd = sys.argv[2:]
if cmd[0] == "npm":
    cmd[0] = shutil.which("npm.cmd") or shutil.which("npm") or cmd[0]

k32 = ctypes.WinDLL("kernel32", use_last_error=True)

class IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64),
        ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64),
        ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64),
        ("OtherTransferCount", ctypes.c_uint64),
    ]

class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", w.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", w.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", w.DWORD),
        ("SchedulingClass", w.DWORD),
    ]

class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]

k32.CreateJobObjectW.restype = w.HANDLE
k32.GetCurrentProcess.restype = w.HANDLE
k32.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k32.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]

job = k32.CreateJobObjectW(None, None)
if job:
    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = 0x2000
    if k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        k32.AssignProcessToJobObject(job, k32.GetCurrentProcess())

try:
    proc = subprocess.Popen(cmd, cwd=workdir)
    sys.exit(proc.wait())
except KeyboardInterrupt:
    sys.exit(130)
' "$workdir" "$@"
}

read_winpid() {
  local pid="$1"
  if [[ -n "$pid" && -r "/proc/$pid/winpid" ]]; then
    cat "/proc/$pid/winpid" 2>/dev/null || true
  fi
}

collect_posix_descendants() {
  local parent="$1"
  local child
  while read -r child; do
    [[ -n "$child" ]] || continue
    collect_posix_descendants "$child"
    echo "$child"
  done < <(ps -eo pid=,ppid= 2>/dev/null | awk -v p="$parent" '$2 == p { print $1 }')
}

stop_windows_tree() {
  local pid="$1"
  local winpid="$2"
  local current_winpid=""

  if [[ -n "$pid" ]]; then
    current_winpid="$(read_winpid "$pid")"
    if [[ -n "$current_winpid" ]]; then
      winpid="$current_winpid"
    fi
  fi

  if [[ "$winpid" =~ ^[0-9]+$ ]]; then
    # Kill the entire Windows process tree before touching the MSYS wrapper PID,
    # otherwise child processes (e.g. node.exe / uvicorn workers) get orphaned.
    if ! MSYS_NO_PATHCONV=1 taskkill /F /T /PID "$winpid" >/dev/null 2>&1; then
      if command -v powershell.exe >/dev/null 2>&1; then
        powershell.exe -NoProfile -NonInteractive -Command "
          \$root = $winpid;
          \$procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue;
          function Stop-Tree([int]\$p) {
            \$procs | Where-Object { \$_.ParentProcessId -eq \$p } | ForEach-Object {
              Stop-Tree \$_.ProcessId;
              Stop-Process -Id \$_.ProcessId -Force -ErrorAction SilentlyContinue
            }
          };
          Stop-Tree \$root
        " >/dev/null 2>&1 || true
      fi
    fi
  fi

  if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid" 2>/dev/null || true
    kill -KILL "$pid" 2>/dev/null || true
  fi
}

stop_posix_tree() {
  local pid="$1"
  [[ -n "$pid" ]] || return 0

  local descendants=""
  descendants="$(collect_posix_descendants "$pid" || true)"

  local pgid=""
  pgid="$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d '[:space:]' || true)"

  if [[ -n "$pgid" && "$pgid" == "$pid" && "$pid" != "$$" ]]; then
    kill -TERM -- -"$pid" 2>/dev/null || true
  fi
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid" 2>/dev/null || true
  fi
  if [[ -n "$descendants" ]]; then
    local child
    for child in $descendants; do
      kill -TERM "$child" 2>/dev/null || true
    done
  fi

  local i=0
  while (( i < 30 )); do
    local any_alive=0
    if [[ -n "$pgid" && "$pgid" == "$pid" && "$pid" != "$$" ]] && kill -0 -- -"$pid" 2>/dev/null; then
      any_alive=1
    elif kill -0 "$pid" 2>/dev/null; then
      any_alive=1
    else
      local child
      for child in $descendants; do
        if kill -0 "$child" 2>/dev/null; then
          any_alive=1
          break
        fi
      done
    fi
    if (( any_alive == 0 )); then
      return 0
    fi
    sleep 0.1 2>/dev/null || sleep 1
    i=$((i + 1))
  done

  if [[ -n "$pgid" && "$pgid" == "$pid" && "$pid" != "$$" ]]; then
    kill -KILL -- -"$pid" 2>/dev/null || true
  fi
  kill -KILL "$pid" 2>/dev/null || true
  if [[ -n "$descendants" ]]; then
    local child
    for child in $descendants; do
      kill -KILL "$child" 2>/dev/null || true
    done
  fi
}

stop_service() {
  local pid="$1"
  local winpid="$2"

  if [[ -z "$pid" && -z "$winpid" ]]; then
    return 0
  fi

  if is_windows_shell; then
    stop_windows_tree "$pid" "$winpid"
  else
    stop_posix_tree "$pid"
  fi
}

cleanup() {
  local exit_code=$?
  if [[ "$CLEANED_UP" -eq 1 ]]; then
    return
  fi
  CLEANED_UP=1
  trap - EXIT
  trap '' HUP INT TERM
  set +e

  if [[ -n "$FRONTEND_PID" || -n "$BACKEND_PID" ]]; then
    echo ""
    echo "Stopping BreatheWise services..."
    stop_service "$FRONTEND_PID" "$FRONTEND_WINPID"
    stop_service "$BACKEND_PID" "$BACKEND_WINPID"
    wait 2>/dev/null || true
    echo "Stopped."
  fi

  exit "$exit_code"
}

trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

# Resolve Python binary inside backend/.venv (Windows Git Bash or Linux/macOS)
resolve_backend_python() {
  if [[ -x "$BACKEND_DIR/.venv/Scripts/python.exe" ]]; then
    echo "$BACKEND_DIR/.venv/Scripts/python.exe"
  elif [[ -x "$BACKEND_DIR/.venv/bin/python" ]]; then
    echo "$BACKEND_DIR/.venv/bin/python"
  else
    echo ""
  fi
}

PYTHON_BIN="$(resolve_backend_python)"

if [[ -z "$PYTHON_BIN" ]]; then
  echo "Creating backend virtual environment..."
  if command -v python3 >/dev/null 2>&1; then
    python3 -m venv "$BACKEND_DIR/.venv"
  else
    python -m venv "$BACKEND_DIR/.venv"
  fi
  PYTHON_BIN="$(resolve_backend_python)"
  "$PYTHON_BIN" -m pip install -r "$BACKEND_DIR/requirements.txt"
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  echo "Installing frontend dependencies..."
  (cd "$FRONTEND_DIR" && npm install)
fi

# Ensure .env files exist from examples if missing
if [[ ! -f "$BACKEND_DIR/.env" && -f "$BACKEND_DIR/.env.example" ]]; then
  cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
  echo "Created backend/.env from backend/.env.example"
fi

if [[ ! -f "$FRONTEND_DIR/.env.local" && -f "$FRONTEND_DIR/.env.example" ]]; then
  cp "$FRONTEND_DIR/.env.example" "$FRONTEND_DIR/.env.local"
  echo "Created frontend/.env.local from frontend/.env.example"
fi

set -m 2>/dev/null || true
echo "Starting FastAPI backend on http://localhost:8000 ..."
if is_windows_shell; then
  (
    run_windows_job "$BACKEND_DIR" "$PYTHON_BIN" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  ) </dev/null &
else
  (
    cd "$BACKEND_DIR"
    exec "$PYTHON_BIN" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  ) </dev/null &
fi
BACKEND_PID=$!
BACKEND_WINPID="$(read_winpid "$BACKEND_PID")"

echo "Starting Next.js frontend on http://localhost:3000 ..."
if is_windows_shell; then
  (
    run_windows_job "$FRONTEND_DIR" npm run dev
  ) </dev/null &
else
  (
    cd "$FRONTEND_DIR"
    exec npm run dev
  ) </dev/null &
fi
FRONTEND_PID=$!
FRONTEND_WINPID="$(read_winpid "$FRONTEND_PID")"
set +m 2>/dev/null || true

echo "BreatheWise is running:"
echo "  Frontend: http://localhost:3000"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo "Press Ctrl+C to stop both servers."

EXIT_STATUS=0
if (( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 3) )); then
  wait -n || EXIT_STATUS=$?
else
  wait "$BACKEND_PID" "$FRONTEND_PID" || EXIT_STATUS=$?
fi
exit "$EXIT_STATUS"
