"""Membuat assets/stats.svg dan assets/contributions.svg dari data publik GitHub.

Tanpa token dan tanpa layanan pihak ketiga: hanya membaca halaman publik
github.com/users/<user>/contributions dan halaman profil.
Jika pengambilan data gagal, file lama dibiarkan apa adanya.
"""
import datetime as dt
import os
import re
import sys
import urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ammularridzyq-coder")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
RED, ORG, YEL = "#ff3b30", "#ff8a00", "#ffd23f"
MONO = "'Consolas','Courier New',monospace"
SANS = "'Segoe UI','Arial Black',Arial,sans-serif"
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
LEVEL = ["#141a27", "#5a1a17", "#a8261c", "#ff5a1f", "#ffd23f"]

DEFS = f"""<defs>
<linearGradient id="neon" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{RED}"/><stop offset=".6" stop-color="{ORG}"/><stop offset="1" stop-color="{YEL}"/></linearGradient>
<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{ORG}" stop-opacity="0"/><stop offset=".5" stop-color="{YEL}" stop-opacity=".55"/><stop offset="1" stop-color="{ORG}" stop-opacity="0"/></linearGradient>
<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>"""


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (profile-stats)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def frame(x, y, w, h):
    c = 14
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#080b14" stroke="{RED}" stroke-opacity=".35"/>'
    for cx, cy, dx, dy in [(x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)]:
        s += f'<path d="M{cx} {cy+dy*c} V{cy} H{cx+dx*c}" fill="none" stroke="{ORG}" stroke-width="2" filter="url(#glow)"/>'
    return s


def header(title, sub):
    return (f'<text x="44" y="52" font-family="{SANS}" font-weight="800" font-size="26" fill="url(#neon)" filter="url(#glow)">{title}</text>'
            f'<text x="44" y="76" font-family="{MONO}" font-size="12.5" fill="#94a3b8">{sub}</text>')


def tgl(d):
    return f"{d.day} {BULAN[d.month-1]} {d.year}"


def parse_calendar(html):
    counts = {}
    for cid, text in re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', html):
        m = re.match(r"\s*(\d+)\s+contribution", text)
        counts[cid] = int(m.group(1)) if m else 0
    days = []
    for date, cid, lvl in re.findall(
            r'<td[^>]*data-date="([\d-]+)"[^>]*id="(contribution-day-component-\d+-\d+)"[^>]*data-level="(\d)"', html):
        days.append((dt.date.fromisoformat(date), counts.get(cid, 0), int(lvl)))
    days.sort()
    return days


def parse_profile(html):
    nums = re.findall(r'Counter[^>]*>\s*([\d,.]+)\s*<', html)
    repos = int(nums[0].replace(",", "")) if nums else 0
    fol = re.findall(r'<span class="text-bold color-fg-default">([\d.,kK]+)</span>', html)
    followers = fol[0] if len(fol) > 0 else "0"
    following = fol[1] if len(fol) > 1 else "0"
    return repos, followers, following


def streaks(days, today):
    longest = run = 0
    for _, n, _ in days:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    cur = 0
    seq = [d for d in days if d[0] <= today]
    if seq and seq[-1][1] == 0:
        seq = seq[:-1]
    for _, n, _ in reversed(seq):
        if n > 0:
            cur += 1
        else:
            break
    return longest, cur


def build_contrib(days, total, today):
    start = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    cell, gap, x0, y0 = 13, 3, 78, 120
    weeks = (days[-1][0] - start).days // 7 + 1
    w = x0 + weeks * (cell + gap) + 40
    W = max(1000, w)
    s = frame(20, 10, W - 40, 262)
    s += header("Rekam Jejak Kontribusi", f"{total} kontribusi dalam 12 bulan terakhir. Setiap baris kode adalah satu langkah maju.")
    for r, name in [(1, "Sen"), (3, "Rab"), (5, "Jum")]:
        s += f'<text x="{x0-12}" y="{y0+r*(cell+gap)+10}" text-anchor="end" font-family="{MONO}" font-size="10" fill="#64748b">{name}</text>'
    last_m = None
    for d, n, lvl in days:
        wk, dow = (d - start).days // 7, (d - start).days % 7
        x, y = x0 + wk * (cell + gap), y0 + dow * (cell + gap)
        s += f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{LEVEL[lvl]}"><title>{n} kontribusi, {tgl(d)}</title></rect>'
        if d.day <= 7 and dow == 0 and last_m != d.month:
            s += f'<text x="{x}" y="{y0-10}" font-family="{MONO}" font-size="10" fill="#94a3b8">{BULAN[d.month-1]}</text>'
            last_m = d.month
    gw = weeks * (cell + gap)
    s += (f'<rect x="{x0}" y="{y0-4}" width="70" height="{7*(cell+gap)+4}" fill="url(#scan)" opacity=".8">'
          f'<animate attributeName="x" values="{x0-70};{x0+gw}" dur="6s" repeatCount="indefinite"/></rect>')
    ly = 246
    s += f'<text x="{x0}" y="{ly}" font-family="{MONO}" font-size="11" fill="#64748b">Sepi</text>'
    for i, c in enumerate(LEVEL):
        s += f'<rect x="{x0+36+i*18}" y="{ly-10}" width="13" height="13" rx="3" fill="{c}"/>'
    s += f'<text x="{x0+36+5*18+6}" y="{ly}" font-family="{MONO}" font-size="11" fill="#64748b">Produktif</text>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 282" width="{W}" height="282" role="img">{DEFS}{s}</svg>'


