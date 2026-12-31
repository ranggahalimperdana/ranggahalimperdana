"""Perbarui gelombang kontribusi dan angkanya di banner-rangga.svg.
Dijalankan GitHub Actions, tanpa library tambahan."""
import json, math, os, re, urllib.request

FILE = "banner-rangga.svg"
USER = os.environ["GITHUB_REPOSITORY_OWNER"]
URL = os.environ.get("GITHUB_GRAPHQL_URL", "https://api.github.com/graphql")
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{contributionCount}}}}}}"""

def ambil():
    req = urllib.request.Request(
        URL, json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    k = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return k["totalContributions"], [sum(d["contributionCount"] for d in w["contributionDays"]) for w in k["weeks"]]

def gelombang(minggu, x0=664, x1=1132, cy=152, tinggi=192, w=5.2):
    jarak, puncak, hasil = (x1 - x0 - w) / (len(minggu) - 1), max(max(minggu), 1), ""
    for i, v in enumerate(minggu):
        h = max(w, tinggi * math.sqrt(v / puncak))
        gerak = f' class="b" style="animation-delay:{i*.018:.2f}s,{1.4+(i*37%53)/53*2:.2f}s"' if v else ""
        warna = "url(#g)" if v else "#30333b"
        hasil += f'<rect{gerak} x="{x0+i*jarak:.1f}" y="{cy-h/2:.1f}" width="{w}" height="{h:.1f}" rx="{w/2}" fill="{warna}"/>'
    return hasil

def main():
    total, minggu = ambil()
    svg = open(FILE, encoding="utf-8").read()
    svg, a = re.subn(r'(?:<rect[^>]*fill="(?:url\(#g\)|#30333b)"/>)+', lambda _: gelombang(minggu), svg, count=1)
    svg, b = re.subn(r"[\d,]+ contributions in the past year", f"{total:,} contributions in the past year", svg)
    if not a or not b:
        raise SystemExit("Bentuk banner-rangga.svg berubah, gelombang atau angkanya tidak ditemukan")
    open(FILE, "w", encoding="utf-8").write(svg)
    print(f"{total} kontribusi, {len(minggu)} minggu")

if __name__ == "__main__":
    main()
