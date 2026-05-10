"""One-shot deployment script: uploads project files and (re)starts the systemd service."""
import sys
import paramiko
from pathlib import Path

# Force UTF-8 output so non-ASCII chars from the Pi don't crash on Windows cp1252
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "egemen.local"
USER = "egemen"
PASSWORD = "123"
REMOTE_DIR = f"/home/{USER}/cihado-daily"
VENV = f"{REMOTE_DIR}/venv"

SYSTEMD_UNIT = f"""\
[Unit]
Description=YouTube Auto-Summarizer
After=network.target

[Service]
User={USER}
WorkingDirectory={REMOTE_DIR}
ExecStart={VENV}/bin/python main.py
Restart=always
RestartSec=30
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
"""

FILES_TO_UPLOAD = [
    "main.py",
    "summarizer.py",
    "poller.py",
    "telegram_client.py",
    "state.py",
    "config.py",
    "channels.json",
    "requirements.txt",
    ".env",
]

LOCAL_ROOT = Path(__file__).parent


def run(ssh: paramiko.SSHClient, cmd: str, check: bool = True) -> str:
    print(f"  $ {cmd}")
    _, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out:
        print(f"    {out}")
    if err:
        print(f"    [stderr] {err}")
    exit_code = stdout.channel.recv_exit_status()
    if check and exit_code != 0:
        print(f"  ERROR: exit code {exit_code}")
        sys.exit(1)
    return out


def sudo(ssh: paramiko.SSHClient, cmd: str, check: bool = True) -> str:
    """Run a command with sudo, supplying the password via stdin."""
    return run(ssh, f"echo '{PASSWORD}' | sudo -S {cmd} 2>&1", check=check)


def remote_exists(sftp: paramiko.SFTPClient, path: str) -> bool:
    try:
        sftp.stat(path)
        return True
    except OSError:
        return False


def upload(sftp: paramiko.SFTPClient, local_path: Path, remote_path: str):
    print(f"  upload: {local_path.name} -> {remote_path}")
    sftp.put(str(local_path), remote_path)


def main():
    print(f"Connecting to {USER}@{HOST}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD)
    sftp = ssh.open_sftp()
    print("Connected.\n")

    print("1. Creating remote directory...")
    run(ssh, f"mkdir -p {REMOTE_DIR}")

    print("\n2. Uploading project files...")
    for filename in FILES_TO_UPLOAD:
        local = LOCAL_ROOT / filename
        if not local.exists():
            print(f"  SKIP (not found): {filename}")
            continue
        remote_path = f"{REMOTE_DIR}/{filename}"
        if filename == ".env" and remote_exists(sftp, remote_path):
            print(f"  SKIP (already exists on remote): {filename}")
            continue
        upload(sftp, local, remote_path)

    print("\n3. Installing system packages and Python venv...")
    # Force-stop unattended-upgrades and clear any apt/dpkg locks
    sudo(ssh, r"bash -c 'systemctl kill --signal=SIGKILL unattended-upgrades 2>/dev/null; "
              r"sleep 2; "
              r"rm -f /var/lib/dpkg/lock-frontend /var/lib/dpkg/lock /var/cache/apt/archives/lock; "
              r"dpkg --configure -a 2>/dev/null; true'", check=False)
    sudo(ssh, "apt-get install -y python3-venv python3-pip")
    sudo(ssh, "systemctl start unattended-upgrades", check=False)
    run(ssh, f"python3 -m venv {VENV}")
    run(ssh, f"{VENV}/bin/pip install -r {REMOTE_DIR}/requirements.txt --quiet")

    print("\n4. Writing systemd service file...")
    unit_path = "/etc/systemd/system/youtube-summarizer.service"
    tmp_path = "/tmp/youtube-summarizer.service"
    with sftp.open(tmp_path, "w") as f:
        f.write(SYSTEMD_UNIT)
    sudo(ssh, f"mv {tmp_path} {unit_path}")
    sudo(ssh, "systemctl daemon-reload")

    print("\n5. Enabling and (re)starting the service...")
    sudo(ssh, "systemctl enable youtube-summarizer.service")
    sudo(ssh, "systemctl restart youtube-summarizer.service")

    print("\n6. Checking service status...")
    status = run(ssh, "systemctl is-active youtube-summarizer.service", check=False)
    if status.strip() == "active":
        print("  Service is ACTIVE.")
    else:
        print(f"  Service status: {status}")
        print("  Last logs:")
        sudo(ssh, "journalctl -u youtube-summarizer.service -n 20 --no-pager", check=False)

    sftp.close()
    ssh.close()
    print("\nDeployment complete.")


if __name__ == "__main__":
    main()
