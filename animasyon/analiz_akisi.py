"""Analiz akisinin GIF'i: mesh, akis, basinc aktarimi, yapisal sonuc.
Butun kareler depodaki Ansys goruntuleridir (ince mesh); alt satirdaki sayilar README ve sonuclar.md'dendir.
Gerekenler: pillow, matplotlib (yalniz yazi tipi bulmak icin), ffmpeg.   python animasyon/analiz_akisi.py"""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager as fm

KOK = Path(__file__).resolve().parent.parent
CFD, YAP = KOK / "cfd/gorseller", KOK / "yapisal/gorseller"
W, H, SERIT, FPS, BEKLE, GECIS = 960, 600, 84, 10, 27, 5
ASAMA = [
    (CFD / "mesh_ince_iz.png", "Mesh", "Poly-hexcore, 801 005 hücre · z = 1.5 m kesiti"),
    (CFD / "mesh_ince_hucum.png", "Sınır tabakası", "Hücum kenarı · 20 tabaka, ilk hücre 4.3×10⁻⁵ m, büyüme 1.25"),
    (CFD / "ince_v_orta.png", "Hız", "Fluent, k-ω SST · Re = 5×10⁵, α = 5° · z = 1.5 m kesiti"),
    (CFD / "ince_p_kanat.png", "Yüzey basıncı", "CL = 0.382 · taşıma 37.45 N (yarım kanat, 3 m)"),
    (YAP / "ince_basinc.png", "Basıncın yapıya aktarılması", "Mechanical · 2 mm alüminyum kabuk, kökte ankastre"),
    (YAP / "ince_deformasyon.png", "Toplam deformasyon", "En büyük değer uçta: 0.234 mm"),
    (YAP / "ince_gerilme.png", "Eşdeğer gerilme", "En büyük değer kökte: 0.87 MPa (ankastre köşede, mesh'e bağlı)"),
]


def yazi_tipi(px, kalin=False):
    return ImageFont.truetype(fm.findfont(fm.FontProperties(family=["Inter", "DejaVu Sans"], weight="semibold" if kalin else "regular")), px)


def kare(i):
    yol, ad, bilgi = ASAMA[i]
    a = Image.open(yol).convert("RGB")
    a = a.resize((round(a.width * H / a.height), H), Image.LANCZOS)
    k = Image.new("RGB", (W, H + SERIT), "white")
    x = (W - a.width) // 2
    if x > 0:                                   # 4:3 goruntu: kenar sutunlari iki yana uzatilir
        k.paste(a.crop((0, 0, 1, H)).resize((x, H)), (0, 0))
        k.paste(a.crop((a.width - 1, 0, a.width, H)).resize((W - x - a.width, H)), (x + a.width, 0))
    k.paste(a, (x, 0))
    d = ImageDraw.Draw(k)
    d.rectangle([0, H, W, H + SERIT], fill="white")
    n = len(ASAMA)
    for j in range(n):
        d.rectangle([j * W / n + 1, H, (j + 1) * W / n - 2, H + 4], fill="#1F3F95" if j <= i else "#D5D9E3")
    d.text((22, H + 33), f"{i + 1}. {ad}", font=yazi_tipi(23, True), fill="#111111", anchor="lm")
    d.text((22, H + 63), bilgi, font=yazi_tipi(18), fill="#444444", anchor="lm")
    assert 22 + d.textlength(bilgi, font=yazi_tipi(18)) < W - 20, bilgi
    return k


if __name__ == "__main__":
    K = [kare(i) for i in range(len(ASAMA))]
    cikti = Path(__file__).with_name("analiz_akisi.gif")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H + SERIT}", "-r", str(FPS), "-i", "-",
                          "-lavfi", "split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", str(cikti)], stdin=subprocess.PIPE)
    for i, a in enumerate(K):
        for _ in range(BEKLE):
            p.stdin.write(a.tobytes())
        b = K[(i + 1) % len(K)]
        for j in range(1, GECIS + 1):
            p.stdin.write(Image.blend(a, b, j / (GECIS + 1)).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    print(cikti.name, round(cikti.stat().st_size / 1e6, 2), "MB")
