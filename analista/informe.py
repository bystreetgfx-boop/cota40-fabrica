"""Informe diario en HTML: se abre con doble clic, sin internet ni programas extra."""
from html import escape as e

from analisis import NOMBRE_CAT, NOMBRE_PLAT

ICONO = {"youtube": "▶", "instagram": "◎", "tiktok": "♪"}
COLOR_ALERTA = {"roja": "var(--rojo)", "amarilla": "var(--ambar)", "verde": "var(--verde)"}


def mini_grafica(serie, ancho=110, alto=28):
    pts = [(i, v) for i, v in enumerate(serie) if v is not None]
    if len(pts) < 2:
        return '<span class="tenue">—</span>'
    vals = [v for _, v in pts]
    lo, hi = min(vals), max(vals)
    rango = (hi - lo) or 1
    n = max(len(serie) - 1, 1)
    xy = " ".join(f"{i * ancho / n:.1f},{alto - 3 - (v - lo) * (alto - 6) / rango:.1f}" for i, v in pts)
    return (f'<svg width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" aria-hidden="true">'
            f'<polyline points="{xy}" fill="none" stroke="var(--acento)" stroke-width="1.6" stroke-linejoin="round"/></svg>')


def num(v, signo=False):
    if v is None:
        return '<span class="tenue">—</span>'
    return f"{v:+,}".replace(",", ".") if signo else f"{v:,}".replace(",", ".")


def generar(r, conclusion, origen, registro, destino):
    tarjetas = []
    for plat, d in r["plataformas"].items():
        dif = (d["seguidores"] - d["seguidores_antes"]) if d["seguidores"] is not None and d["seguidores_antes"] is not None else None
        tarjetas.append(f"""<div class="tarjeta"><div class="etq">{ICONO.get(plat, '•')} {e(NOMBRE_PLAT.get(plat, plat))} <span class="tenue">{e(d['usuario'] or '')}</span></div>
<div class="grande">{num(d['seguidores'])}</div><div class="tenue">seguidores {f'<b class="{"sube" if dif >= 0 else "baja"}">{num(dif, True)}</b>' if dif is not None else ''}</div>
<div class="linea">{num(d['vistas'])} vistas · {d['videos']} vídeos{f' · <b class="sube">{num(d["delta"], True)}</b> hoy' if d['delta'] else ''}</div></div>""")

    alertas = "".join(f'<li style="border-left-color:{COLOR_ALERTA[n]}">{e(t)}</li>' for n, t in r["alertas"]) or \
        '<li style="border-left-color:var(--tenue)">Sin alertas hoy.</li>'

    votos = []
    for vt in r["votaciones"]:
        pa = round(100 * vt["A"] / vt["total"]) if vt["total"] else 50
        plats = " · ".join(f"{p}: {c.get('A', 0)}A/{c.get('B', 0)}B" for p, c in vt["por_plataforma"].items())
        votos.append(f"""<div class="voto"><div class="vcab"><b>{e(vt['nombre'])}</b><span class="tenue">{vt['total']} votos · {vt['hoy']} hoy</span></div>
<div class="barra"><div class="ba" style="width:{pa}%">A {vt['A']}</div><div class="bb" style="width:{100 - pa}%">B {vt['B']}</div></div>
<div class="tenue peq">{e(plats)}</div></div>""")

    filas = "".join(f"""<tr><td>{ICONO.get(v['plataforma'], '•')}</td>
<td class="tit">{f'<a href="{e(v["enlace"])}">' if v['enlace'] else ''}{e(v['titulo'] or v['video_id'])}{'</a>' if v['enlace'] else ''}</td>
<td class="n">{num(v['vistas'])}</td><td class="n">{num(v['delta'], True)}</td>
<td class="n">{f"{v['retencion']:.0f}%" if v['retencion'] is not None else '<span class="tenue">—</span>'}</td>
<td class="n">{f"{v['engagement']}%" if v['engagement'] is not None else '<span class="tenue">—</span>'}</td>
<td class="n">{num(v['comentarios'])}</td><td>{mini_grafica(v['serie'])}</td></tr>""" for v in r["videos"])

    cats = "".join(f'<span class="chip">{e(NOMBRE_CAT.get(k, k))} <b>{n}</b></span>'
                   for k, n in sorted(r["categorias"].items(), key=lambda x: -x[1]))
    palabras = "".join(f'<span class="chip">{e(p)} <b>{n}</b></span>' for p, n in r["palabras"][:15])
    coms = "".join(f"""<li><span class="tag t-{e(c['categoria'] or 'otro')}">{e(NOMBRE_CAT.get(c['categoria'] or 'otro', ''))}{' ' + c['voto'] if c['voto'] else ''}</span>
<span class="tenue">{ICONO.get(c['plataforma'], '')} {e(c['autor'] or 'anónimo')} · {e((c['titulo'] or '')[:40])}</span><br>{e(c['texto'][:300])}</li>"""
                   for c in r["nuevos"][:60])

    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Analista del búnker · {r['hoy']}</title><style>
