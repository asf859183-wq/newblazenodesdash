"""BlazeNodes panel federation: link panels together so their CPU, RAM and disk form one pool.

Each panel has a secret *link key*. To connect panel B to panel A, paste A's URL + A's link key into B (and, optionally, B links back to A
automatically). A linked panel shares its real capacity (host + nodes) and can host servers for the other panel."""
import hmac, json, os, re, secrets, shutil, threading, time, urllib.error, urllib.request

UA = "BlazeNodes-Peer/1.0"
STALE = 120
SYS_EMAIL = "peer-system@internal"
ROOT = os.path.dirname(os.path.abspath(__file__))

def init(S, c):
    import ext
    c.executescript("""CREATE TABLE IF NOT EXISTS peers(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL DEFAULT '', url TEXT NOT NULL UNIQUE,
      key TEXT NOT NULL, last_seen INTEGER NOT NULL DEFAULT 0, info TEXT NOT NULL DEFAULT '{}', error TEXT NOT NULL DEFAULT '', created_at INTEGER NOT NULL);""")
    have = {r["name"] for r in c.execute("PRAGMA table_info(machines)")}
    if "peer_id" not in have: c.execute("ALTER TABLE machines ADD COLUMN peer_id INTEGER")
    for k in ("peer_key", "panel_id"):
        if not c.execute("SELECT 1 FROM settings WHERE key=?", (k,)).fetchone(): ext.put(c, k, secrets.token_urlsafe(32 if k == "peer_key" else 9))

# ---------- real capacity ----------
def host_stats():
    mem = {}
    try:
        for l in open("/proc/meminfo"):
            k, v = l.split(":"); mem[k] = int(v.split()[0]) // 1024
    except Exception: pass
    path = next((p for p in (os.environ.get("FN_DATA_DIR", ""), "/var/lib/freenode", ROOT) if p and os.path.isdir(p)), ROOT)
    try: du = shutil.disk_usage(path); dt, dused = du.total / 2**30, du.used / 2**30
    except Exception: dt = dused = 0
    return {"cpus": os.cpu_count() or 0, "memTotalMb": mem.get("MemTotal", 0), "memUsedMb": mem.get("MemTotal", 0) - mem.get("MemAvailable", 0),
            "diskTotalGb": round(dt, 1), "diskUsedGb": round(dused, 1)}

def local_pool(S, c):
    import ext
    t = {"cpus": 0, "ramMb": 0, "ramUsedMb": 0, "diskGb": 0.0, "diskUsedGb": 0.0, "hosts": 0, "nodes": 0}
    def add(st):
        t["cpus"] += int(st.get("cpus") or 0); t["ramMb"] += int(st.get("memTotalMb") or 0); t["ramUsedMb"] += int(st.get("memUsedMb") or 0)
        t["diskGb"] += float(st.get("diskTotalGb") or 0); t["diskUsedGb"] += float(st.get("diskUsedGb") or 0)
    if S.P.cfg.dry or S.P.host_ready(): add(host_stats()); t["hosts"] += 1
    for n in c.execute("SELECT * FROM nodes").fetchall():
        if ext.online(n):
            try: add(json.loads(n["stats"] or "{}")); t["nodes"] += 1
            except Exception: pass
    sp = ext.specs(c)
    r = c.execute("""SELECT COUNT(*) n, COALESCE(SUM(COALESCE(plan_vcpus,?)),0) v, COALESCE(SUM(COALESCE(plan_ram,?)),0) m, COALESCE(SUM(COALESCE(plan_disk,?)),0) d
                     FROM machines WHERE kind IN ('kvm','node') AND status IN ('ready','provisioning')""", (sp["vcpus"], sp["ram_mb"], sp["disk_gb"])).fetchone()
    t.update({"servers": r["n"], "allocCpus": r["v"], "allocRamMb": r["m"], "allocDiskGb": r["d"]})
    t["diskGb"], t["diskUsedGb"] = round(t["diskGb"], 1), round(t["diskUsedGb"], 1)
    return t

