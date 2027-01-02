"""Gambar ulang profil GitHub: banner, deskripsi, daftar proyek, dan statistik.

Yang boleh kamu ubah:
  about.txt     deskripsi. Baris pertama putih, baris kedua abu-abu.
  projects.txt  satu baris satu proyek:  Nama | Keterangan | https://link

Dijalankan GitHub Actions, tanpa library tambahan.
Huruf: Geist (SIL Open Font License 1.1), disimpan sebagai bentuk di glyphs.json.
"""
import json, math, os, unicodedata, urllib.request
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

NAMA, TAGLINE = "Rangga", "Building AI agents"
SINI = Path(__file__).parent
ASET = SINI / "assets"
HURUF = json.loads((SINI / "glyphs.json").read_text(encoding="utf-8"))
L = 1200                                   # lebar semua gambar
K1, K2, K3 = 330, 620, 910                 # garis kolom, dipakai daftar proyek dan statistik
TEMA = {                                   # warna untuk GitHub mode gelap dan terang
    "dark": dict(tinta="#f0f3f6", abu="#8b929e", garis="#2a3038", titik="#333a44", merah="#ff4a4f", gradasi=("#5d646f", "#e8ebef", "#ff8b8d")),
    "light": dict(tinta="#16181d", abu="#656d76", garis="#d8dee4", titik="#cdd4dc", merah="#e0262d", gradasi=("#b4bbc5", "#3a404a", "#e4686c")),
}
n = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")


