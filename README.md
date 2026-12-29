# BlazeNodes VPS panel

## One-command install (Debian / Ubuntu, run as root)

    curl -fsSL https://raw.githubusercontent.com/asf859183-wq/BlazeNodes-V24/main/install-panel.sh | sudo bash

The installer:
- installs the panel and runs it in the background on port 8000 (systemd service, starts on boot);
- installs Cloudflare `cloudflared` and runs the tunnel over HTTP/2 in the background;
- asks for your Cloudflare tunnel token so the panel is served on your own domain (press Enter for a free temporary trycloudflare.com address, or type `no` to skip the tunnel);
- optionally sets up QEMU so this machine can host servers too (nodes work either way);
- saves the public URL into the panel settings and installs the `blazenodes` helper command.

Skip the questions with variables, for example:

    TUNNEL_TOKEN=eyJ... PANEL_HOSTNAME=panel.example.com INSTALL_QEMU=0 sudo -E bash install-panel.sh

For a permanent domain, create a tunnel in Cloudflare Zero Trust, add a public hostname with Service HTTP and URL `localhost:8000`, and give the installer the tunnel token.

Manage it with `blazenodes status | logs | restart | stop | url | update`.

## First steps
1. Open `/admin.html` and create the administrator.
2. Admin > Settings: company name, logo, free-plan specs, default server slots per user, and local host capacity.
3. Admin > Users > Slots: change how many servers each user can create.
4. Add capacity: Admin > Nodes (more VPSes; download the zip, run `./setup.sh` then `./start.sh`) or Admin > Panels (link another panel; its capacity joins the pool and shows up as a location).

Users sign in at `auth.html`, create servers at `create.html`, and manage them in `dashboard.html`.

## Manual run
    chmod +x freenode && ./freenode setup && ./freenode      # real VMs (./freenode demo = fake VMs for testing)

## UI
Premium black-and-gold interface with animated landing page, live provisioning console (stage pipeline, timer, streaming log) and a live activity feed on the dashboard. `./freenode demo` simulates a ~15 second deployment so you can watch it.

## Windows servers (bring your own image)
Windows Server 2025 / 2022 / 2019 appear in the OS list. Microsoft's licence means no image is bundled or downloaded for you:
1. Build or obtain a Windows qcow2 that has **cloudbase-init** and the **VirtIO drivers** installed and Remote Desktop enabled (Cloudbase Solutions publishes an evaluation image; Microsoft's Evaluation Center ISOs can be prepared the same way).
2. Copy it to `data/images/windows2022.qcow2` (or `windows2025.qcow2`, `windows2019.qcow2`) on the panel host. It must be larger than 1 GB.
3. Create a Windows server from the create page. The panel passes the Administrator password to cloudbase-init through a config drive, forwards Remote Desktop (3389) and shows the address, with a Download .rdp button.

Windows runs on the **main host only** (KVM). It is not offered on nodes or linked panels. Use at least 2 vCPU and 4 GB RAM for a comfortable desktop.

Logos are loaded from the Simple Icons CDN in brand colours (Windows is bundled); a letter badge is shown if the CDN is unreachable.
