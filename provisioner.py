"""KVM/QEMU provisioning through libvirt (virsh / virt-install / qemu-img). Standard library only."""
import os, re, shutil, socket, subprocess, time, shlex, signal, functools
import forwarder, threading, tempfile
_tl = threading.local()
def set_progress(cb): _tl.cb = cb
def pg(msg, pct=None):
    cb = getattr(_tl, "cb", None)
    if cb:
        try: cb(msg, pct)
        except Exception: pass

def env(k, d): return os.environ.get(k, d)

class Cfg:
    @property
    def dry(self): return env("FN_DRY_RUN", "0") == "1"
    data_dir = property(lambda s: env("FN_DATA_DIR", "/var/lib/freenode"))
    base_image = property(lambda s: env("FN_BASE_IMAGE", "/var/lib/freenode/images/base.qcow2"))
    network = property(lambda s: env("FN_NETWORK", "network=default"))          # or bridge=br0
    os_variant = property(lambda s: env("FN_OS_VARIANT", "ubuntu22.04"))
    public_host = property(lambda s: env("FN_PUBLIC_HOST", ""))                 # needed for NAT mode
    port_base = property(lambda s: int(env("FN_PORT_BASE", "20000")))
    port_range = property(lambda s: int(env("FN_PORT_RANGE", "200")))
    forward_mode = property(lambda s: env("FN_FORWARD_MODE", "proxy" if in_container() else "iptables"))  # proxy | iptables
    forward_bind = property(lambda s: env("FN_FORWARD_BIND", "0.0.0.0"))
    max_vms = property(lambda s: int(env("FN_MAX_VMS", "10")))
    boot_timeout = property(lambda s: int(env("FN_BOOT_TIMEOUT", "240" if s.virt_type == "kvm" else "1200")))
    @property
    def virt_type(s):
        v = env("FN_VIRT_TYPE", "auto")
        if v == "auto": return "kvm" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "qemu"   # qemu = software emulation (TCG), very slow
        return v
    uri = property(lambda s: env("LIBVIRT_DEFAULT_URI", "qemu:///system"))
    fwd_helper = property(lambda s: env("FN_FWD_HELPER", "/usr/local/sbin/freenode-fwd"))
    vcpus = property(lambda s: int(env("FN_VM_VCPUS", "2")))
    ram_mb = property(lambda s: int(env("FN_VM_RAM_MB", "2048")))
    disk_gb = property(lambda s: int(env("FN_VM_DISK_GB", "10")))
@functools.lru_cache(maxsize=1)
def _libvirt_ok():
    if not shutil.which("virsh") or not shutil.which("virt-install"): return False
    try: return subprocess.run(["virsh", "-c", env("LIBVIRT_DEFAULT_URI", "qemu:///system"), "list"], capture_output=True, timeout=10).returncode == 0
    except Exception: return False

def backend():
    """libvirt (virt-install) or qemu (direct qemu-system with user-mode networking, no libvirt/root/bridge needed)."""
    b = env("FN_BACKEND", "auto")
    if b in ("libvirt", "qemu"): return b
    return "libvirt" if _libvirt_ok() else "qemu"

def in_container():
    try:
        r = subprocess.run(["systemd-detect-virt", "--container"], capture_output=True, text=True, timeout=5)
        return r.returncode == 0 and r.stdout.strip() not in ("", "none")
    except Exception: return False
cfg = Cfg()
NAME_RE = re.compile(r"^fn-[a-f0-9]{8}$")
IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})/\d+")

class ProvisionError(Exception): pass