# ---------- data ----------
def ambil_data():
    q = """query($u:String!){user(login:$u){createdAt repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount}
    contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(          # alamatnya dikunci, supaya token tidak bisa terkirim ke tempat lain
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": os.environ["GITHUB_REPOSITORY_OWNER"]}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if d.get("errors"):
        raise SystemExit(f"GitHub API error: {d['errors']}")
    u = d["data"]["user"]
    k = u["contributionsCollection"]["contributionCalendar"]
    # semua isi dipaksa jadi angka dan tanggal, jadi teks asing dari luar tidak bisa ikut masuk ke gambar
    minggu = [[(date.fromisoformat(h["date"]), int(h["contributionCount"])) for h in m["contributionDays"]] for m in k["weeks"]]
    return ringkas(int(u["repositories"]["totalCount"]), int(k["totalContributions"]), minggu, date.fromisoformat(u["createdAt"][:10]).year)

def ringkas(repo, total, minggu, gabung):
    hari = sorted(h for m in minggu for h in m)
    per_hari = [sum(j for t, j in hari if t.weekday() == w) for w in range(7)]
    return {"repo": repo, "total": total, "gabung": gabung, "minggu": [sum(j for _, j in m) for m in minggu],
            "baru": sum(j for _, j in hari[-90:]),
            "ramai": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[per_hari.index(max(per_hari))]}

def bersih(s, maks):
    """Buang karakter kontrol dan karakter tak terlihat, lalu batasi panjangnya."""
    return "".join(c for c in s if unicodedata.category(c)[0] != "C")[:maks].strip()

def baca(nama, baris):
    f = SINI / nama
    isi = f.read_text(encoding="utf-8", errors="replace").splitlines() if f.exists() else []
    return [b for b in (bersih(x, 700) for x in isi if not x.lstrip().startswith("#")) if b][:baris]

def link_aman(s):
    """Hanya https biasa: tanpa javascript:, tanpa nama pengguna (google.com@jahat.com), tanpa tanda kutip atau kurung."""
    try:
        u = urlsplit(s)
        return (u.scheme == "https" and bool(u.hostname) and "." in u.hostname and "@" not in u.netloc
                and len(s) <= 400 and not any(c.isspace() or c in "\"'<>`\\" for c in s))
    except ValueError:
        return False

def baca_proyek():
    hasil = []
    for b in baca("projects.txt", 12):
        p = [x.strip() for x in b.split("|")]
        if len(p) != 3 or not p[0] or not link_aman(p[2]):
            print("Satu baris dilewati, formatnya harus: Nama | Keterangan | https://link")
            continue
        hasil.append((p[0][:80], p[1][:120], p[2]))
    return hasil


# ---------- huruf ----------
def ukur(s, z, f, jarak=0):
    g, k = HURUF[f]["g"], HURUF[f]["k"]
    return sum(g.get(c, g["?"])[0] + k.get(s[i:i + 2], 0) for i, c in enumerate(s)) * z / 1000 + len(s) * jarak * z

def teks(s, x, y, z, f="teks", warna="#000", jarak=0, rata="kiri"):
    g, k = HURUF[f]["g"], HURUF[f]["k"]
    lebar = ukur(s, z, f, jarak) - jarak * z
    x -= {"kiri": 0, "kanan": lebar, "tengah": lebar / 2}[rata]
    hasil, geser = "", 0
    for i, c in enumerate(s):
        maju, d = g.get(c, g["?"])
        if d:
            hasil += f'<path transform="translate({n(geser)})" d="{d}"/>'
        geser += maju + k.get(s[i:i + 2], 0) + jarak * 1000
    return f'<g fill="{warna}" transform="translate({n(x)} {n(y)}) scale({z / 1000:.5f})">{hasil}</g>'

def teks_naik(s, x, y, z, f, warna, jarak, mulai, jeda):
    """Huruf muncul satu per satu dari bawah garis."""
    g, k, hasil, geser = HURUF[f]["g"], HURUF[f]["k"], "", 0
    for i, c in enumerate(s):
        maju, d = g.get(c, g["?"])
        if d:
            hasil += f'<g transform="translate({n(geser)})"><path class="naik" style="animation-delay:{mulai + i * jeda:.2f}s" d="{d}"/></g>'
        geser += maju + k.get(s[i:i + 2], 0) + jarak * 1000
    return f'<g fill="{warna}" transform="translate({n(x)} {n(y)}) scale({z / 1000:.5f})">{hasil}</g>'

def angka(s, x, y, z, f, warna, jarak, mulai):
    """Tiap angka berputar seperti penghitung sampai berhenti di nilainya. Huruf biasa naik sekali."""
    g, k, hasil, geser = HURUF[f]["g"], HURUF[f]["k"], "", 0
    for i, c in enumerate(s):
        maju, d = g.get(c, g["?"])
        isi = f'<path d="{d}"/>'
        if c.isdigit():
            for m in range(1, 6):          # angka sebelumnya ditumpuk di bawah, lalu ikut berputar lewat
                m_maju, m_d = g[str((int(c) - m) % 10)]
                isi += f'<path transform="translate({n((maju - m_maju) / 2)} {m * 1000})" d="{m_d}"/>'
        kelas = "putar" if c.isdigit() else "naik"
        hasil += f'<g transform="translate({n(geser)})"><g class="{kelas}" style="animation-delay:{mulai + i * .09:.2f}s">{isi}</g></g>'
        geser += maju + k.get(s[i:i + 2], 0) + jarak * 1000
    return f'<g fill="{warna}" transform="translate({n(x)} {n(y)}) scale({z / 1000:.5f})">{hasil}</g>'

def pas(s, z, f, maks, jarak=0):
    if ukur(s, z, f, jarak) <= maks:
        return s
    while s and ukur(s + "…", z, f, jarak) > maks:
        s = s[:-1]
    return s.rstrip(" .,-/") + "…"


# ---------- bentuk ----------
GAYA = """.b,.titik{transform-box:fill-box;transform-origin:center}
.b{animation:tumbuh .9s cubic-bezier(.2,.9,.25,1) both,ombak 3s ease-in-out infinite}
.titik{animation:muncul .6s cubic-bezier(.3,1.7,.5,1) .6s both,detak 3s ease-in-out 2s infinite}
.naik{animation:naik .8s cubic-bezier(.2,.85,.2,1) both}
.putar{animation:putar 1.5s cubic-bezier(.15,.85,.2,1) both}
.pudar{animation:pudar .7s ease-out both}
.garis{animation:garis 1s cubic-bezier(.3,.8,.2,1) both}
@keyframes tumbuh{from{transform:scaleY(.06)}}
@keyframes ombak{0%,60%,100%{transform:scaleY(1)}30%{transform:scaleY(.62)}}
@keyframes muncul{from{transform:scale(0)}}
@keyframes detak{0%,24%,100%{transform:scale(1)}12%{transform:scale(1.22)}}
@keyframes naik{from{transform:translateY(1150px)}}
@keyframes putar{from{transform:translateY(-6000px)}}
@keyframes pudar{from{opacity:0;transform:translateY(12px)}}
@keyframes garis{from{transform:scaleX(0)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""

def pudar(isi, mulai):
    return f'<g class="pudar" style="animation-delay:{mulai:.2f}s">{isi}</g>'

def jendela(nama, x, y, w, t, isi):
    """Isi cuma terlihat di dalam kotak ini, jadi huruf tampak keluar dari balik garis."""
    return f'<clipPath id="{nama}"><rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(t)}"/></clipPath><g clip-path="url(#{nama})">{isi}</g>'

def svg(t, isi, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {t}" width="{L}" height="{t}" role="img" aria-label="{escape(label, quote=True)}">'
            f'<style>{GAYA}</style>{isi}</svg>')

def garis(c, x=0):
    return f'<path class="garis" style="transform-origin:{x}px 1px" d="M{x} 1H{L}" stroke="{c["garis"]}" stroke-width="2"/>'

def banner(c, d):
    z, j, y = 150, -.05, 148
    x = ukur(NAMA, z, "judul", j) - 11
    g1, g2, g3 = c["gradasi"]
    s = (f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="{K2}" x2="{L}" y1="0" y2="0"><stop stop-color="{g1}"/><stop offset=".45" stop-color="{g2}"/>'
         f'<stop offset=".75" stop-color="{g3}"/><stop offset="1" stop-color="{c["merah"]}"/></linearGradient></defs>')
    s += jendela("nama", -14, 24, K2 - 20, 164, teks_naik(NAMA, -11, y, z, "judul", c["tinta"], j, .05, .06)) + f'<circle class="titik" cx="{n(x + 20)}" cy="{y - 10.4}" r="10.4" fill="{c["merah"]}"/>'
    m, w, cy = d["minggu"], 5, 98
    p, puncak = (L - K2 - w) / (len(m) - 1), max(max(m), 1)
    for i, v in enumerate(m):
        h = max(w, 176 * math.sqrt(v / puncak))
        gerak = f' class="b" style="animation-delay:{.2 + i * .018:.2f}s,{2 + i * .05:.2f}s"' if v else ""
        s += f'<rect{gerak} x="{n(K2 + i * p)}" y="{n(cy - h / 2)}" width="{w}" height="{n(h)}" rx="{w / 2}" fill="{"url(#g)" if v else c["titik"]}"/>'
    a = f"{d['total']:,} contributions in the past year"
    s += pudar(teks(TAGLINE, 0, 226, 27, "teks", c["abu"], -.01), .6) + pudar(teks(a, L, 226, 21, "teks", c["abu"], 0, "kanan"), 1)
    return svg(284, s, f"{NAMA}. {TAGLINE}. {a}")

def tentang(c, baris):
    z, j, tinggi, spasi = 35, -.022, 50, ukur(" ", 35, "tebal", -.022)
    letak, x, k = [], 0, 0
    for i, kal in enumerate(baris):
        for kata in kal.split():
            l = ukur(kata, z, "tebal", j)
            if x and x + l > L - 20:
                x, k = 0, k + 1
            letak.append((kata, x, k, i)); x += l + spasi
    s = "".join(pudar(teks(t, px, 42 + k * tinggi, z, "tebal", c["tinta"] if i == 0 else c["abu"], j), .7 + u * .045) for u, (t, px, k, i) in enumerate(letak))
    return svg(112 + letak[-1][2] * tinggi, s, " ".join(baris))

def proyek(c, no, nama, ket, link):
    tampil = pas(link.removeprefix("https://").removeprefix("www.").rstrip("/")[:80], 21, "teks", 270)
    xl = L - 36
    s = teks("Live projects", 0, 55, 21, "teks", c["abu"]) if no == 1 else ""
    s += teks(pas(nama, 27, "tebal", K2 - K1 - 24, -.02), K1, 56, 27, "tebal", c["tinta"], -.02)
    s += teks(pas(ket, 21, "teks", xl - ukur(tampil, 21, "teks") - K2 - 32), K2, 55, 21, "teks", c["abu"])
    s += teks(tampil, xl, 55, 21, "teks", c["tinta"], 0, "kanan")
    s += f'<path d="M{L - 15} 55l13 -13m-11 0h11v11" fill="none" stroke="{c["merah"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    return svg(90, garis(c, 0 if no == 1 else K1) + pudar(s, 1.1 + no * .12), f"{nama}. {ket}")

def aktivitas(c, d):
    m = d["minggu"]
    baris = (((d["repo"], "public repos"), (sum(1 for i in m if i), "active weeks"), (max(m), "best week")),
             ((d["baru"], "last 90 days"), (d["ramai"], "most active day"), (d["gabung"], "joined GitHub")))
    s = garis(c) + pudar(teks("Activity", 0, 63, 21, "teks", c["abu"]), 1.1) + f'<g transform="translate(0 92)">{garis(c, K1)}</g>'
    for i, isi in enumerate(baris):
        for j, (x, (v, a)) in enumerate(zip((K1, K2, K3), isi)):
            y, w, t = 64 + i * 92, ukur(str(v), 46, "judul", -.045), 1.1 + i * .25 + j * .12
            s += jendela(f"a{i}{j}", x - 6, y - 37, w + 10, 41, angka(str(v), x - 2, y, 46, "judul", c["merah"] if a == "best week" else c["tinta"], -.045, t))
            s += pudar(teks(a, x + w + 10, y - 1, 21, "teks", c["abu"]), t + .35)
    return svg(184, s, "GitHub activity")


# ---------- tulis file ----------
def main(d):
    ASET.mkdir(exist_ok=True)
    for f in ASET.glob("*.svg"):
        f.unlink()
    md = []
    def tambah(nama, alt, buat, *isi, link=None):
        for tema, c in TEMA.items():
            (ASET / f"{nama}-{tema}.svg").write_text(buat(c, *isi), encoding="utf-8")
        g = (f'<picture><source media="(prefers-color-scheme: light)" srcset="./assets/{nama}-light.svg">'
             f'<img src="./assets/{nama}-dark.svg" width="100%" alt="{escape(alt, quote=True)}"></picture>')
        md.append(f'<a href="{escape(link, quote=True)}">{g}</a>' if link else g)
    ab, pr = [b[:300] for b in baca("about.txt", 4)], baca_proyek()
    tambah("banner", f"{NAMA}. {TAGLINE}", banner, d)
    if ab:
        tambah("about", " ".join(ab), tentang, ab)
    for i, p in enumerate(pr, 1):
        tambah(f"project-{i}", f"{p[0]}. {p[1]}", proyek, i, *p, link=p[2])
    tambah("activity", "GitHub activity", aktivitas, d)
    (SINI / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{d['total']} kontribusi, {len(pr)} proyek")

if __name__ == "__main__":
    main(ambil_data())
