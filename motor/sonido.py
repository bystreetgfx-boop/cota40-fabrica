"""Sonido de COTA −40 sintetizado con código (numpy): sin bancos de sonidos ni licencias.
Todo a 48 kHz mono en float32 [-1, 1]. Cada función devuelve un array; montar.py los coloca en la línea de tiempo.
"""
import numpy as np

SR = 48000


def _t(seg):
    return np.arange(int(seg * SR), dtype=np.float32) / SR


def _env(n, ataque=0.005, caida=0.2):
    e = np.ones(n, np.float32)
    a = max(1, int(ataque * SR))
    e[:a] = np.linspace(0, 1, a)
    c = min(n, max(1, int(caida * SR)))
    e[-c:] *= np.linspace(1, 0, c) ** 2
    return e


def _paso_bajo(x, corte):
    """Filtro de un polo (suficiente para texturas)."""
    a = np.exp(-2 * np.pi * corte / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):          # bucle simple; los sonidos son cortos
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def _paso_bajo_rapido(x, corte):
    # versión por bloques con FFT para sonidos largos
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / corte) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def _paso_alto_rapido(x, corte):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (corte / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def drone(seg, semilla=0):
    """Zumbido grave de fondo: dos senos desafinados, ruido rosado filtrado y un latido lento."""
    r = np.random.default_rng(semilla)
    t = _t(seg)
    x = 0.5 * np.sin(2 * np.pi * 43 * t) + 0.35 * np.sin(2 * np.pi * 43.7 * t + 1) + 0.2 * np.sin(2 * np.pi * 86.3 * t)
    ruido = _paso_bajo_rapido(r.standard_normal(len(t)).astype(np.float32), 180) * 2.5
    x = x * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t)) + ruido
    return (x / np.max(np.abs(x)) * 0.8).astype(np.float32)


def alerta(seg=2.4):
    """Pitido de alerta del móvil (recreado: dos tonos que se alternan, no el sonido oficial)."""
    t = _t(seg)
    tono = np.where((t * 4).astype(int) % 2 == 0, 853, 960)
    x = np.sign(np.sin(2 * np.pi * tono * t)) * 0.35 + np.sin(2 * np.pi * tono * 2 * t) * 0.15
    vibra = (np.sin(2 * np.pi * 9 * t) > 0) * 0.25 * np.sin(2 * np.pi * 150 * t)
    return ((x + vibra) * _env(len(t), 0.01, 0.15)).astype(np.float32)


def golpe_metal(fuerza=1.0, semilla=1):
    """Golpe en la puerta de acero: impacto grave + resonancias inarmónicas."""
    r = np.random.default_rng(semilla)
    t = _t(1.6)
    impacto = r.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 60)
    cuerpo = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
                 for f, a, d in ((62, 1.0, 5), (147, 0.5, 7), (233, 0.35, 9), (391, 0.2, 12), (577, 0.12, 15)))
    x = _paso_bajo_rapido(impacto, 900) * 2 + cuerpo
    return (x / np.max(np.abs(x)) * 0.9 * fuerza).astype(np.float32)


def clac_casete():
    r = np.random.default_rng(3)
    t = _t(0.25)
    x = r.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 90) + 0.5 * np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120)
    return (x * 0.6).astype(np.float32)


def siseo(seg, nivel=0.08):
    r = np.random.default_rng(4)
    x = _paso_alto_rapido(r.standard_normal(int(seg * SR)).astype(np.float32), 3000)
    return (x / np.max(np.abs(x)) * nivel).astype(np.float32)


def volante(seg=1.2):
    """Volante de la puerta girando: chirrido metálico con trinquete."""
    r = np.random.default_rng(5)
    t = _t(seg)
    chirrido = np.sin(2 * np.pi * (700 + 120 * np.sin(2 * np.pi * 1.7 * t)) * t) * 0.15
    trinquete = np.zeros(len(t), np.float32)
    for k in np.arange(0, seg, 0.11):
        i = int(k * SR)
        n = min(2000, len(t) - i)
        trinquete[i:i + n] += r.standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / 250) * 0.5
    return ((chirrido + trinquete) * _env(len(t), 0.05, 0.2)).astype(np.float32)