def local_kinds(S, c):
    """{'kvm': {'free': n|None}, ...} for what THIS panel can host right now (own host + own nodes only)."""
    import ext
    out = {}
    def add(kind, free):
        if kind in out:
            a = out[kind]["free"]; out[kind]["free"] = None if a is None or free is None else a + free
        else: out[kind] = {"free": free}
    for n in c.execute("SELECT * FROM nodes ORDER BY id").fetchall():
        if not ext.online(n): continue
        cnt = c.execute("SELECT COUNT(*) FROM machines WHERE node_id=?", (n["id"],)).fetchone()[0]
        if n["max_vms"] and cnt >= n["max_vms"]: continue
        add(n["kind"], (n["max_vms"] - cnt) if n["max_vms"] else None)
    kc = S.kvm_count(c)
    if (S.P.cfg.dry or S.P.host_ready()) and kc < S.P.cfg.max_vms: add("kvm", S.P.cfg.max_vms - kc)
    return out

def local_slots(S, c):
    """How many servers this panel can host in total (own host + own nodes) and how many it hosts now. max=None means unlimited."""
    import ext
    used = c.execute("SELECT COUNT(*) FROM machines WHERE kind IN ('kvm','node') AND status IN ('ready','provisioning')").fetchone()[0]
    mx, unlimited = 0, False
    if S.P.cfg.dry or S.P.host_ready(): mx += S.P.cfg.max_vms
    for n in c.execute("SELECT * FROM nodes").fetchall():
        if not ext.online(n): continue
        if n["max_vms"]: mx += n["max_vms"]
        else: unlimited = True
    return {"used": used, "max": None if unlimited else mx}

def info_payload(S, c):
    import ext
    return {"v": 1, "panelId": ext.setting(c, "panel_id"), "name": ext.setting(c, "company"), "pool": local_pool(S, c), "kinds": local_kinds(S, c), "slots": local_slots(S, c)}

# ---------- outbound calls ----------
def call(peer, method, path, payload=None, timeout=15):
    req = urllib.request.Request(peer["url"].rstrip("/") + path, method=method, data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Authorization": "Bearer " + peer["key"], "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read()).get("error", "")
        except Exception: msg = ""
        raise RuntimeError(msg or f"Panel returned HTTP {e.code}")
    except Exception as e: raise RuntimeError(f"Panel unreachable: {e}")

def peer_row(c, pid): return c.execute("SELECT * FROM peers WHERE id=?", (pid,)).fetchone()
def peer_name(c, pid):
    r = peer_row(c, pid) if pid else None
    if not r: return None
    info = json.loads(r["info"] or "{}")
    return r["name"] or info.get("name") or r["url"]
def is_online(p): return time.time() - p["last_seen"] < STALE

def refresh(S, c, p):
    try:
        info = call(p, "GET", "/api/peer/info", timeout=10)
        c.execute("UPDATE peers SET last_seen=?, info=?, error='' WHERE id=?", (int(time.time()), json.dumps(info)[:6000], p["id"]))
    except Exception as e:
        c.execute("UPDATE peers SET error=? WHERE id=?", (str(e)[:200], p["id"]))

def sync_loop(S):
    while True:
        time.sleep(30)
        try:
            c = S.db()
            try:
                for p in c.execute("SELECT * FROM peers").fetchall(): refresh(S, c, p)
            finally: c.close()
        except Exception as e: print("peer sync error", e)

def start_sync(S): threading.Thread(target=sync_loop, args=(S,), daemon=True).start()

# ---------- aggregation ----------
KEYS = ("cpus", "ramMb", "ramUsedMb", "diskGb", "diskUsedGb", "servers", "nodes", "hosts", "allocCpus", "allocRamMb", "allocDiskGb")
def total_pool(S, c):
    own = local_pool(S, c); tot = dict(own); plist = []
    for p in c.execute("SELECT * FROM peers ORDER BY id").fetchall():
        info = json.loads(p["info"] or "{}"); pool = info.get("pool") or {}
        on = is_online(p)
        if on:
            for k in KEYS: tot[k] = tot.get(k, 0) + (pool.get(k) or 0)
        plist.append({"id": p["id"], "name": peer_name(c, p["id"]), "online": on, "pool": pool})
    tot["diskGb"], tot["diskUsedGb"] = round(tot["diskGb"], 1), round(tot["diskUsedGb"], 1)
    tot["panels"] = 1 + sum(1 for x in plist if x["online"])
    return {"own": own, "total": tot, "peers": plist}