def run(cmd, timeout=120, check=True):
    if cfg.dry:
        print("[dry-run]", " ".join(shlex.quote(c) for c in cmd)); return ""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError: raise ProvisionError(f"{cmd[0]} is not installed.")
    except subprocess.TimeoutExpired: raise ProvisionError(f"{cmd[0]} timed out.")
    if check and r.returncode != 0:
        raise ProvisionError(f"{cmd[0]} failed: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout

def virsh(*a, **k): return run(["virsh", "-c", cfg.uri, *a], **k)

def nat_mode(): return backend() == "qemu" or cfg.network.startswith("network=")

def host_check():
    c = []
    def add(name, ok, hint=""): c.append({"name": name, "ok": bool(ok), "hint": hint})
    if cfg.dry:
        add("Dry-run mode (no real VMs are created)", True); return c
    if backend() == "qemu":
        add("Backend: direct QEMU (no libvirt needed)", True)
        for t in ("qemu-system-x86_64", "qemu-img"): add(t, shutil.which(t) is not None, "apt install qemu-system-x86 qemu-utils")
        add("cloud-localds or genisoimage (cloud-init ISO)", bool(shutil.which("cloud-localds") or shutil.which("genisoimage") or shutil.which("xorriso")), "apt install cloud-image-utils")
        add("Base image " + cfg.base_image, os.path.isfile(cfg.base_image), "Run install.sh or set FN_BASE_IMAGE")
        add("FN_PUBLIC_HOST set", bool(cfg.public_host), "Set your server's public IP/domain in /etc/freenode.env")
        if cfg.virt_type == "kvm": add("/dev/kvm readable+writable", os.access("/dev/kvm", os.R_OK | os.W_OK), "sudo usermod -aG kvm $USER (re-login) or sudo chmod 666 /dev/kvm, or set FN_VIRT_TYPE=qemu")
        else: add("No usable KVM (missing or no permission): using slow software emulation", True)
        return c
    if cfg.virt_type == "kvm":
        add("/dev/kvm (hardware virtualisation)", os.path.exists("/dev/kvm"),
            "Enable VT-x/AMD-V. In LXC/LXD pass /dev/kvm into the container and enable nesting (see README), or set FN_VIRT_TYPE=qemu")
    else:
        add("No KVM: using slow software emulation (FN_VIRT_TYPE=qemu). VMs boot in minutes and run ~10-50x slower", True)
    if in_container(): add("/dev/net/tun (needed for VM networking in a container)", os.path.exists("/dev/net/tun"), "Pass /dev/net/tun into the container")
    for t in ("virsh", "virt-install", "qemu-img"):
        add(t, shutil.which(t) is not None, "apt install qemu-kvm libvirt-daemon-system virtinst qemu-utils")
    add("Base image " + cfg.base_image, os.path.isfile(cfg.base_image), "Run install.sh or set FN_BASE_IMAGE")
    ok = False
    if shutil.which("virsh"):
        try: ok = subprocess.run(["virsh", "-c", cfg.uri, "list"], capture_output=True, timeout=10).returncode == 0
        except Exception: ok = False
    add("libvirt reachable (" + cfg.uri + ")", ok, "Add the service user to the libvirt group")
    if nat_mode():
        add("FN_PUBLIC_HOST set (NAT mode)", bool(cfg.public_host), "Set your server's public IP/domain in /etc/freenode.env")
        if cfg.forward_mode == "iptables": add("Port-forward helper", os.path.isfile(cfg.fwd_helper), "Installed by install.sh")
        try:
            out = subprocess.run(["virsh", "-c", cfg.uri, "net-info", "default"], capture_output=True, text=True, timeout=10).stdout
            add("libvirt NAT network 'default' is active", re.search(r"Active:\s+yes", out) is not None, "virsh net-start default (needs CAP_NET_ADMIN; enable nesting in LXC)")
        except Exception: add("libvirt NAT network 'default' is active", False, "virsh net-start default")
    return c

def vm_missing(name):
    """True if a machine row refers to a VM that does not exist on this host (e.g. created in demo mode)."""
    if cfg.dry or not NAME_RE.match(name or ""): return False
    if backend() == "qemu": return not os.path.isfile(os.path.join(cfg.data_dir, "vms", name, "disk.qcow2"))
    return subprocess.run(["virsh", "-c", cfg.uri, "domstate", name], capture_output=True).returncode != 0

def ssh_target(kind, ip, port, vm_ip):
    """Where the server should connect to reach a machine's SSH."""
    if kind == "kvm":
        return ("127.0.0.1", int(port)) if backend() == "qemu" else (vm_ip or ip, 22)
    return (ip, int(port or 22))

def restore_vms(rows):
    """Direct-QEMU backend: after a host reboot, relaunch VMs that should be running. rows: (name, port)."""
    if cfg.dry or backend() != "qemu": return
    for name, port in rows:
        if NAME_RE.match(name or "") and not _pid(name) and os.path.isfile(os.path.join(cfg.data_dir, "vms", name, "disk.qcow2")):
            try: run(_qemu_cmd(name, port), timeout=60)
            except Exception as e: print("restart failed", name, e)

def restore_forwards(rows):
    """Re-create in-process forwarders after a restart. rows: (ssh_port, vm_ip)."""
    if cfg.dry or backend() == "qemu" or not nat_mode() or cfg.forward_mode != "proxy": return
    for port, ip in rows:
        try: forwarder.start(port, ip, 22, cfg.forward_bind)
        except OSError as e: print("forward restore failed", port, e)

def host_ready(): return all(x["ok"] for x in host_check())

def pick_port(used):
    for p in range(cfg.port_base, cfg.port_base + cfg.port_range):
        if p not in used: return p
    raise ProvisionError("No free forwarding ports left (raise FN_PORT_RANGE).")

def find_ip(name):
    if cfg.dry: return "192.168.122." + str(10 + sum(map(ord, name)) % 200)
    deadline = time.time() + cfg.boot_timeout
    while time.time() < deadline:
        for src in ("lease", "arp", "agent"):
            out = virsh("domifaddr", name, "--source", src, check=False, timeout=15) or ""
            m = IP_RE.search(out)
            if m: return m.group(1)
        time.sleep(4)
    raise ProvisionError("VM did not get an IP address in time.")

def wait_ssh(ip, port=22):
    if cfg.dry: return
    t0 = time.time(); deadline = t0 + cfg.boot_timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((ip, int(port)), timeout=4) as s:
                s.settimeout(4)
                if s.recv(4).startswith(b"SSH"): return
        except OSError: pass
        pg(f"Booting the operating system… {int(time.time() - t0)}s", min(88, 62 + (time.time() - t0) / max(cfg.boot_timeout, 1) * 60))
        time.sleep(4)
    raise ProvisionError("VM booted but SSH never became reachable.")

def wait_login(port, password):
    """sshd answers before cloud-init has set the root password; wait until a real password login works."""
    if cfg.dry: return
    fd, ap = tempfile.mkstemp(prefix="bnprobe"); os.write(fd, b"#!/bin/sh\necho \"$BN_PW\"\n"); os.close(fd); os.chmod(ap, 0o700)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "SSH_ASKPASS": ap, "SSH_ASKPASS_REQUIRE": "force", "BN_PW": password, "DISPLAY": ":0", "HOME": os.environ.get("HOME", "/tmp")}
    cmd = ["ssh", "-T", "-p", str(port), "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "PreferredAuthentications=password,keyboard-interactive",
           "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1", "-o", "ConnectTimeout=8", "root@127.0.0.1", "true"]
    try:
        pg("Finishing first-boot setup (cloud-init)…", 90); deadline = time.time() + 300
        while time.time() < deadline:
            try:
                if subprocess.run(cmd, env=env, capture_output=True, timeout=30).returncode == 0: return
            except subprocess.TimeoutExpired: pass
            time.sleep(4)
        raise ProvisionError("The VM is up but root password login never became available.")
    finally:
        try: os.unlink(ap)
        except OSError: pass

