#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

BACKEND_PID=""
FRONTEND_PID=""
BACKEND_WINPID=""
FRONTEND_WINPID=""
BACKEND_JOB_NAME=""
FRONTEND_JOB_NAME=""
CLEANED_UP=0
BACKEND_LOG="$ROOT_DIR/backend/airvana-backend.log"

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
import ctypes, ctypes.wintypes as w, os, shutil, subprocess, sys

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
        ("ActiveProcessLimit", ctypes.c_uint32),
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
k32.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
k32.OpenJobObjectW.restype = w.HANDLE
k32.OpenJobObjectW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
k32.GetCurrentProcess.restype = w.HANDLE
k32.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k32.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]

job_name = os.environ.get("AIRVANA_JOB_NAME") or ("AirvanaJob-%d" % os.getpid())
job = k32.CreateJobObjectW(None, job_name)
if not job and ctypes.get_last_error() == 183:
    job = k32.OpenJobObjectW(0x001F001F, False, job_name)
if job:
    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = 0x2000
    if k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        k32.AssignProcessToJobObject(job, k32.GetCurrentProcess())

try:
    proc = subprocess.Popen(
        cmd,
        cwd=workdir,
        stdout=sys.stdout,
        stderr=sys.stderr,
        close_fds=False,
    )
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

terminate_windows_job() {
  local job_name="$1"
  [[ -n "$job_name" && -n "${PYTHON_BIN:-}" ]] || return 0
  "$PYTHON_BIN" -c '
import ctypes, ctypes.wintypes as w, sys

name = sys.argv[1]
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenJobObjectW.restype = w.HANDLE
k32.OpenJobObjectW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
k32.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
k32.CloseHandle.argtypes = [w.HANDLE]

job = k32.OpenJobObjectW(0x0008, False, name)
if job:
    k32.TerminateJobObject(job, 0)
    k32.CloseHandle(job)
' "$job_name" >/dev/null 2>&1 || true
}

graceful_windows_stop() {
  local pid="$1"
  local winpid="$2"
  local job_name="$3"
  local current_winpid=""
  if [[ -n "$pid" ]]; then
    current_winpid="$(read_winpid "$pid")"
    if [[ -n "$current_winpid" ]]; then
      winpid="$current_winpid"
    fi
  fi
  if [[ "$winpid" =~ ^[0-9]+$ ]]; then
    MSYS_NO_PATHCONV=1 taskkill /T /PID "$winpid" >/dev/null 2>&1 || true
  fi
  local i=0
  while (( i < 20 )); do
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
      sleep 0.1 2>/dev/null || sleep 1
      i=$((i + 1))
    else
      break
    fi
  done
  terminate_windows_job "$job_name"
  stop_windows_tree "$pid" "$winpid"
}

