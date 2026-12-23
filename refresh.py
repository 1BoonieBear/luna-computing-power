#!/usr/bin/env python3
"""每 30 分钟运行一次：实测本机数据并写入 index.html 的快照 JSON。"""
import hashlib, json, os, re, shutil, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, "index.html")

def sh(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ""

def cpu_features():
    try:
        txt = open("/proc/cpuinfo").read()
        return txt
    except Exception:
        return ""

def bench_cpu():
    buf = os.urandom(1024 * 1024)
    h = hashlib.sha256()
    t = time.perf_counter()
    for _ in range(20):
        h.update(buf)
    dt = max(time.perf_counter() - t, 1e-6)
    return dt, (20 / 1024) / dt

def bench_disk():
    path = "/tmp/.luna_ddtest"
    buf = b"\0" * (1024 * 1024)
    t = time.perf_counter()
    with open(path, "wb") as f:
        for _ in range(64):
            f.write(buf)
        f.flush()
        os.fsync(f.fileno())
    dt = max(time.perf_counter() - t, 1e-6)
    os.remove(path)
    return dt, (64 / 1024) / dt

def net_time(url):
    out = sh(["curl", "-s", "-o", "/dev/null", "-w", "%{time_total}", "--max-time", "15", url], timeout=20)
    try:
        return "%.2f s" % float(out)
    except Exception:
        return "超时"

def collect():
    mem = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":", 1)
        mem[k] = int(v.strip().split()[0])  # kB
    du = shutil.disk_usage("/")
    total_gb = du.total / 2**30
    used_gb = du.used / 2**30
    free_gb = du.free / 2**30
    swap_total_gb = mem.get("SwapTotal", 0) / 1048576
    swap_used_gb = (mem.get("SwapTotal", 0) - mem.get("SwapFree", 0)) / 1048576
    mem_total_gb = mem["MemTotal"] / 1e6
    mem_avail_gb = mem.get("MemAvailable", 0) / 1e6

    cpu_dt, cpu_tp = bench_cpu()
    disk_dt, disk_tp = bench_disk()

    node = sh(["node", "-v"]) or "v?"
    m = re.match(r"v(\d+)\.(\d+)", node)
    node_short = "v%s.%s" % (m.group(1), m.group(2)) if m else node
    py = sh(["python3", "-c", "import platform;print(platform.python_version())"]) or "?"
    py_short = ".".join(py.split(".")[:2])
    pnpm = sh(["pnpm", "-v"]) or "?"

    boot = time.clock_gettime(time.CLOCK_BOOTTIME)
    h, mnt = divmod(int(boot // 60), 60)
    load = os.getloadavg()[0]
    feat = cpu_features()
    arch = "aarch64"
    if "sve2" in feat and "sme" in feat:
        arch += " · SVE2/SME"
    elif "sve2" in feat:
        arch += " · SVE2"

    now = time.strftime("%Y-%m-%d %H:%M")
    snap = {
        "snap": now,
        "cores": os.cpu_count(),
        "arch_note": arch,
        "mem_total": "%.1f GB" % mem_total_gb,
        "mem_avail": "%.1f GB" % mem_avail_gb,
        "disk_total": "%d GB" % round(total_gb),
        "disk_free": "%d GB" % round(free_gb),
        "cpu_bench": "%.3f s" % cpu_dt,
        "cpu_throughput": "%.1f GB/s" % cpu_tp,
        "disk_bench": "%.1f GB/s" % disk_tp,
        "net_github": net_time("https://api.github.com"),
        "net_bing": net_time("https://www.bing.com"),
        "node": node_short,
        "python": py_short,
        "pnpm": pnpm,
        "uptime": "%dh %dm" % (h, mnt),
        "load": "%.2f" % load,
        "load_state": "空闲" if load < 1 else "繁忙",
        "swap_used": "%.1f GB" % swap_used_gb,
        "mem_desc": "%d GB 机身存储已用 %d GB，剩 %d GB；%.0f GB Swap 已用 %.1f GB，内存可用 %.1f GB，跑大任务前先清内存。"
                    % (round(total_gb), round(used_gb), round(free_gb), swap_total_gb, swap_used_gb, mem_avail_gb),
    }
    return snap

def write(snap):
    s = open(HTML, encoding="utf-8").read()
    pat = re.compile(r'(<script id="snap" type="application/json">)(.*?)(</script>)', re.S)
    assert pat.search(s), "snap script block not found"
    payload = json.dumps(snap, ensure_ascii=False).replace("</", "<\\/")
    s = pat.sub(lambda m: m.group(1) + payload + m.group(3), s, count=1)
    open(HTML, "w", encoding="utf-8").write(s)

if __name__ == "__main__":
    snap = collect()
    write(snap)
    print(json.dumps(snap, ensure_ascii=False, indent=2))
    print("updated:", HTML, "at", time.strftime("%Y-%m-%d %H:%M:%S"))