def _userdata(name, password):
    return f"""#cloud-config
hostname: {name}
ssh_pwauth: true
disable_root: false
write_files:
  - path: /etc/ssh/sshd_config.d/01-freenode.conf
    content: |
      PermitRootLogin yes
      PasswordAuthentication yes
chpasswd:
  expire: false
  users:
    - {{name: root, password: "{password}", type: text}}
runcmd:
  - [sh, -c, "systemctl restart ssh || systemctl restart sshd"]
"""

def is_win(name): return os.path.isfile(os.path.join(cfg.data_dir, "vms", name, "windows"))

def _qemu_cmd(name, port):
    vmdir = os.path.join(cfg.data_dir, "vms", name)
    kvm = cfg.virt_type == "kvm"; win = is_win(name)
    cpu = ("host,hv_relaxed,hv_vapic,hv_spinlocks=0x1fff,hv_time" if kvm else "max") if win else ("host" if kvm else "max")
    cmd = ["qemu-system-x86_64", "-name", name, "-machine", "q35", "-accel", "kvm" if kvm else "tcg,thread=multi",
            "-cpu", cpu, "-smp", str(cfg.vcpus), "-m", str(cfg.ram_mb),
            "-drive", f"file={vmdir}/disk.qcow2,if=virtio,format=qcow2",
            "-drive", f"file={vmdir}/seed.iso,if=virtio,format=raw,readonly=on",
            "-netdev", f"user,id=n0,hostfwd=tcp:{cfg.forward_bind}:{int(port)}-:{3389 if win else 22}",
            "-device", "virtio-net-pci,netdev=n0", "-display", "none",
            "-monitor", f"unix:{vmdir}/mon.sock,server,nowait" if win else "none",
            "-serial", f"file:{vmdir}/console.log", "-pidfile", f"{vmdir}/qemu.pid", "-daemonize"]
    if win: cmd += ["-rtc", "base=localtime", "-vga", "std"]
    return cmd

def _pid(name):
    try:
        pid = int(open(os.path.join(cfg.data_dir, "vms", name, "qemu.pid")).read().strip()); os.kill(pid, 0); return pid
    except Exception: return None