def pool_summary(S, c):
    t = total_pool(S, c)["total"]
    return {k: t[k] for k in ("cpus", "ramMb", "ramUsedMb", "diskGb", "diskUsedGb", "servers", "panels", "nodes")}

def peer_dto(c, p):
    info = json.loads(p["info"] or "{}")
    cnt = c.execute("SELECT COUNT(*) FROM machines WHERE peer_id=?", (p["id"],)).fetchone()[0]
    return {"id": p["id"], "name": peer_name(c, p["id"]), "url": p["url"], "online": is_online(p), "lastSeen": p["last_seen"], "error": p["error"],
            "pool": info.get("pool") or {}, "kinds": info.get("kinds") or {}, "slots": info.get("slots") or {}, "machines": cnt}

def locations(c):
    out = []
    for p in c.execute("SELECT * FROM peers ORDER BY id").fetchall():
        if not is_online(p): continue
        info = json.loads(p["info"] or "{}")
        for kind, v in (info.get("kinds") or {}).items():
            if kind in ("kvm", "lxc") and (v.get("free") is None or v.get("free") > 0):
                out.append({"id": f"p{p['id']}-{kind}", "name": peer_name(c, p["id"]), "region": "Linked panel", "kind": kind, "free": v.get("free"), "peer": True})
    return out

def trusted_origin(c, origin):
    from urllib.parse import urlparse
    try: nl = urlparse(origin).netloc
    except Exception: return False
    return any(urlparse(p["url"]).netloc == nl for p in c.execute("SELECT url FROM peers"))

# ---------- machines hosted on a linked panel ----------
def system_user(c):
    r = c.execute("SELECT id FROM users WHERE email=?", (SYS_EMAIL,)).fetchone()
    if r: return r[0]
    return c.execute("INSERT INTO users(email,pw_hash,is_admin,banned,created_at) VALUES(?,?,0,1,?)", (SYS_EMAIL, "!", int(time.time()))).lastrowid

def peer_job(S, rid, peer_id, osid, kind, sp):
    import ext
    c = S.db()
    try:
        p = peer_row(c, peer_id)
        if not p: raise RuntimeError("That panel was unlinked.")
        ext.PROG[rid] = {"pct": 3, "steps": [{"t": int(time.time()), "m": f"Requesting a server from {peer_name(c, peer_id)}…"}]}
        r = call(p, "POST", "/api/peer/create", {"os": osid, "kind": kind, "vcpus": sp["vcpus"], "ramMb": sp["ram_mb"], "diskGb": sp["disk_gb"]}, timeout=60)
        pid = r["publicId"]
        c.execute("UPDATE machines SET vm_name=?, ssh_password=? WHERE id=?", (pid, r["password"], rid))
        deadline, fails = time.time() + 2400, 0
        while time.time() < deadline:
            try:
                st = call(p, "GET", "/api/peer/machine/" + pid, timeout=15); fails = 0
            except RuntimeError:
                fails += 1
                if fails > 15: raise
                time.sleep(3); continue
            ext.PROG[rid] = st.get("prog") or ext.PROG.get(rid) or {"pct": 5, "steps": []}
            if st["status"] == "ready":
                c.execute("UPDATE machines SET status='ready', error='', power='on', ip=?, plan_vcpus=?, plan_ram=?, plan_disk=? WHERE id=?",
                          ("peer:" + (peer_name(c, peer_id) or "panel"), st.get("vcpus") or sp["vcpus"], st.get("ramMb") or sp["ram_mb"], st.get("diskGb") or sp["disk_gb"], rid))
                ext.PROG[rid] = {"pct": 100, "steps": [{"t": int(time.time()), "m": "Server is ready"}]}; return
            if st["status"] == "error": raise RuntimeError(st.get("error") or "Provisioning failed on the linked panel.")
            time.sleep(2)
        raise RuntimeError("Timed out waiting for the linked panel.")
    except Exception as e:
        print("PEER PROVISION FAILED", repr(e))
        c.execute("UPDATE machines SET status='error', error=? WHERE id=?", (str(e)[:300], rid))
    finally: c.close()