def build_stats(days, total, repos, followers, following, today):
    active = sum(1 for _, n, _ in days if n > 0)
    longest, cur = streaks(days, today)
    best = max(days, key=lambda d: d[1])
    tiles = [
        (str(total), "Kontribusi 12 bulan"),
        (str(active), "Hari aktif berkarya"),
        (f"{longest} hari", "Rentetan terpanjang"),
        (f"{cur} hari", "Rentetan saat ini"),
        (str(repos), "Repositori publik"),
        (f"{followers} / {following}", "Pengikut / Mengikuti"),
    ]
    s = frame(20, 10, 960, 312)
    s += header("Ikhtisar Perjalanan", "Ringkasan langkah seorang pengembang yang terus bertumbuh.")
    for i, (val, lab) in enumerate(tiles):
        x, y = 44 + (i % 3) * 182, 100 + (i // 3) * 96
        s += f'<rect x="{x}" y="{y}" width="168" height="82" rx="6" fill="#0d1220" stroke="{RED}" stroke-opacity=".25"/>'
        s += f'<text x="{x+16}" y="{y+40}" font-family="{SANS}" font-weight="800" font-size="26" fill="url(#neon)">{val}</text>'
        s += f'<text x="{x+16}" y="{y+64}" font-family="{MONO}" font-size="11.5" fill="#94a3b8">{lab}</text>'
    # grafik bulanan
    months = []
    y, m = today.year, today.month
    for _ in range(12):
        months.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    months.reverse()
    per = {k: 0 for k in months}
    for d, n, _ in days:
        if (d.year, d.month) in per:
            per[(d.year, d.month)] += n
    mx = max(per.values()) or 1
    bx, by, bh = 600, 238, 120
    s += f'<text x="{bx}" y="100" font-family="{MONO}" font-size="12.5" fill="{ORG}">Intensitas bulanan</text>'
    s += f'<line x1="{bx-6}" y1="{by}" x2="{bx+372}" y2="{by}" stroke="#2a3244"/>'
    for i, k in enumerate(months):
        h = max(3, round(per[k] / mx * bh)) if per[k] else 3
        x = bx + i * 31
        kt = 0.1 + i * 0.05
        s += (f'<rect x="{x}" y="{by-h}" width="22" height="{h}" rx="3" fill="{"url(#neon)" if per[k] else "#1b2231"}" filter="url(#glow)">'
              f'<animate attributeName="height" values="0;0;{h}" keyTimes="0;{kt:.2f};1" dur="2s" fill="freeze"/>'
              f'<animate attributeName="y" values="{by};{by};{by-h}" keyTimes="0;{kt:.2f};1" dur="2s" fill="freeze"/>'
              f'<title>{BULAN[k[1]-1]} {k[0]}: {per[k]} kontribusi</title></rect>')
        s += f'<text x="{x+11}" y="{by+16}" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="#64748b">{BULAN[k[1]-1]}</text>'
    s += (f'<text x="44" y="306" font-family="{MONO}" font-size="11" fill="#64748b">'
          f'Hari tersibuk: {tgl(best[0])} ({best[1]} kontribusi)  |  diperbarui {tgl(today)}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 332" width="1000" height="332" role="img">{DEFS}{s}</svg>'


def main():
    try:
        days = parse_calendar(get(f"https://github.com/users/{USER}/contributions"))
        repos, followers, following = parse_profile(get(f"https://github.com/{USER}"))
    except Exception as e:  # jaringan gagal: biarkan file lama
        print("gagal mengambil data:", e)
        return 0
    if not days:
        print("kalender kosong, file lama dipertahankan")
        return 0
    today = min(dt.date.today(), days[-1][0])
    total = sum(n for _, n, _ in days)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "contributions.svg"), "w", encoding="utf-8").write(build_contrib(days, total, today))
    open(os.path.join(OUT, "stats.svg"), "w", encoding="utf-8").write(
        build_stats(days, total, repos, followers, following, today))
    print("selesai:", total, "kontribusi,", repos, "repo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