def _make_win_seed(vmdir, name, password):
    """OpenStack config-drive that cloudbase-init reads: sets the Administrator password and hostname."""
    root = os.path.join(vmdir, "cfg"); d = os.path.join(root, "openstack", "latest"); os.makedirs(d, exist_ok=True)
    import json as _j
    open(os.path.join(d, "meta_data.json"), "w").write(_j.dumps({"uuid": name, "name": name, "hostname": name[:15].replace("_", "-"), "admin_pass": password, "meta": {}}))
    open(os.path.join(d, "user_data"), "w").write("")
    tool = shutil.which("genisoimage") or shutil.which("xorriso")
    if not tool: raise ProvisionError("Install genisoimage to build the Windows config drive.")
    iso = os.path.join(vmdir, "seed.iso")
    run([tool] + (["-as", "mkisofs"] if tool.endswith("xorriso") else []) + ["-output", iso, "-volid", "config-2", "-joliet", "-rock", root])

def wait_rdp(port, timeout=1200):
    """QEMU accepts the TCP connection before Windows listens, so send an RDP negotiation request and wait for a real answer."""
    if cfg.dry: return
    t0 = time.time(); req = bytes.fromhex("030000130ee000000000000100080003000000")
    while time.time() - t0 < timeout:
        try:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=5) as s:
                s.settimeout(5); s.sendall(req)
                if s.recv(4)[:2] == b"\x03\x00": return
        except OSError: pass
        pg(f"Windows is starting… {int(time.time() - t0)}s", min(88, 62 + (time.time() - t0) / timeout * 60))
        time.sleep(5)
    raise ProvisionError("Windows booted but Remote Desktop never answered. Check the image has cloudbase-init and RDP enabled.")

def _make_seed(vmdir, name, password):
    if is_win(name): return _make_win_seed(vmdir, name, password)
    ud, md, iso = [os.path.join(vmdir, x) for x in ("user-data", "meta-data", "seed.iso")]
    open(ud, "w").write(_userdata(name, password)); open(md, "w").write(f"instance-id: {name}\nlocal-hostname: {name}\n")
    if shutil.which("cloud-localds"): run(["cloud-localds", iso, ud, md])
    else:
        tool = shutil.which("genisoimage") or shutil.which("xorriso")
        if not tool: raise ProvisionError("Install cloud-image-utils (cloud-localds).")
        cmd = [tool] + (["-as", "mkisofs"] if tool.endswith("xorriso") else []) + ["-output", iso, "-volid", "cidata", "-joliet", "-rock", ud, md]
        run(cmd)