def claim(h, c, S, d, u, m):
    import ext, osimages
    E = S.ApiError
    peer_id, kind = int(m.group(1)), m.group(2)
    osid = d.get("os") if osimages.get(d.get("os")) else "ubuntu22"
    if not osimages.supports(osid, kind): raise E(400, "That operating system is not available for this server type.")
    if (osimages.get(osid) or {}).get("local"): raise E(400, "Windows servers can only be created on the main host.")
    sp = ext.specs(c)
    c.execute("BEGIN IMMEDIATE")
    try:
        have = c.execute("SELECT COUNT(*) FROM machines WHERE owner_id=?", (u["id"],)).fetchone()[0]
        lim = u["vps_limit"] or S.get_limit(c)
        if have >= lim: raise E(403, f"Limit reached: {lim} server{'s' if lim > 1 else ''} per account.")
        if S.get_setting(c, "auto_provision") != "1": raise E(409, "Server creation is turned off right now.")
        p = peer_row(c, peer_id)
        if not p or not is_online(p): raise E(409, "That linked panel is offline. Choose another location.")
        name = "fn-" + secrets.token_hex(4); pw = secrets.token_urlsafe(24).replace("-", "").replace("_", "")[:20]; now = int(time.time())
        rid = c.execute("""INSERT INTO machines(name,region,ip,ssh_user,ssh_password,owner_id,claimed_at,created_at,kind,vm_name,status,ssh_port,virt,public_id,plan_vcpus,plan_ram,plan_disk,os,peer_id)
            VALUES(?,?,?,?,?,?,?,?,'peer',?,'provisioning',0,?,?,?,?,?,?,?)""",
            (name, "Linked panel", "pending", "root", pw, u["id"], now, now, name, kind, ext.new_public_id(c), sp["vcpus"], sp["ram_mb"], sp["disk_gb"], osid, peer_id)).lastrowid
        row = c.execute("SELECT * FROM machines WHERE id=?", (rid,)).fetchone(); c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK"); raise
    threading.Thread(target=peer_job, args=(S, rid, peer_id, osid, kind, sp), daemon=True).start()
    return h.send_json(200, {"machine": ext.dto(S, c, row, True, ext.node_names(c))})

def power(S, c, r, act):
    p = peer_row(c, r["peer_id"])
    if not p: raise RuntimeError("The linked panel was removed.")
    call(p, "POST", f"/api/peer/machine/{r['vm_name']}/power", {"action": act}, timeout=30)
    end = time.time() + 400
    while time.time() < end:
        time.sleep(2)
        try: st = call(p, "GET", "/api/peer/machine/" + r["vm_name"], timeout=15)
        except RuntimeError: continue
        if st.get("power") in ("on", "off"): return

def destroy(S, c, r):
    p = peer_row(c, r["peer_id"]) if r["peer_id"] else None
    if p and r["vm_name"]:
        try: call(p, "DELETE", "/api/peer/machine/" + r["vm_name"], timeout=60)
        except Exception as e: print("peer destroy failed (row removed anyway):", e)

def terminal_info(c, r, info):
    p = peer_row(c, r["peer_id"])
    if not p or not is_online(p): return None
    res = call(p, "POST", "/api/terminal/auth", {"id": r["vm_name"], "password": r["ssh_password"]}, timeout=20)
    ws = res["ws"]
    if not res.get("direct"): ws = re.sub(r"^http", "ws", p["url"].rstrip("/")) + ws
    return {**info, "ws": ws, "direct": True}

# ---------- routes ----------
def authed(h, c, S):
    import ext
    tok = (h.headers.get("Authorization") or "")[7:]
    if not tok or not hmac.compare_digest(tok.encode(), ext.setting(c, "peer_key").encode()):
        S.throttle("peerauth:" + h.client_address[0], 20, 300); raise S.ApiError(401, "Invalid panel link key.")

