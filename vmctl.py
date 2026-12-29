"""Power control for qemu / libvirt VMs (shared by the panel and KVM nodes)."""
import os, signal, subprocess, threading, time
import termsess
ENVLOCK = threading.Lock()

def stop(P, name, port, password, wait=45):
    if P.cfg.dry: return
    if P.backend() == "libvirt":
        P.virsh("shutdown", name, check=False)
        for _ in range(wait):
            time.sleep(1)
            if "shut off" in (P.virsh("domstate", name, check=False) or ""): return
        P.virsh("destroy", name, check=False); return
    pid = P._pid(name)
    if not pid: return
    if P.is_win(name):
        try:
            import socket as _s
            with _s.socket(_s.AF_UNIX) as sk:
                sk.settimeout(5); sk.connect(os.path.join(P.cfg.data_dir, "vms", name, "mon.sock")); sk.recv(1024); sk.sendall(b"system_powerdown\n"); time.sleep(.5)
        except Exception: pass
        for _ in range(max(wait, 150)):
            if not P._pid(name): return
            time.sleep(1)
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass
        time.sleep(1); return
    files = []
    try:
        cmd, env, files = termsess.ssh_cmd("127.0.0.1", port, "root", password)
        cmd = ["ssh", "-T", "-o", "ConnectTimeout=8"] + cmd[2:] + ["poweroff"]
        subprocess.run(cmd, env=env, capture_output=True, timeout=25)
    except Exception: pass
    finally:
        for f in files:
            try: os.unlink(f)
            except OSError: pass
    for _ in range(wait):
        if not P._pid(name): return
        time.sleep(1)
    try: os.kill(pid, signal.SIGKILL)
    except OSError: pass
    time.sleep(1)

def start(P, name, port, password, vcpus, ram_mb, disk_gb):
    if P.cfg.dry: return
    if P.backend() == "libvirt": P.virsh("start", name); return
    if P._pid(name): return
    with ENVLOCK:
        os.environ.update(FN_VM_VCPUS=str(vcpus), FN_VM_RAM_MB=str(ram_mb), FN_VM_DISK_GB=str(disk_gb))
        P.run(P._qemu_cmd(name, port), timeout=60)
    if P.is_win(name): P.wait_rdp(port)
    else: P.wait_ssh("127.0.0.1", port); P.wait_login(port, password)

def running(P, name):
    if P.cfg.dry: return True
    if P.backend() == "libvirt": return "running" in (P.virsh("domstate", name, check=False) or "")
    return bool(P._pid(name))
