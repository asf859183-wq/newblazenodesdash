"""Operating-system catalog shared by the panel and node agents."""
import os, threading, urllib.request, shutil
def _o(i, n, slug, color, kvm=None, lxc=None, fam="Other", desc="", pop=False, win=False): return {"id": i, "name": n, "slug": slug, "color": color, "kvm": kvm, "lxc": lxc, "family": fam, "desc": desc, "popular": pop, "win": win, "local": win}
_CI = "https://cloud-images.ubuntu.com"
CATALOG = [
 _o("ubuntu26", "Ubuntu 26.04 LTS", "ubuntu", "E95420", _CI + "/resolute/current/resolute-server-cloudimg-amd64.img", "images:ubuntu/26.04", "Ubuntu", "Newest LTS. Latest kernel, toolchain and security defaults.", True),
 _o("ubuntu24", "Ubuntu 24.04 LTS", "ubuntu", "E95420", _CI + "/noble/current/noble-server-cloudimg-amd64.img", "images:ubuntu/24.04", "Ubuntu", "Proven LTS with five years of updates.", True),
 _o("ubuntu22", "Ubuntu 22.04 LTS", "ubuntu", "E95420", _CI + "/jammy/current/jammy-server-cloudimg-amd64.img", "images:ubuntu/22.04", "Ubuntu", "Stable LTS with the widest software support.", True),
 _o("ubuntu20", "Ubuntu 20.04 LTS", "ubuntu", "E95420", _CI + "/focal/current/focal-server-cloudimg-amd64.img", None, "Ubuntu", "Legacy LTS for older workloads (KVM only)."),
 _o("debian13", "Debian 13 (Trixie)", "debian", "A81D33", "https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2", "images:debian/13", "Debian", "Current stable Debian. Calm, clean and dependable.", True),
 _o("debian12", "Debian 12 (Bookworm)", "debian", "A81D33", "https://cloud.debian.org/images/cloud/bookworm/latest/debian-12-genericcloud-amd64.qcow2", "images:debian/12", "Debian", "Rock-solid and minimal. A great default."),
 _o("rocky10", "Rocky Linux 10", "rockylinux", "10B981", "https://dl.rockylinux.org/pub/rocky/10/images/x86_64/Rocky-10-GenericCloud-Base.latest.x86_64.qcow2", "images:rockylinux/10", "RHEL family", "Newest enterprise-grade, RHEL compatible.", True),
 _o("rocky9", "Rocky Linux 9", "rockylinux", "10B981", "https://dl.rockylinux.org/pub/rocky/9/images/x86_64/Rocky-9-GenericCloud.latest.x86_64.qcow2", "images:rockylinux/9", "RHEL family", "Enterprise-grade, RHEL 9 compatible."),
 _o("rocky8", "Rocky Linux 8", "rockylinux", "10B981", "https://dl.rockylinux.org/pub/rocky/8/images/x86_64/Rocky-8-GenericCloud.latest.x86_64.qcow2", "images:rockylinux/8", "RHEL family", "Long-term RHEL 8 compatible."),
 _o("alma10", "AlmaLinux 10", "almalinux", "0F4266", "https://repo.almalinux.org/almalinux/10/cloud/x86_64/images/AlmaLinux-10-GenericCloud-latest.x86_64.qcow2", "images:almalinux/10", "RHEL family", "Community-driven RHEL 10 rebuild."),
 _o("alma9", "AlmaLinux 9", "almalinux", "0F4266", "https://repo.almalinux.org/almalinux/9/cloud/x86_64/images/AlmaLinux-9-GenericCloud-latest.x86_64.qcow2", "images:almalinux/9", "RHEL family", "Community RHEL 9 rebuild."),
 _o("alma8", "AlmaLinux 8", "almalinux", "0F4266", "https://repo.almalinux.org/almalinux/8/cloud/x86_64/images/AlmaLinux-8-GenericCloud-latest.x86_64.qcow2", "images:almalinux/8", "RHEL family", "Community RHEL 8 rebuild."),
 _o("centos10", "CentOS Stream 10", "centos", "262577", "https://cloud.centos.org/centos/10-stream/x86_64/images/CentOS-Stream-GenericCloud-10-latest.x86_64.qcow2", "images:centos/10-Stream", "RHEL family", "Upstream of the next RHEL minor release."),
 _o("centos9", "CentOS Stream 9", "centos", "262577", "https://cloud.centos.org/centos/9-stream/x86_64/images/CentOS-Stream-GenericCloud-9-latest.x86_64.qcow2", "images:centos/9-Stream", "RHEL family", "Rolling preview of RHEL 9."),
 _o("fedora", "Fedora 44", "fedora", "51A2DA", None, "images:fedora/44", "RHEL family", "Cutting-edge packages from Red Hat (LXC only)."),
 _o("oracle9", "Oracle Linux 9", "oracle", "F80000", None, "images:oracle/9", "RHEL family", "Oracle-supported RHEL compatible distro (LXC only)."),
 _o("amazon2023", "Amazon Linux 2023", "amazonaws", "FF9900", None, "images:amazonlinux/2023", "RHEL family", "Fedora-based distro tuned for the cloud (LXC only)."),
 _o("opensuse", "openSUSE Leap 15.6", "opensuse", "73BA25", "https://download.opensuse.org/distribution/leap/15.6/appliances/openSUSE-Leap-15.6-Minimal-VM.x86_64-Cloud.qcow2", "images:opensuse/15.6", "SUSE", "Stable SUSE with YaST and zypper."),
 _o("arch", "Arch Linux", "archlinux", "1793D1", "https://geo.mirror.pkgbuild.com/images/latest/Arch-Linux-x86_64-cloudimg.qcow2", "images:archlinux", "Rolling", "Rolling release for power users."),
 _o("alpine", "Alpine Linux 3.24", "alpinelinux", "0D597F", None, "images:alpine/3.24", "Lightweight", "Tiny footprint, ideal for containers and tools (LXC only)."),
 _o("kali", "Kali Linux", "kalilinux", "557C94", None, "images:kali", "Security", "Security and penetration testing toolkit (LXC only)."),
_o("windows2025", "Windows Server 2025", "windows", "0078D4", "file:windows2025", None, "Windows", "Latest Windows Server with Remote Desktop. Needs your own licensed image (KVM, main host only).", True, True),
 _o("windows2022", "Windows Server 2022", "windows", "0078D4", "file:windows2022", None, "Windows", "Stable Windows Server with Remote Desktop. Needs your own licensed image (KVM, main host only).", False, True),
 _o("windows2019", "Windows Server 2019", "windows", "0078D4", "file:windows2019", None, "Windows", "Windows Server 2019 with Remote Desktop. Needs your own licensed image (KVM, main host only).", False, True),
 _o("mint", "Linux Mint 22", "linuxmint", "87CF3E", None, "images:mint/wilma", "Debian family", "Friendly Ubuntu-based distribution (LXC only)."),
 _o("devuan", "Devuan 6 (Excalibur)", "devuan", "C2C2C2", None, "images:devuan/excalibur", "Debian family", "Debian without systemd (LXC only)."),
 _o("nixos", "NixOS 25.05", "nixos", "5277C3", None, "images:nixos/25.05", "Rolling", "Declarative, reproducible Linux (LXC only)."),
]
BY_ID = {o["id"]: o for o in CATALOG}
def get(i): return BY_ID.get(i or "")
def supports(i, kind): o = get(i); return bool(o and o.get(kind))
def public(): return [{"id": o["id"], "name": o["name"], "slug": o["slug"], "color": o["color"], "kvm": bool(o["kvm"]), "lxc": bool(o["lxc"]), "win": o["win"], "local": o["local"], "family": o["family"], "desc": o["desc"], "popular": o["popular"]} for o in CATALOG]
_LOCKS, _GL = {}, threading.Lock()
import time
class Prog:
    def __init__(s): s.pct, s.steps = 0, []
    def add(s, msg, pct=None):
        e = {"t": int(time.time()), "m": msg}
        if s.steps and msg.startswith("Downloading") and s.steps[-1]["m"].startswith("Downloading"): s.steps[-1] = e
        else: s.steps = (s.steps + [e])[-30:]
        if pct is not None: s.pct = max(s.pct, min(100, int(pct)))
    def dump(s): return {"pct": s.pct, "steps": s.steps[-25:]}