kill_project_service_processes() {
  if [[ "$(uname -s 2>/dev/null || true)" == Linux* ]]; then
    pkill -f "uvicorn app.main:app" 2>/dev/null || true
    pkill -f "$FRONTEND_DIR" 2>/dev/null || true
  fi

  if ! command -v powershell.exe >/dev/null 2>&1; then
    return 0
  fi

  local root_windows
  if command -v wslpath >/dev/null 2>&1; then
    root_windows="$(wslpath -w "$ROOT_DIR" 2>/dev/null || printf '%s' "$ROOT_DIR")"
  else
    root_windows="$(cygpath -w "$ROOT_DIR" 2>/dev/null || printf '%s' "$ROOT_DIR")"
  fi
  AIRVANA_ROOT="$root_windows" powershell.exe -NoProfile -NonInteractive -Command '
$root = $env:AIRVANA_ROOT
$frontendRoot = "$root\frontend"
$procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue
$portPids = @()
$backendPortPids = @()
foreach ($line in (netstat -ano 2>$null)) {
  if ($line -match "LISTENING" -and ($line -match ":8000\s" -or $line -match ":3000\s")) {
    $parts = $line.Trim() -split "\s+"
    if ($parts.Count -gt 0) {
      $ownerPid = [int]$parts[-1]
      $portPids += $ownerPid
      if ($line -match ":8000\s") { $backendPortPids += $ownerPid }
    }
  }
}
$targets = @()
foreach ($p in $procs) {
  $c = [string]$p.CommandLine
  if ([string]::IsNullOrEmpty($c)) { continue }
  $isNode = [string]$p.Name -eq "node.exe"
  $isPython = [string]$p.Name -eq "python.exe"
  $frontend = $isNode -and $c.Contains($frontendRoot) -and ($c.Contains("next\dist\bin\next") -or $c.Contains("next\dist\server\lib\start-server.js"))
  $spawnParent = ""
  if ($isPython -and $c -match "multiprocessing\.spawn" -and $c -match "spawn_main" -and $c -match "parent_pid=(\d+)") { $spawnParent = $Matches[1] }
  $backend = $isPython -and ($c.Contains("uvicorn app.main:app") -or ($spawnParent -and ($backendPortPids -contains [int]$spawnParent)))
  if ($frontend -or $backend) { $targets += $p.ProcessId }
}
foreach ($ownerPid in ($portPids | Select-Object -Unique)) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$ownerPid" -ErrorAction SilentlyContinue
  if ($p -and ($p.CommandLine -match "uvicorn app\.main:app" -or $p.CommandLine -match "multiprocessing\.spawn" -or $p.CommandLine -match "next")) { $targets += $ownerPid }
}
$targets | Select-Object -Unique | ForEach-Object {
  & taskkill /F /T /PID $_ 2>$null | Out-Null
}
' >/dev/null 2>&1 || true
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

  # Attempt graceful termination of the process group if applicable
  if [[ -n "$pgid" && "$pgid" == "$pid" && "$pid" != "$$" ]]; then
    kill -TERM -- -"$pid" 2>/dev/null || true
  fi
  # Terminate the main process
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid" 2>/dev/null || true
  fi
  # Terminate any descendant processes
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
  local job_name="${3:-}"

  if [[ -z "$pid" && -z "$winpid" ]]; then
    return 0
  fi

  if is_windows_shell; then
    graceful_windows_stop "$pid" "$winpid" "$job_name"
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
    echo "Stopping Airvana services..."
    stop_service "$FRONTEND_PID" "$FRONTEND_WINPID" "$FRONTEND_JOB_NAME"
    stop_service "$BACKEND_PID" "$BACKEND_WINPID" "$BACKEND_JOB_NAME"
    kill_project_service_processes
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

echo "Stopping any previous Airvana services..."
kill_project_service_processes
sleep 1

echo "Seeding demo user data..."
(cd "$BACKEND_DIR" && "$PYTHON_BIN" -m app.seed)

set -m 2>/dev/null || true
BACKEND_JOB_NAME="airvana-backend-$$-$RANDOM"
: > "$BACKEND_LOG"
echo "Starting FastAPI backend on http://localhost:8000 ..."
echo "Backend logs: $BACKEND_LOG"
if is_windows_shell; then
  export AIRVANA_JOB_NAME="$BACKEND_JOB_NAME"
  (
    run_windows_job "$BACKEND_DIR" "$PYTHON_BIN" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  ) </dev/null > >(tee -a "$BACKEND_LOG") 2>&1 &
  unset AIRVANA_JOB_NAME
else
  (
    cd "$BACKEND_DIR"
    exec "$PYTHON_BIN" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  ) </dev/null > >(tee -a "$BACKEND_LOG") 2>&1 &
fi
BACKEND_PID=$!
BACKEND_WINPID="$(read_winpid "$BACKEND_PID")"

FRONTEND_JOB_NAME="airvana-frontend-$$-$RANDOM"
echo "Starting Next.js frontend on http://localhost:3000 ..."
if is_windows_shell; then
  export AIRVANA_JOB_NAME="$FRONTEND_JOB_NAME"
  (
    run_windows_job "$FRONTEND_DIR" npm run dev
  ) </dev/null &
  unset AIRVANA_JOB_NAME
else
  (
    cd "$FRONTEND_DIR"
    exec npm run dev
  ) </dev/null &
fi
FRONTEND_PID=$!
FRONTEND_WINPID="$(read_winpid "$FRONTEND_PID")"
set +m 2>/dev/null || true

echo "Airvana is running:"
echo "  Frontend: http://localhost:3000"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo "Press q + Enter or Ctrl+C to stop both servers gracefully."

EXIT_STATUS=0
while true; do
  key=""
  if read -r -n 1 -t 1 key 2>/dev/null; then
    case "$key" in
      q|Q)
        break
        ;;
    esac
  else
    sleep 1
  fi

  if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
    wait "$BACKEND_PID" || EXIT_STATUS=$?
    break
  fi
  if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
    wait "$FRONTEND_PID" || EXIT_STATUS=$?
    break
  fi
done
exit "$EXIT_STATUS"
