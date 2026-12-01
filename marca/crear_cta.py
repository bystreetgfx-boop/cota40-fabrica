"""Cierre de 4,5 s que se pega al final de cada episodio: me gusta · sígueme · apoyo con PayPal (QR).
  python crear_cta.py   → marca\\cta_final.mp4
Si existe marca\\cta_voz.wav (tu voz grabada, máx. 4,5 s) se usa como audio; si no, suenan tres golpes suaves.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "motor"))
W, H, FPS, DUR = 1080, 1920, 24, 4.5
PAPEL, TINTA, VERDE = (236, 228, 207), (20, 18, 16), (182, 255, 59)
CUENTA = "@cota40oficial"
PAYPAL = "paypal.me/shatterprince"


def letra(t, estilo=b"Bold Condensed"):
    from tipografia import letra as _l
    return _l(t, estilo)


def corazon(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx, cy), fill=color)
    d.ellipse((cx, cy - r, cx + r, cy), fill=color)
    d.polygon([(cx - r, cy - r * 0.45), (cx + r, cy - r * 0.45), (cx, cy + r * 0.95)], fill=color)


def cruz(d, cx, cy, r, color):
    g = r * 0.38
    d.rectangle((cx - g / 2, cy - r, cx + g / 2, cy + r), fill=color)
    d.rectangle((cx - r, cy - g / 2, cx + r, cy + g / 2), fill=color)


def taza(d, cx, cy, r, color):
    d.rounded_rectangle((cx - r, cy - r * 0.6, cx + r * 0.6, cy + r * 0.9), radius=int(r * 0.25), fill=color)
    d.ellipse((cx + r * 0.35, cy - r * 0.25, cx + r * 1.05, cy + r * 0.55), outline=color, width=int(r * 0.22))


QR = Image.open(AQUI / "paypal_qr.jpg").convert("RGB")
_qr = QR.crop((90, 90, QR.width - 90, QR.height - 90)).resize((520, 520), Image.NEAREST)


def fotograma(t):
    img = Image.new("RGB", (W, H), TINTA)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 250), "¿TE HA GUSTADO?", font=letra(120), fill=PAPEL, anchor="mm")
    lineas = [(0.35, corazon, "DALE A ME GUSTA"), (0.85, cruz, f"SÍGUEME  {CUENTA}"), (1.35, taza, "APOYA AL CREADOR")]
    for k, (t0, icono, texto) in enumerate(lineas):
        a = max(0.0, min(1.0, (t - t0) / 0.35))
        if a <= 0:
            continue
        y = 450 + k * 150
        x = 140 - (1 - a) * 80
        col = tuple(int(TINTA[i] + (PAPEL[i] - TINTA[i]) * a) for i in range(3))
        icono(d, x + 40, y, 42, tuple(int(TINTA[i] + (VERDE[i] - TINTA[i]) * a) for i in range(3)))
        d.text((x + 120, y), texto, font=letra(70), fill=col, anchor="lm")
    a = max(0.0, min(1.0, (t - 1.9) / 0.4))
    if a > 0:
        lado = int(560 * (0.85 + 0.15 * a))
        caja = Image.new("RGB", (lado, lado), PAPEL)
        q = _qr.resize((lado - 40, lado - 40), Image.NEAREST)
        caja.paste(q, (20, 20))
        img.paste(caja, ((W - lado) // 2, 1000))
        d.text((W / 2, 1640), PAYPAL, font=letra(64, b"SemiBold Condensed"), fill=VERDE, anchor="mm")
        d.text((W / 2, 1730), "gracias por apoyar mi proyecto musical", font=letra(48, b"SemiBold Condensed"),
               fill=PAPEL, anchor="mm")
    return np.asarray(img)


def main():
    salida = AQUI / "cta_final.mp4"
    voz = AQUI / "cta_voz.wav"
    if voz.exists():
        audio = ["-i", str(voz)]
        filtro_a = f"[1:a]aresample=48000,apad,atrim=0:{DUR}[a]"
    else:   # tres golpes suaves al aparecer cada línea
        audio = ["-f", "lavfi", "-i", f"sine=f=180:d={DUR}:r=48000"]
        filtro_a = (f"[1:a]volume=0.0001,"
                    + ",".join(f"volume='if(between(t,{t0},{t0 + 0.12}),3000*exp(-(t-{t0})*25),1)':eval=frame"
                               for t0 in (0.35, 0.85, 1.35, 1.9))
                    + ",aformat=channel_layouts=stereo[a]")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", *audio, "-filter_complex", filtro_a, "-map", "0:v", "-map", "[a]",
                          "-t", str(DUR), "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(salida)], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(np.ascontiguousarray(fotograma(k / FPS)).tobytes())
    p.stdin.close()
    p.wait()
    Image.fromarray(fotograma(DUR)).save(AQUI / "previa_cta.png")
    print(salida)


if __name__ == "__main__":
    main()