def ensure_image(i, folder, legacy=None, progress=None):
    """Download the KVM cloud image for OS `i` on first use. Returns the local path."""
    o = get(i)
    if not o or not o["kvm"]: raise RuntimeError("That OS is not available for KVM.")
    if str(o["kvm"]).startswith("file:"):
        os.makedirs(folder, exist_ok=True); path = os.path.join(folder, i + ".qcow2")
        if os.path.isfile(path) and os.path.getsize(path) > 1_000_000_000: return path
        raise RuntimeError(f"{o['name']} is not installed on this host. Put a cloudbase-init + VirtIO ready qcow2 image at {path} (Microsoft licence required).")
    os.makedirs(folder, exist_ok=True); path = os.path.join(folder, i + ".qcow2")
    if i == "ubuntu22" and legacy and os.path.isfile(legacy) and not os.path.isfile(path): return legacy
    with _GL: lk = _LOCKS.setdefault(i, threading.Lock())
    with lk:
        if os.path.isfile(path) and os.path.getsize(path) > 50_000_000: return path
        tmp = path + ".part"
        req = urllib.request.Request(o["kvm"], headers={"User-Agent": "BlazeNodes/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0); done = 0; last = -1
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b); done += len(b)
                if progress and (done >> 20) != last and (done >> 20) % 8 == 0: last = done >> 20; progress(done, total)
        if os.path.getsize(tmp) < 50_000_000: os.remove(tmp); raise RuntimeError("Image download looks incomplete.")
        os.replace(tmp, path); return path