:root{{--fondo:#f4f3ef;--panel:#fff;--texto:#1d1d1b;--tenue:#77756e;--borde:#e2e0d9;--acento:#c2410c;--verde:#15803d;--rojo:#b91c1c;--ambar:#b45309;--a:#c2410c;--b:#334155}}
@media (prefers-color-scheme:dark){{:root{{--fondo:#121211;--panel:#1c1c1a;--texto:#ecebe6;--tenue:#94928a;--borde:#2e2d2a;--acento:#fb923c;--verde:#4ade80;--rojo:#f87171;--ambar:#fbbf24;--a:#ea580c;--b:#475569}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--fondo);color:var(--texto);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:28px 16px 60px}}h1{{font-size:22px;margin:0}}h2{{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--tenue);margin:34px 0 10px}}
.tenue{{color:var(--tenue)}}.peq{{font-size:12px}}a{{color:inherit}}
.rejilla{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}
.tarjeta,.caja,.voto{{background:var(--panel);border:1px solid var(--borde);border-radius:10px;padding:14px 16px}}
.etq{{font-weight:600}}.grande{{font-size:30px;font-weight:700;margin-top:6px;font-variant-numeric:tabular-nums}}.linea{{margin-top:8px;font-size:13px}}
.sube{{color:var(--verde)}}.baja{{color:var(--rojo)}}
.conclusion{{white-space:pre-wrap;background:var(--panel);border:1px solid var(--borde);border-left:4px solid var(--acento);border-radius:10px;padding:16px 18px}}
ul.alertas{{list-style:none;padding:0;margin:0;display:grid;gap:6px}}ul.alertas li{{background:var(--panel);border:1px solid var(--borde);border-left:4px solid;border-radius:8px;padding:9px 12px}}
.voto{{margin-bottom:10px}}.vcab{{display:flex;justify-content:space-between;margin-bottom:8px}}.barra{{display:flex;height:28px;border-radius:6px;overflow:hidden;font-weight:700;font-size:13px;color:#fff}}
.ba,.bb{{display:flex;align-items:center;padding:0 10px;min-width:44px}}.ba{{background:var(--a)}}.bb{{background:var(--b);justify-content:flex-end}}
.tabla{{overflow-x:auto;background:var(--panel);border:1px solid var(--borde);border-radius:10px}}table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--borde);text-align:left;white-space:nowrap}}th{{font-size:12px;color:var(--tenue);font-weight:600}}
td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}td.tit{{white-space:normal;min-width:220px}}tr:last-child td{{border-bottom:0}}
.chip{{display:inline-block;background:var(--panel);border:1px solid var(--borde);border-radius:99px;padding:3px 10px;margin:0 6px 6px 0;font-size:13px}}
ul.coms{{list-style:none;padding:0;margin:0;display:grid;gap:8px}}ul.coms li{{background:var(--panel);border:1px solid var(--borde);border-radius:8px;padding:10px 12px}}
.tag{{display:inline-block;font-size:11px;font-weight:700;border-radius:4px;padding:1px 6px;margin-right:6px;background:var(--borde)}}
.t-positivo{{color:var(--verde)}}.t-negativo,.t-queja_ia{{color:var(--rojo)}}.t-teoria,.t-peticion{{color:var(--ambar)}}.t-voto{{color:var(--acento)}}
pre{{font-size:12px;color:var(--tenue);white-space:pre-wrap}}
</style></head><body><main>
<h1>Analista del búnker</h1><div class="tenue">Informe del {r['hoy']} · {r['total_comentarios']} comentarios en los últimos 7 días · {len(r['nuevos'])} nuevos hoy</div>
<h2>Plataformas</h2><div class="rejilla">{''.join(tarjetas) or '<div class="caja tenue">Aún sin cuentas conectadas ni datos manuales.</div>'}</div>
<h2>Conclusiones del día <span style="text-transform:none;letter-spacing:0">· {e(origen)}</span></h2><div class="conclusion">{e(conclusion)}</div>
<h2>Alertas</h2><ul class="alertas">{alertas}</ul>
<h2>Votaciones</h2>{''.join(votos) or '<div class="caja tenue">Configura los episodios en config.json → votaciones.</div>'}
<h2>Vídeos</h2><div class="tabla"><table><thead><tr><th></th><th>Título</th><th class="n">Vistas</th><th class="n">Hoy</th><th class="n">Retención</th><th class="n">Interacción</th><th class="n">Coment.</th><th>Últimos 14 días</th></tr></thead>
<tbody>{filas or '<tr><td colspan="8" class="tenue">Sin vídeos todavía.</td></tr>'}</tbody></table></div>
<h2>Qué dicen</h2><div>{cats}</div><div style="margin-top:6px">{palabras}</div>
<h2>Comentarios nuevos de hoy</h2><ul class="coms">{coms or '<li class="tenue">Ninguno.</li>'}</ul>
<h2>Registro de la lectura</h2><pre>{e(chr(10).join(registro))}</pre>
</main></body></html>"""
    destino.write_text(html, encoding="utf-8")
    return destino