def our_url(h, c):
    import ext
    u = ext.setting(c, "panel_url").strip().rstrip("/")
    if u: return u
    proto = h.headers.get("X-Forwarded-Proto") or ("https" if os.environ.get("SECURE_COOKIE") == "1" else "http")
    return f"{proto}://{h.headers.get('Host')}"

def handle(h, method, path, c, S):
    import ext
    E = S.ApiError
    if path == "/api/claim" and method == "POST":
        d = h.body(); h.body = lambda: d
        m = re.fullmatch(r"p(\d+)-(kvm|lxc)", str(d.get("nodeId", "")))
        if not m: return False
        return claim(h, c, S, d, h.require_user(c), m) or True

    if path == "/api/peer/info" and method == "GET":
        authed(h, c, S); return h.send_json(200, info_payload(S, c)) or True

    if path == "/api/peer/link" and method == "POST":
        authed(h, c, S); d = h.body()
        url = str(d.get("url", "")).strip().rstrip("/"); key = str(d.get("key", "")).strip()
        if not re.fullmatch(r"https?://[^\s]+", url) or not key: raise E(400, "A URL and link key are required.")
        try: info = call({"url": url, "key": key}, "GET", "/api/peer/info", timeout=10)
        except RuntimeError as e: raise E(400, "Could not reach your panel to confirm the link: " + str(e))
        if info.get("panelId") == ext.setting(c, "panel_id"): raise E(400, "A panel cannot link to itself.")
        c.execute("""INSERT INTO peers(name,url,key,last_seen,info,created_at) VALUES(?,?,?,?,?,?)
                     ON CONFLICT(url) DO UPDATE SET key=excluded.key, last_seen=excluded.last_seen, info=excluded.info, error=''""",
                  (str(d.get("name", ""))[:40], url, key, int(time.time()), json.dumps(info)[:6000], int(time.time())))
        return h.send_json(200, {"ok": True, "info": info_payload(S, c)}) or True

    sysid = None
    if path.startswith("/api/peer/"):
        authed(h, c, S)
        if path == "/api/peer/create" and method == "POST":
            d = h.body(); kind = d.get("kind"); osid = d.get("os")
            import osimages
            if kind not in ("kvm", "lxc") or not osimages.get(osid) or not osimages.supports(osid, kind): raise E(400, "Unsupported type or OS.")
            if osimages.get(osid).get("local"): raise E(400, "This OS is only available on the main host.")
            try: sp = {"vcpus": ext.num(d, "vcpus", 1, 64), "ram_mb": ext.num(d, "ramMb", 256, 524288), "disk_gb": ext.num(d, "diskGb", 1, 4000)}
            except ValueError as e: raise E(400, str(e))
            sysid = system_user(c); job = rjob = None
            c.execute("BEGIN IMMEDIATE")
            try:
                n = ext.pick_node(c, kind)
                if n: mid, rjob = ext.remote_row(S, c, sysid, n, sp=sp, os_id=osid)
                elif kind == "kvm" and (S.P.cfg.dry or S.P.host_ready()) and S.kvm_count(c) < S.P.cfg.max_vms:
                    mid, job = ext.local_row(S, c, sysid, os_id=osid)
                    c.execute("UPDATE machines SET plan_vcpus=?, plan_ram=?, plan_disk=? WHERE id=?", (sp["vcpus"], sp["ram_mb"], sp["disk_gb"], mid))
                else: raise E(409, f"No {kind.upper()} capacity available on this panel.")
                row = c.execute("SELECT * FROM machines WHERE id=?", (mid,)).fetchone(); c.execute("COMMIT")
            except Exception:
                c.execute("ROLLBACK"); raise
            if job: S.start_job(mid, *job)
            if rjob: ext.start_remote(S, rjob)
            return h.send_json(200, {"publicId": row["public_id"], "password": row["ssh_password"]}) or True
        mm = re.fullmatch(r"/api/peer/machine/(BN-[A-F0-9]+)(/power)?", path)
        if mm:
            sysid = system_user(c)
            r = c.execute("SELECT * FROM machines WHERE public_id=? AND owner_id=?", (mm.group(1), sysid)).fetchone()
            if not r: raise E(404, "Machine not found.")
            if method == "GET" and not mm.group(2):
                d = ext.dto(S, c, r, False, ext.node_names(c))
                return h.send_json(200, {"status": r["status"], "error": r["error"], "power": d["power"], "prog": d["prog"], "vcpus": d["vcpus"], "ramMb": d["ramMb"], "diskGb": d["diskGb"]}) or True
            if method == "POST" and mm.group(2):
                act = h.body().get("action")
                if act not in ("start", "stop", "restart") or r["status"] != "ready": raise E(400, "Power action not possible.")
                c.execute("UPDATE machines SET power=? WHERE id=?", ("stopping" if act == "stop" else "starting", r["id"]))
                threading.Thread(target=ext.power_job, args=(S, r["id"], act), daemon=True).start()
                return h.send_json(200, {"ok": True}) or True
            if method == "DELETE":
                if r["status"] == "provisioning": raise E(409, "Still provisioning.")
                S.destroy_row(c, r); return h.send_json(200, {"ok": True}) or True
        raise E(404, "Not found.")

    if path.startswith("/api/admin/peer"):
        me = h.require_admin(c)
        if path == "/api/admin/peers" and method == "GET":
            return h.send_json(200, {"peers": [peer_dto(c, p) for p in c.execute("SELECT * FROM peers ORDER BY id")], "linkKey": ext.setting(c, "peer_key"),
                                     "panelUrl": our_url(h, c), "pool": total_pool(S, c)}) or True
        if path == "/api/admin/peers" and method == "POST":
            d = h.body(); url = str(d.get("url", "")).strip().rstrip("/"); key = str(d.get("key", "")).strip()
            if not re.fullmatch(r"https?://[^\s]+", url): raise E(400, "Panel URL must start with http:// or https://")
            if not key: raise E(400, "Paste the other panel's link key.")
            mine = our_url(h, c)
            if url == mine: raise E(400, "That is this panel's own address.")
            try: info = call({"url": url, "key": key}, "GET", "/api/peer/info", timeout=12)
            except RuntimeError as e: raise E(400, str(e))
            if info.get("panelId") == ext.setting(c, "panel_id"): raise E(400, "A panel cannot link to itself.")
            c.execute("""INSERT INTO peers(name,url,key,last_seen,info,created_at) VALUES(?,?,?,?,?,?)
                         ON CONFLICT(url) DO UPDATE SET key=excluded.key, name=excluded.name, last_seen=excluded.last_seen, info=excluded.info, error=''""",
                      (str(d.get("name", "")).strip()[:40], url, key, int(time.time()), json.dumps(info)[:6000], int(time.time())))
            note = ""
            if d.get("reciprocal", True):
                if re.search(r"localhost|127\.0\.0\.1|0\.0\.0\.0", mine): note = "Linked one way. Set a public Panel URL in Settings so the other panel can link back."
                else:
                    try: call({"url": url, "key": key}, "POST", "/api/peer/link", {"name": ext.setting(c, "company"), "url": mine, "key": ext.setting(c, "peer_key")}, timeout=15)
                    except RuntimeError as e: note = "Linked one way (could not link back: " + str(e) + ")."
            return h.send_json(200, {"ok": True, "note": note}) or True
        mm = re.fullmatch(r"/api/admin/peers/(\d+)(/sync)?", path)
        if mm:
            p = peer_row(c, int(mm.group(1)))
            if not p: raise E(404, "Panel not found.")
            if mm.group(2) and method == "POST":
                refresh(S, c, peer_row(c, p["id"])); p = peer_row(c, p["id"])
                if p["error"]: raise E(502, p["error"])
                return h.send_json(200, {"ok": True}) or True
            if method == "DELETE":
                for r in c.execute("SELECT * FROM machines WHERE peer_id=?", (p["id"],)).fetchall(): S.destroy_row(c, r)
                c.execute("DELETE FROM peers WHERE id=?", (p["id"],)); return h.send_json(200, {"ok": True}) or True
        if path == "/api/admin/peer-key" and method == "POST":
            ext.put(c, "peer_key", secrets.token_urlsafe(32)); return h.send_json(200, {"linkKey": ext.setting(c, "peer_key")}) or True
    return False
