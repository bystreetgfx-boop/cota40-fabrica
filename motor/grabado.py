"""Motor de grabado de COTA −40: dibuja ilustraciones estilo linograbado solo con código (sin IA).

Cómo funciona:
  1. Se dibujan formas en tres capas: TONO (0 negro … 255 papel), ÁNGULO de la trama y un ID por objeto.
  2. render() convierte el tono en líneas de gubia (más oscuro = líneas más gruesas), traza contornos
     donde cambia el objeto, mete imperfecciones de tinta, papel crema con fibras y el verde ácido aparte.
Las coordenadas van normalizadas (0–1 del ancho y del alto), así cualquier escena vale para cualquier resolución.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PAPEL = np.array([236, 228, 207], np.float32)
TINTA = np.array([20, 18, 16], np.float32)
VERDE = np.array([182, 255, 59], np.float32)


def ruido(h, w, escala, rng):
    """Ruido suave en [0,1] (manchas de tamaño 'escala' píxeles)."""
    peq = rng.random((max(2, h // escala + 2), max(2, w // escala + 2))).astype(np.float32)
    img = Image.fromarray((peq * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(img, np.float32) / 255.0


class Lienzo:
    def __init__(self, w=1080, h=1920, semilla=7, fondo=20, angulo=0, periodo=None):
        self.w, self.h = w, h
        self.rng = np.random.default_rng(semilla)
        self.tono = Image.new("L", (w, h), fondo)
        self.ang = Image.new("L", (w, h), angulo)
        self.ids = Image.new("I", (w, h), 0)
        self.verde = Image.new("L", (w, h), 0)
        self.dt, self.da, self.di, self.dv = (ImageDraw.Draw(x) for x in (self.tono, self.ang, self.ids, self.verde))
        self.sin_contorno = set()
        self.periodo = periodo or max(5.0, w / 150)
        self._id = 0
        self.luces = []

    # ---------- utilidades ----------
    def P(self, pts):
        return [(x * self.w, y * self.h) for x, y in pts]

    def nuevo_id(self, contorno=True):
        self._id += 1
        if not contorno:
            self.sin_contorno.add(self._id)
        return self._id

    def _pinta(self, fn, geo, tono, ang, contorno, **kw):
        i = self.nuevo_id(contorno)
        getattr(self.dt, fn)(geo, fill=int(tono * 255), **kw)
        getattr(self.da, fn)(geo, fill=int(ang) % 180, **kw)
        getattr(self.di, fn)(geo, fill=i, **kw)
        return i

    # ---------- formas ----------
    def poli(self, pts, tono, ang=0, contorno=True):
        return self._pinta("polygon", self.P(pts), tono, ang, contorno)

    def rect(self, x0, y0, x1, y1, tono, ang=0, contorno=True):
        return self.poli([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], tono, ang, contorno)

    def elipse(self, cx, cy, rx, ry, tono, ang=0, contorno=True):
        caja = [(cx - rx) * self.w, (cy - ry) * self.h, (cx + rx) * self.w, (cy + ry) * self.h]
        return self._pinta("ellipse", caja, tono, ang, contorno)

    def circulo(self, cx, cy, r, tono, ang=0, contorno=True):
        """r en fracción del ancho (para que sea redondo)."""
        return self.elipse(cx, cy, r, r * self.w / self.h, tono, ang, contorno)

    def linea(self, pts, grosor, tono=0.0, ang=0):
        """Trazo de tinta (grosor en píxeles a 1080 de ancho)."""
        g = max(1, int(grosor * self.w / 1080))
        i = self.nuevo_id(False)
        for d, v in ((self.dt, int(tono * 255)), (self.da, int(ang)), (self.di, i)):
            d.line(self.P(pts), fill=v, width=g, joint="curve")

    def anillo(self, cx, cy, r, grosor, tono=0.0):
        n = 60
        pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * self.w / self.h * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
        self.linea(pts, grosor, tono)

    def texto(self, x, y, txt, tam=0.05, tono=0.0, centrado=True):
        """Letras grabadas en la escena (por ejemplo, «COTA −40» en la trampilla). tam en fracción del ancho."""
        from tipografia import letra
        f = letra(max(8, int(tam * self.w)))
        txt = txt.replace("\u2212", "\u2013")
        caja = self.dt.textbbox((0, 0), txt, font=f)
        px = x * self.w - ((caja[2] - caja[0]) / 2 if centrado else 0)
        py = y * self.h - (caja[3] - caja[1]) / 2
        i = self.nuevo_id(False)
        for d, v in ((self.dt, int(tono * 255)), (self.di, i)):
            d.text((px, py), txt, font=f, fill=v)

    def piedras(self, x0, y0, x1, y1, filas, tono=(0.55, 0.85), ang=35, junta=0.12):
        """Muro de mampostería: piedras irregulares con juntas oscuras."""
        self.rect(x0, y0, x1, y1, junta, ang, contorno=False)
        alto = (y1 - y0) / filas
        for f in range(filas):
            x = x0 - self.rng.random() * 0.03
            while x < x1:
                ancho = alto * self.h / self.w * self.rng.uniform(1.0, 2.2)
                cx, cy = x + ancho / 2, y0 + (f + 0.5) * alto
                pts = []
                for k in range(7):
                    a = 2 * math.pi * k / 7 + self.rng.uniform(-0.2, 0.2)
                    rr = self.rng.uniform(0.38, 0.5)
                    pts.append((cx + math.cos(a) * ancho * rr, cy + math.sin(a) * alto * rr))
                pts = [(min(max(px, x0), x1), min(max(py, y0), y1)) for px, py in pts]
                self.poli(pts, self.rng.uniform(*tono), ang + self.rng.uniform(-25, 25))
                x += ancho * 0.92

    # ---------- luz ----------
    def luz_verde(self, pts=None, elipse=None, fuerza=255):
        """Zona impresa en verde ácido (y sin tinta encima)."""
        if pts:
            self.dv.polygon(self.P(pts), fill=fuerza)
            self.dt.polygon(self.P(pts), fill=250)
            self.di.polygon(self.P(pts), fill=self.nuevo_id(False))
        if elipse:
            cx, cy, rx, ry = elipse
            caja = [(cx - rx) * self.w, (cy - ry) * self.h, (cx + rx) * self.w, (cy + ry) * self.h]
            self.dv.ellipse(caja, fill=fuerza)
            self.dt.ellipse(caja, fill=250)
            self.di.ellipse(caja, fill=self.nuevo_id(False))

    def silueta(self, pts=None, circulo=None, elipse=None, contorno=False):
        """Negro macizo que la luz no aclara (personas a contraluz, sombras). También borra el verde de debajo."""
        if not hasattr(self, "opaco"):
            self.opaco = Image.new("L", (self.w, self.h), 0)
        do = ImageDraw.Draw(self.opaco)
        i = self.nuevo_id(contorno)
        if circulo:
            cx, cy, r = circulo
            elipse = (cx, cy, r, r * self.w / self.h)
        if elipse:
            cx, cy, rx, ry = elipse
            geo, fn = [(cx - rx) * self.w, (cy - ry) * self.h, (cx + rx) * self.w, (cy + ry) * self.h], "ellipse"
        else:
            geo, fn = self.P(pts), "polygon"
        for d, v in ((self.dt, 0), (self.dv, 0), (do, 255), (self.di, i)):
            getattr(d, fn)(geo, fill=v)

    sombra = silueta

    def luz(self, cx, cy, radio, fuerza=0.5, verde=0.0):
        """Foco de luz que aclara el tono (radio en fracción del ancho). verde>0 tiñe el papel de alrededor."""
        self.luces.append((cx, cy, radio, fuerza, verde))

    # ---------- render ----------
    def render(self, viñeta=0.55, chips=0.25):
        h, w = self.h, self.w
        rng = self.rng
        t = (np.asarray(self.tono, np.float32) / 255.0) ** 1.35   # medios más oscuros: grabado con peso
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        tinte = np.zeros((h, w), np.float32)
        libre = 1 - np.asarray(self.opaco, np.float32) / 255 if hasattr(self, "opaco") else 1.0
        for cx, cy, r, f, v in self.luces:
            d2 = ((xx - cx * w) ** 2 + (yy - cy * h) ** 2) / (r * w) ** 2
            k = np.exp(-d2) * f * libre
            t = t + (1 - t) * k
            if v:
                tinte = np.maximum(tinte, np.exp(-d2 * 1.4) * v)
        if viñeta:
            d = np.sqrt(((xx / w - 0.5) / 0.5) ** 2 + ((yy / h - 0.5) / 0.5) ** 2)
            s = np.clip((d - 0.55) / 0.75, 0, 1)
            t = t * (1 - viñeta * 0.75 * s * s * (3 - 2 * s))   # caída suave hacia los bordes
        t = np.clip(t, 0, 1)

        # trama de gubia: líneas paralelas que engordan con la oscuridad y tiemblan un poco
        a = np.radians(np.asarray(self.ang, np.float32))
        temblor = (ruido(h, w, 60, rng) - 0.5) * self.periodo * 0.6 + (ruido(h, w, 12, rng) - 0.5) * self.periodo * 0.12
        # ángulo 0 = líneas horizontales, 90 = verticales
        u = -xx * np.sin(a) + yy * np.cos(a) + temblor
        p = 0.5 + 0.5 * np.cos(2 * np.pi * u / self.periodo)
        umbral = np.clip(t * 1.12 - 0.04, 0, 1)
        tinta = np.clip((p - umbral) / 0.12 + 0.5, 0, 1)
        tinta[t < 0.025] = 1.0
        tinta[t > 0.93] = 0.0

        # contornos de gubia donde cambia el objeto
        ids = np.asarray(self.ids, np.int64)
        borde = (ids != np.roll(ids, 1, 0)) | (ids != np.roll(ids, 1, 1))
        if self.sin_contorno:
            sin = np.isin(ids, list(self.sin_contorno)) & np.isin(np.roll(ids, 1, 0), list(self.sin_contorno)) \
                & np.isin(np.roll(ids, 1, 1), list(self.sin_contorno))
            borde &= ~sin
        borde[0, :] = borde[:, 0] = False
        g = max(3, int(w / 360) * 2 + 1)
        borde = np.asarray(Image.fromarray((borde * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(g)), np.float32) / 255
        tinta = np.maximum(tinta, borde)

        # imperfecciones: bordes mordidos y "saltos de gubia" blancos dentro del negro
        tinta = np.clip(tinta + (ruido(h, w, 3, rng) - 0.5) * 0.7, 0, 1)
        tinta = (tinta > 0.5).astype(np.float32)
        if chips:
            salto = (rng.random((h, w)) > 1 - 0.0015 * chips).astype(np.uint8) * 255
            salto = np.asarray(Image.fromarray(salto).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
            tinta = tinta * (1 - salto * (t < 0.05))
        tinta = np.asarray(Image.fromarray((tinta * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255

        # papel crema con fibras
        base = np.broadcast_to(PAPEL, (h, w, 3)).copy()
        base += ((ruido(h, w, 60, rng) - 0.5) * 14)[..., None] + ((rng.random((h, w)) - 0.5) * 8)[..., None]

        # verde: zonas planas + halo + tinte de los focos
        v = np.asarray(self.verde, np.float32) / 255
        halo = np.asarray(self.verde.filter(ImageFilter.GaussianBlur(w / 30)), np.float32) / 255
        mv = np.clip(np.maximum(v, np.maximum(halo * 0.75, tinte)), 0, 1)[..., None]
        base = base * (1 - mv) + VERDE * mv

        tinta_k = tinta[..., None] * np.clip(0.96 + (ruido(h, w, 25, rng) - 0.5) * 0.05, 0, 1)[..., None]
        out = base * (1 - tinta_k) + TINTA * tinta_k
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ---------- dibujos de Nerea (ceras) ----------
class Cera:
    """Dibujo infantil con ceras sobre papel barato: trazos temblorosos con textura de grano."""

    def __init__(self, w=1080, h=1920, semilla=3):
        self.w, self.h = w, h
        self.rng = np.random.default_rng(semilla)
        self.negro = Image.new("L", (w, h), 0)
        self.verde = Image.new("L", (w, h), 0)
        self.grano = ruido(h, w, 3, self.rng) * 0.45 + ruido(h, w, 10, self.rng) * 0.55

    def circulo(self, cx, cy, r, grosor=8, color="negro"):
        n = 28
        pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * self.w / self.h * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
        self.trazo(pts, grosor, color)

    def _temblor(self, pts, amp):
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot((x1 - x0) * self.w, (y1 - y0) * self.h) / 18))
            for k in range(n):
                f = k / n
                out.append(((x0 + (x1 - x0) * f) * self.w + self.rng.normal(0, amp),
                            (y0 + (y1 - y0) * f) * self.h + self.rng.normal(0, amp)))
        out.append((pts[-1][0] * self.w, pts[-1][1] * self.h))
        return out

    def trazo(self, pts, grosor=9, color="negro", pasadas=2, amp=2.5):
        capa = self.negro if color == "negro" else self.verde
        d = ImageDraw.Draw(capa)
        for _ in range(pasadas):
            d.line(self._temblor(pts, amp), fill=255, width=int(grosor * self.rng.uniform(0.8, 1.2)), joint="curve")

    def garabato(self, x0, y0, x1, y1, densidad=26, grosor=10, ang=80, color="negro"):
        """Relleno a rayas de lado a lado, como un niño que colorea."""
        n = int(densidad * (x1 - x0) * 3 + 6)
        for k in range(n):
            f = k / max(1, n - 1)
            x = x0 + (x1 - x0) * f
            dx = (y1 - y0) * math.tan(math.radians(90 - ang)) * 0.3
            self.trazo([(x - dx, y0 + self.rng.uniform(-0.01, 0.02)), (x + dx, y1 + self.rng.uniform(-0.02, 0.01))],
                       grosor, color, pasadas=1, amp=3)

    def punto(self, cx, cy, r, color="verde"):
        capa = self.negro if color == "negro" else self.verde
        d = ImageDraw.Draw(capa)
        for _ in range(4):
            rr = r * self.w * self.rng.uniform(0.85, 1.1)
            x, y = cx * self.w + self.rng.normal(0, 2), cy * self.h + self.rng.normal(0, 2)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)

    def render(self):
        h, w = self.h, self.w
        base = np.broadcast_to(PAPEL + 6, (h, w, 3)).copy()
        base += ((ruido(h, w, 80, self.rng) - 0.5) * 10)[..., None]
        out = base
        for capa, color, cubre in ((self.negro, np.array([28, 26, 30], np.float32), 0.92), (self.verde, VERDE * 0.97, 0.95)):
            m = np.asarray(capa.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
            m = m * np.clip((self.grano - 0.12) / 0.25, 0, 1) * cubre  # la cera no entra en los poros del papel
            out = out * (1 - m[..., None]) + color * m[..., None]
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