def create_vm_qemu(name, password, port):
    vmdir = os.path.join(cfg.data_dir, "vms", name)
    if not cfg.dry:
        if not os.path.isfile(cfg.base_image): raise ProvisionError("Base image missing: " + cfg.base_image)
        os.makedirs(vmdir, mode=0o755, exist_ok=True)
    win = env("FN_VM_WINDOWS", "0") == "1"
    if win and not cfg.dry: open(os.path.join(vmdir, "windows"), "w").write("1")
    try:
        pg("Creating the virtual disk…", 50)
        dsz = cfg.disk_gb
        if win and not cfg.dry:
            try:
                import json as _j
                vs = int(_j.loads(run(["qemu-img", "info", "--output=json", cfg.base_image]) or "{}").get("virtual-size", 0)); dsz = max(dsz, -(-vs // 2**30))
            except Exception: pass
        run(["qemu-img", "create", "-f", "qcow2", "-F", "qcow2", "-b", cfg.base_image, os.path.join(vmdir, "disk.qcow2"), f"{dsz}G"])
        pg("Writing Windows configuration drive…" if win else "Writing cloud-init configuration…", 55)
        if cfg.dry: print("[dry-run] cloud-init seed for", name)
        else: _make_seed(vmdir, name, password)
        pg("Starting the virtual machine…", 60)
        run(_qemu_cmd(name, port), timeout=60)
        pg("Booting the operating system…", 62)
        if win:
            wait_rdp(port); pg("Remote Desktop is ready", 98)
        else:
            wait_ssh("127.0.0.1", port)
            wait_login(port, password)
        pg("Server is ready", 100)
        return {"ip": cfg.public_host or "127.0.0.1", "port": int(port), "vm_ip": "127.0.0.1"}
    except Exception as e:
        tail = ""
        try: tail = open(os.path.join(vmdir, "console.log"), "rb").read()[-300:].decode("utf-8", "replace").strip().splitlines()[-1]
        except Exception: pass
        try: destroy_vm(name, port, None)
        except Exception: pass
        if tail and isinstance(e, ProvisionError): raise ProvisionError(f"{e} Last console line: {tail[:160]}")
        raise

def create_vm(name, password, port):
    if not NAME_RE.match(name): raise ProvisionError("Bad VM name.")
    if not re.fullmatch(r"[A-Za-z0-9]{12,64}", password): raise ProvisionError("Bad password format.")
    if backend() == "qemu": return create_vm_qemu(name, password, port)
    return create_vm_libvirt(name, password, port)

def create_vm_libvirt(name, password, port):
    """Creates and boots a 4 vCPU / 8 GB / 40 GB VM. Returns dict(ip, port, vm_ip)."""
    if not NAME_RE.match(name): raise ProvisionError("Bad VM name.")
    if not re.fullmatch(r"[A-Za-z0-9]{12,64}", password): raise ProvisionError("Bad password format.")
    if not cfg.dry and not os.path.isfile(cfg.base_image): raise ProvisionError("Base image missing: " + cfg.base_image)
    vmdir = os.path.join(cfg.data_dir, "vms", name); disk = os.path.join(vmdir, "disk.qcow2")
    ud, md = os.path.join(vmdir, "user-data"), os.path.join(vmdir, "meta-data")
    if not cfg.dry: os.makedirs(vmdir, mode=0o755, exist_ok=True)
    userdata = f"""#cloud-config
hostname: {name}
ssh_pwauth: true
disable_root: false
write_files:
  - path: /etc/ssh/sshd_config.d/01-freenode.conf
    content: |
      PermitRootLogin yes
      PasswordAuthentication yes
chpasswd:
  expire: false
  users:
    - {{name: root, password: "{password}", type: text}}
runcmd:
  - [systemctl, restart, ssh]
"""
    if not cfg.dry:
        open(ud, "w").write(userdata); open(md, "w").write(f"instance-id: {name}\nlocal-hostname: {name}\n")
    try:
        run(["qemu-img", "create", "-f", "qcow2", "-F", "qcow2", "-b", cfg.base_image, disk, f"{cfg.disk_gb}G"])
        net = cfg.network + ",model=virtio"
        run(["virt-install", "--connect", cfg.uri, "--name", name, "--memory", str(cfg.ram_mb), "--vcpus", str(cfg.vcpus),
             "--virt-type", cfg.virt_type, "--cpu", "host-passthrough" if cfg.virt_type == "kvm" else "max", "--disk", f"path={disk},format=qcow2,bus=virtio", "--import",
             "--os-variant", cfg.os_variant, "--network", net, "--graphics", "none", "--noautoconsole",
             "--autostart", "--cloud-init", f"user-data={ud},meta-data={md}"], timeout=180)
        vm_ip = find_ip(name); wait_ssh(vm_ip)
        if nat_mode():
            if not cfg.public_host: raise ProvisionError("FN_PUBLIC_HOST is not set.")
            if cfg.forward_mode == "proxy":
                if not cfg.dry: forwarder.start(port, vm_ip, 22, cfg.forward_bind)
            else:
                run(["sudo", "-n", cfg.fwd_helper, "add", str(port), vm_ip], timeout=20)
            return {"ip": cfg.public_host, "port": port, "vm_ip": vm_ip}
        return {"ip": vm_ip, "port": 22, "vm_ip": vm_ip}
    except Exception:
        try: destroy_vm(name, None, None)
        except Exception: pass
        raise

def destroy_vm(name, port, vm_ip):
    if not NAME_RE.match(name or ""): return
    if backend() == "qemu":
        pid = _pid(name)
        if pid and not cfg.dry:
            try:
                os.kill(pid, signal.SIGTERM)
                for _ in range(20):
                    time.sleep(0.5)
                    if not _pid(name): break
                else: os.kill(pid, signal.SIGKILL)
            except ProcessLookupError: pass
        if not cfg.dry: shutil.rmtree(os.path.join(cfg.data_dir, "vms", name), ignore_errors=True)
        return
    if port and nat_mode() and cfg.forward_mode == "proxy": forwarder.stop(port)
    elif port and vm_ip and nat_mode():
        try: run(["sudo", "-n", cfg.fwd_helper, "del", str(int(port)), vm_ip], timeout=20, check=False)
        except Exception: pass
    virsh("destroy", name, check=False)
    virsh("undefine", name, "--remove-all-storage", check=False)
    if not cfg.dry: shutil.rmtree(os.path.join(cfg.data_dir, "vms", name), ignore_errors=True)