def pasos(seg=2.0, ritmo=0.32):
    r = np.random.default_rng(6)
    x = np.zeros(int(seg * SR), np.float32)
    for k in np.arange(0.05, seg - 0.2, ritmo):
        i = int(k * SR)
        n = 6000
        g = r.standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / 900)
        x[i:i + n] += _paso_bajo_rapido(g, 1200)[: len(x) - i] * 1.5
    return x


def viento(seg):
    r = np.random.default_rng(7)
    t = _t(seg)
    x = _paso_bajo_rapido(r.standard_normal(len(t)).astype(np.float32), 500)
    x *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * t + 2)
    return (x / np.max(np.abs(x)) * 0.5).astype(np.float32)


def susurro(seg=1.5):
    r = np.random.default_rng(8)
    t = _t(seg)
    x = _paso_alto_rapido(r.standard_normal(len(t)).astype(np.float32), 1500)
    x *= np.abs(np.sin(2 * np.pi * 3.1 * t)) ** 2 * _env(len(t), 0.2, 0.4)
    return (x / np.max(np.abs(x)) * 0.35).astype(np.float32)


def golpe_grave():
    """Impacto sordo para los sustos (bajada de tono)."""
    t = _t(1.4)
    f = 70 * np.exp(-t * 2.2) + 28
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5)
    return (x * 0.95).astype(np.float32)


def clic():
    t = _t(0.03)
    return (np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 300) * 0.4).astype(np.float32)


def geiger(seg=2.0, ritmo=8.0, semilla=9):
    """Contador Geiger: chasquidos al azar; 'ritmo' = chasquidos por segundo (40+ = enloquecido)."""
    r = np.random.default_rng(semilla)
    x = np.zeros(int(seg * SR), np.float32)
    t = 0.0
    while t < seg - 0.01:
        t += r.exponential(1 / ritmo)
        i = int(t * SR)
        n = min(300, len(x) - i)
        if n > 0:
            x[i:i + n] += (r.standard_normal(n) * np.exp(-np.arange(n) / 40)).astype(np.float32) * r.uniform(0.5, 1)
    return x * 0.8


def geiger_loco(seg=2.5):
    return geiger(seg, ritmo=45, semilla=10)


def timbre(seg=2.5):
    """Teléfono antiguo de campana: dos campanillas a 20 Hz, a golpes de 0,4 s."""
    t = _t(seg)
    martillo = (np.sin(2 * np.pi * 20 * t) > 0).astype(np.float32)
    campana = np.sin(2 * np.pi * 1180 * t) + 0.6 * np.sin(2 * np.pi * 1610 * t) + 0.3 * np.sin(2 * np.pi * 2350 * t)
    on = ((t % 1.0) < 0.55).astype(np.float32)
    return (campana * martillo * on * 0.35).astype(np.float32)


def aranazo(seg=1.8):
    """Algo arañando el hormigón por debajo."""
    r = np.random.default_rng(12)
    t = _t(seg)
    x = _paso_alto_rapido(r.standard_normal(len(t)).astype(np.float32), 900)
    x *= (np.abs(np.sin(2 * np.pi * 2.2 * t)) ** 3) * _env(len(t), 0.1, 0.3)
    return (x / np.max(np.abs(x)) * 0.5).astype(np.float32)


def _tope(fn):
    """Ningún efecto pasa de 0,9 de pico (evita saturar la mezcla)."""
    def envuelto(*a, **k):
        x = fn(*a, **k)
        p = float(np.max(np.abs(x))) if len(x) else 0
        return x / p * 0.9 if p > 0.9 else x
    envuelto.__signature__ = __import__("inspect").signature(fn)
    return envuelto


BANCO_CRUDO = {"drone": drone, "alerta": alerta, "golpe_metal": golpe_metal, "clac_casete": clac_casete, "siseo": siseo,
         "volante": volante, "pasos": pasos, "viento": viento, "susurro": susurro, "golpe_grave": golpe_grave, "clic": clic,
         "geiger": geiger, "geiger_loco": geiger_loco, "timbre": timbre, "aranazo": aranazo}
BANCO ={k: _tope(f) for k, f in BANCO_CRUDO.items()}
