"""Piezas de SEO que arma build.py: schema, página propia por caso, sitemap y llms.txt.

Todo sale de los mismos textos de content/ y de las placas de cases.py: no hay que editar nada acá
para sumar o cambiar un caso.
"""
import html as _html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = os.path.join(ROOT, 'public')
DIMS = json.load(open(os.path.join(ROOT, 'src', 'img_dims.json'), encoding='utf-8')) if os.path.exists(os.path.join(ROOT, 'src', 'img_dims.json')) else {}

# ── Datos del estudio ────────────────────────────────────────────────────────────
# El nombre del director creativo va solo en los datos para buscadores (schema y llms.txt), no en la página.
PERSONA = {'nombre': 'José Carrillo', 'cargo': 'Director creativo', 'id': 'jose-carrillo',
           'perfiles': ['https://www.linkedin.com/in/josecarrilloporraia', 'https://www.behance.net/JoseCarrillo']}
DESCRIPCION = ('Estudio de dirección creativa y producción visual con IA en Buenos Aires. Campañas, imágenes y videos '
               'para marcas de gastronomía, consumo y real estate.')
SERVICIOS = ['Fotografía de producto con IA', 'Fotos de comida y bebida con IA', 'Video y reels con IA',
             'Contenido para redes de restaurantes', 'Key visuals y campañas', 'Imagen para real estate', 'Packaging y branding']
REDES = ['https://www.instagram.com/porra_ia/', 'https://www.tiktok.com/@www.porra.studio',
         'https://www.behance.net/JoseCarrillo', 'https://www.linkedin.com/in/josecarrilloporraia']
# Otros nombres con los que aparece el estudio (Behance, IG, TikTok, presupuestos): ayudan a que buscadores y
# asistentes de IA entiendan que son la misma marca.
OTROS_NOMBRES = ['Porra Studio', 'Porra IA', 'PORRA ADV', 'PORRA Estudio Creativo con IA']
_SV_PATH = os.path.join(ROOT, 'content', 'servicios.json')
SV = json.load(open(_SV_PATH, encoding='utf-8')) if os.path.exists(_SV_PATH) else {'servicios': []}

# Origen del visitante para el CRM: UTM (source / medium / campaign / content) o, si no hay, el referrer.
# Se guarda una sola vez por pestaña, en la primera página que ve.
ORIGEN_JS = ("try{if(!sessionStorage.getItem('porra_origen')){const u=new URLSearchParams(location.search);"
             "sessionStorage.setItem('porra_origen',['utm_source','utm_medium','utm_campaign','utm_content'].map(k=>u.get(k))"
             ".filter(Boolean).join(' / ')||document.referrer||'directo')}}catch(e){}")


def persona_schema(site):
    return {'@type': 'Person', '@id': f'{site}/#{PERSONA["id"]}', 'name': PERSONA['nombre'], 'jobTitle': PERSONA['cargo'],
            'worksFor': {'@id': f'{site}/#estudio'}, 'sameAs': PERSONA['perfiles']}


def schema_home(site):
    return json.dumps({
        '@context': 'https://schema.org', '@type': 'ProfessionalService', '@id': f'{site}/#estudio',
        'name': 'PORRA', 'alternateName': OTROS_NOMBRES, 'url': f'{site}/', 'logo': f'{site}/favicon.png',
        'image': f'{site}/og-image.jpg', 'email': 'hola@porra.studio', 'description': DESCRIPCION,
        'address': {'@type': 'PostalAddress', 'addressLocality': 'Buenos Aires', 'addressCountry': 'AR'},
        'areaServed': ['Argentina', 'México', 'Estados Unidos'],
        'founder': persona_schema(site),
        'knowsAbout': ['Producción de contenido con IA', 'Fotografía de producto con IA', 'Fotografía gastronómica con IA',
                       'Video con IA para marcas', 'Reels para restaurantes', 'Dirección creativa', 'Dirección de arte',
                       'Imagen para real estate', 'Packaging y key visuals'],
        'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Servicios', 'itemListElement': [
            {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': sv['titulo'], 'url': f'{site}/servicios/{sv["id"]}'}}
            for sv in SV['servicios']]},
        'sameAs': REDES}, ensure_ascii=False)


# ── Optimización del HTML: WebP, medidas, alt ───────────────────────────────────
_IMG_REF = re.compile(r'(?P<pre>["\'(])(?P<path>/?assets/[^"\'()\s?]+?)\.(?:jpe?g|png)(?P<q>\?[^"\')\s]*)?(?=["\')])')

def webp(html):
    """Cambia assets/x.jpg|png por assets/x.webp donde existe la versión liviana."""
    def sub(m):
        p = m.group('path')
        if os.path.exists(os.path.join(PUBLIC, p.lstrip('/') + '.webp')):
            return f'{m.group("pre")}{p}.webp{m.group("q") or ""}'
        return m.group(0)
    return _IMG_REF.sub(sub, html)

_IMG_TAG = re.compile(r'<img\b[^>]*>')
_SRC = re.compile(r'\bsrc="(/?assets/[^"?]+)')

def medidas(html):
    """Agrega width/height a cada <img> de assets/ que no los tenga (evita saltos de diseño)."""
    def sub(m):
        tag = m.group(0)
        if ' width=' in tag or '/logo' in tag:  # los logos van con alto fijo por CSS: un width los estiraría
            return tag
        s = _SRC.search(tag)
        d = s and DIMS.get(s.group(1).lstrip('/'))
        return tag[:-1].rstrip('/').rstrip() + f' width="{d[0]}" height="{d[1]}">' if d else tag
    return _IMG_TAG.sub(sub, html)

def alts(fragment, texto):
    """Las imágenes de las placas no tenían texto alternativo: les pone el del caso, numerado."""
    n = [0]
    def sub(m):
        n[0] += 1
        return f'alt="{_html.escape(texto, quote=True)} · {n[0]}"'
    return re.sub(r'alt=""', sub, fragment)


def card_thumb(path):
    """Versión -card.webp (900 px) para las tarjetas del home, si existe."""
    base = os.path.splitext(path.split('?')[0])[0]
    return base + '-card.webp' if os.path.exists(os.path.join(PUBLIC, base + '-card.webp')) else None


# ── Textos por caso ─────────────────────────────────────────────────────────────
def plano(s):
    s = re.sub(r'<br\s*/?>', ' ', s or '')
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', _html.unescape(s)).strip()

def recortar(s, n=158):
    if len(s) <= n:
        return s
    corte = s[:n].rsplit(' ', 1)[0].rstrip(',;:·—-')
    return corte + '…'

def info_caso(cid, frag, titles, cards):
    card = cards.get(cid, {})
    titulo = plano(card.get('titulo') or titles[cid])
    bajada = plano(card.get('bajada', ''))
    cuerpo = re.search(r'<p class="body"[^>]*>(.*?)</p>', frag, re.S)
    texto = plano(cuerpo.group(1)) if cuerpo else ''
    if not texto or '[a confirmar]' in texto:
        texto = plano(card.get('descripcion', ''))
    if not texto:
        texto = f'{titulo}: {bajada}.' if bajada else titulo
    desc = plano(card['meta']) if card.get('meta') else texto if len(texto) >= 90 else (texto.rstrip('.') + '. Dirección creativa y producción visual de Porra, estudio en Buenos Aires.')
    cat = plano(card.get('categoria', '')).replace('Caso · ', '')
    anio = re.search(r'[Aa]ño</dt><dd>[^<]*?(20\d\d)', frag)
    img = card.get('imagen') or (re.search(r'src="(assets/[^"]+\.(?:jpe?g|png))"', frag) or [None, None])[1]
    return dict(id=cid, titulo=titulo, intro=None if cuerpo else texto, ficha=card.get('ficha'), bajada=bajada, cat=cat, pais=card.get('pais', ''), desc=recortar(desc),
                texto=texto, anio=anio.group(1) if anio else None, imagen=img)


# ── Página de caso ──────────────────────────────────────────────────────────────
CSS_PAGINA = '''
:root{--bg:#0b0b0b;--fg:#f3f3ef;--mut:#8f8f89;--line:#272725;--acc:#00d9ff;--pad:clamp(16px,2.6vw,40px)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--fg);font-family:"Inter Tight",Helvetica,Arial,sans-serif;font-size:16px;line-height:1.45;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.lbl{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--mut);font-weight:500}
.pill{display:inline-flex;align-items:center;gap:8px;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:9px 15px;font-size:14px;font-weight:500;transition:background .2s,color .2s,border-color .2s}
.pill:hover{background:#fff;color:#000;border-color:#fff}
.pill.solid{background:#fff;color:#000;border-color:#fff}.pill.solid:hover{background:var(--acc);border-color:var(--acc)}
.cp-h{position:sticky;top:0;z-index:5;display:flex;justify-content:space-between;align-items:center;gap:16px;padding:14px var(--pad);background:rgba(11,11,11,.92);border-bottom:1px solid var(--line);backdrop-filter:blur(6px)}
.cp-h img{height:28px;width:auto;display:block}.cp-h nav{display:flex;gap:8px}
.cp-intro{max-width:1400px;margin:0 auto;padding:clamp(40px,7vh,80px) var(--pad) clamp(28px,4vh,44px)}
.cp-intro .lbl a:hover{color:var(--fg)}
.cp-intro h1{margin-top:14px;font-size:clamp(34px,5.2vw,84px);font-weight:600;letter-spacing:-.018em;line-height:.95;text-transform:uppercase}
.cp-intro h1 span{display:block;margin-top:14px;font-size:clamp(17px,1.6vw,24px);font-weight:500;letter-spacing:-.005em;line-height:1.25;text-transform:none;color:var(--mut)}
.cp-txt{margin-top:22px;max-width:62ch;font-size:clamp(16px,1.2vw,19px);line-height:1.5;color:#cfcfca}
.cp-ficha{margin-top:26px;max-width:640px;display:grid;grid-template-columns:150px 1fr;border-top:1px solid var(--line)}
.cp-ficha dt,.cp-ficha dd{padding:10px 0;border-bottom:1px solid var(--line);font-size:14px}
.cp-ficha dt{color:var(--mut);text-transform:uppercase;letter-spacing:.1em;font-size:11px;padding-top:13px}
.cp-body{max-width:1400px;margin:0 auto}
.cp-body video.vmod{width:100%;display:block;background:#000}
.cp-next{max-width:1400px;margin:0 auto;display:flex;justify-content:space-between;gap:24px;padding:60px var(--pad);border-top:1px solid var(--line)}
.cp-next a{display:block;max-width:48%}.cp-next a:last-child{text-align:right}
.cp-next b{display:block;margin-top:8px;font-size:clamp(22px,3vw,44px);font-weight:600;letter-spacing:-.012em;line-height:1}
.cp-next a:hover b{color:var(--acc)}
.cp-cta{max-width:1400px;margin:0 auto;padding:clamp(50px,8vh,90px) var(--pad);border-top:1px solid var(--line);display:flex;justify-content:space-between;align-items:flex-end;gap:24px;flex-wrap:wrap}
.cp-cta h2{font-size:clamp(30px,4.4vw,70px);font-weight:600;letter-spacing:-.015em;line-height:.95;text-transform:uppercase;max-width:14ch}
.cp-cta p{color:var(--mut);margin-top:12px;max-width:52ch}
.cp-cta .acts{display:flex;gap:8px;flex-wrap:wrap}
.cp-f{max-width:1400px;margin:0 auto;display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;border-top:1px solid var(--line);padding:16px var(--pad) 28px;font-size:13px;color:var(--mut)}
.tbd{color:var(--tbd,#00d9ff)}
@media (max-width:600px){.cp-h .hide-m{display:none}.cp-next{flex-direction:column}.cp-next a{max-width:none}.cp-next a:last-child{text-align:left}}
'''

def pagina_caso(c, frag, prev, nxt, site, plates_css):
    url = f'{site}/trabajos/{c["id"]}'
    titulo_tag = f'{c["titulo"]} · {c["bajada"]} | Porra' if c['bajada'] else f'{c["titulo"]} | Porra'
    if len(titulo_tag) > 62 and c['bajada']:  # Google corta cerca de los 60
        titulo_tag = f'{c["titulo"]} · {c["bajada"].split(" · ")[0]} | Porra'
    og_img = f'{site}/{c["imagen"]}' if c['imagen'] else f'{site}/og-image.jpg'
    obra = {'@type': 'CreativeWork', '@id': f'{url}#trabajo', 'name': c['titulo'], 'headline': f'{c["titulo"]} · {c["bajada"]}'.strip(' ·'),
            'description': c['texto'], 'url': url, 'image': og_img, 'inLanguage': 'es',
            'creator': [{'@id': f'{site}/#estudio'}, {'@id': f'{site}/#{PERSONA["id"]}'}], 'publisher': {'@id': f'{site}/#estudio'}}
    if c['cat']:
        obra['genre'] = c['cat']
    if c['anio']:
        obra['dateCreated'] = c['anio']
    schema = {'@context': 'https://schema.org', '@graph': [
        obra,
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Porra', 'item': f'{site}/'},
            {'@type': 'ListItem', 'position': 2, 'name': c['titulo'], 'item': url}]},
        {'@type': 'ProfessionalService', '@id': f'{site}/#estudio', 'name': 'PORRA', 'url': f'{site}/', 'logo': f'{site}/favicon.png'},
        persona_schema(site)]}
    meta = ' · '.join(x for x in (c['cat'], c['pais']) if x)
    e = lambda s: _html.escape(s, quote=True)
    # La primera imagen (la portada) se carga ya; el resto, a medida que se baja
    first = [True]
    def lazy(m):
        tag = m.group(0)
        if first[0]:
            first[0] = False
            return tag.replace('<img ', '<img fetchpriority="high" ', 1).replace(' loading="lazy"', '')
        return tag if 'loading=' in tag or 'class="mark"' in tag else tag.replace('<img ', '<img loading="lazy" ', 1)
    cuerpo = re.sub(r'<img\b[^>]*>', lazy, frag)
    doc = f'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo_tag)}</title>
<meta name="description" content="{e(c['desc'])}">
<link rel="canonical" href="{url}">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="icon" type="image/png" sizes="512x512" href="/favicon.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#0b0b0b">
<meta property="og:type" content="article">
<meta property="og:site_name" content="PORRA">
<meta property="og:title" content="{e(titulo_tag)}">
<meta property="og:description" content="{e(c['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<style>
{plates_css}
{CSS_PAGINA}
</style>
</head>
<body>
<header class="cp-h">
  <a href="/" aria-label="Porra, inicio"><img src="assets/logo-white.png" alt="Porra"></a>
  <nav><a class="pill hide-m" href="/#trabajos">Todos los trabajos</a><a class="pill solid" href="/#contacto">Hablemos</a></nav>
</header>
<main>
  <div class="cp-intro">
    <p class="lbl"><a href="/#trabajos">Trabajos</a>{(' · ' + e(meta)) if meta else ''}</p>
    <h1>{e(c['titulo'])}{f'<span>{e(c["bajada"])}</span>' if c['bajada'] else ''}</h1>
    {f'<p class="cp-txt">{e(c["intro"])}</p>' if c.get('intro') else ''}
    {('<dl class="cp-ficha">' + ''.join(f'<dt>{e(k)}</dt><dd>{e(v)}</dd>' for k, v in c['ficha'].items()) + '</dl>') if c.get('ficha') and not c.get('cuerpo') else ''}
  </div>
  <article class="cp-body">
{cuerpo}
  </article>
  <nav class="cp-next" aria-label="Más casos">
    <a href="/trabajos/{prev['id']}"><span class="lbl">← Caso anterior</span><b>{e(prev['titulo'])}</b></a>
    <a href="/trabajos/{nxt['id']}"><span class="lbl">Siguiente caso →</span><b>{e(nxt['titulo'])}</b></a>
  </nav>
  <section class="cp-cta">
    <div><h2>¿Tenés un proyecto así?</h2><p>Dirección creativa senior y producción propia con IA: campañas, imágenes y videos listos para usar.</p></div>
    <div class="acts"><a class="pill solid" href="/#contacto">Escribinos →</a><a class="pill" href="mailto:hola@porra.studio">hola@porra.studio</a></div>
  </section>
</main>
<footer class="cp-f"><span>© 2026 Porra · Dirección creativa y producción visual con IA · Buenos Aires</span><span><a href="/">porra.studio</a></span></footer>
<script>try{{const k='porra_vistos',s=JSON.parse(sessionStorage.getItem(k)||'[]'),t={json.dumps(c['titulo'], ensure_ascii=False)};if(!s.includes(t)){{s.push(t);sessionStorage.setItem(k,JSON.stringify(s.slice(-20)))}}}}catch(e){{}}{ORIGEN_JS}</script>
</body>
</html>
'''
    # Rutas absolutas: la página vive en /trabajos/, no en la raíz
    doc = webp(doc)
    doc = medidas(doc)
    return re.sub(r'(["\'(])assets/', r'\1/assets/', doc)


def sitemap(site, ids):
    # Sin <lastmod>: el build no conoce la fecha real de cada página y Google ignora fechas que no son confiables.
    urls = [f'{site}/'] + [f'{site}/servicios/{sv["id"]}' for sv in SV['servicios']] + [f'{site}/trabajos/{i}' for i in ids]
    body = ''.join(f'<url><loc>{u}</loc></url>' for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'


def llms(site, casos):
    lineas = [
        '# PORRA', '',
        f'> Estudio de dirección creativa y producción visual con IA en Buenos Aires, dirigido por {PERSONA["nombre"]} '
        '(25 años en Ogilvy, Geometry y Hogarth-WPP). Campañas, imágenes y videos para marcas de gastronomía, consumo '
        'y real estate en Argentina, México y Estados Unidos.', '',
        'Porra combina dirección creativa senior con producción propia de imagen y video con IA. Entrega archivos finales '
        'para pauta, redes, punto de venta o impresión; la publicación y la compra de medios quedan del lado de la marca.', '',
        '## Servicios'] + [f'- [{sv["titulo"]}]({site}/servicios/{sv["id"]}): {sv["meta"]}' for sv in SV['servicios']] + [
        f'- {x}' for x in SERVICIOS if x not in [sv['titulo'] for sv in SV['servicios']]] + ['', '## Casos'] + [
        f'- [{c["titulo"]}]({site}/trabajos/{c["id"]}): {c["bajada"] or c["cat"]}' + (f' ({c["pais"]})' if c['pais'] and c['pais'] not in (c['bajada'] or '') else '') for c in casos] + [
        '', '## Contacto', f'- [Sitio]({site}/)', '- Email: hola@porra.studio',
        f'- [Llamada de diagnóstico]({site}/plan)',
        '- [Instagram](https://www.instagram.com/porra_ia/)', '- [TikTok](https://www.tiktok.com/@www.porra.studio)', '- [Behance](https://www.behance.net/JoseCarrillo)',
        '- [LinkedIn](https://www.linkedin.com/in/josecarrilloporraia)', '']
    return '\n'.join(lineas)


# ── Páginas de servicio (/servicios/<id>) y llamada de diagnóstico (/plan) ─────────
# Los textos salen de content/servicios.json.
CSS_EXTRA = """
.sv-sec{max-width:1400px;margin:0 auto;padding:clamp(36px,6vh,64px) var(--pad);border-top:1px solid var(--line)}
.sv-sec h2{font-size:clamp(22px,2.4vw,34px);font-weight:600;letter-spacing:-.01em;margin-bottom:22px}.sv-sec h2.lbl{font-size:12px;letter-spacing:.12em;font-weight:500;margin-bottom:14px}
.sv-list{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1px;background:var(--line);border:1px solid var(--line)}
.sv-list li{background:var(--bg);padding:20px;font-size:17px;line-height:1.4}
.sv-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:28px;list-style:none;counter-reset:s}
.sv-steps li{counter-increment:s;border-top:1px solid var(--line);padding-top:16px}
.sv-steps li::before{content:"0" counter(s);display:block;color:var(--acc);font-size:13px;letter-spacing:.1em;margin-bottom:10px}
.sv-steps b{display:block;font-size:19px;margin-bottom:6px}.sv-steps span{color:#cfcfca}
.sv-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:20px}
.sv-grid a{display:block}.sv-grid img{width:100%;height:auto!important;aspect-ratio:4/3;object-fit:cover;display:block;background:#161615}
.sv-grid b{display:block;margin-top:12px;font-size:18px}.sv-grid i{display:block;font-style:normal;color:var(--mut);font-size:14px;margin-top:4px}
.sv-grid a:hover b{color:var(--acc)}
.sv-faq details{max-width:80ch;border-top:1px solid var(--line);padding:16px 0}.sv-faq details:last-child{border-bottom:1px solid var(--line)}
.sv-faq summary{cursor:pointer;font-size:18px;font-weight:500}.sv-faq p{margin-top:10px;color:#cfcfca}
.sv-more{display:flex;flex-wrap:wrap;gap:8px}
.pl-form{max-width:760px;display:grid;grid-template-columns:1fr 1fr;gap:14px}
.pl-form label{display:flex;flex-direction:column;gap:6px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
.pl-form .full{grid-column:1/-1}
.pl-form input,.pl-form select,.pl-form textarea{font:inherit;font-size:16px;letter-spacing:0;text-transform:none;color:var(--fg);background:#141413;border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.pl-form .hp{position:absolute;left:-9999px}
.pl-form .send{grid-column:1/-1;display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.pl-form button{cursor:pointer;font:inherit}.pl-msg.ok{color:#7be0a0}.pl-msg.err{color:#ff8a7a}
@media (max-width:600px){.pl-form{grid-template-columns:1fr}}
"""

def _e(s):
    return _html.escape(s or '', quote=True)


def _shell(site, path, titulo, meta, schema, body, robots=None, og_img=None, plates_css=''):
    url = f'{site}{path}'
    og = og_img or f'{site}/og-image.jpg'
    return f'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)}</title>
<meta name="description" content="{_e(meta)}">
{f'<meta name="robots" content="{robots}">' if robots else ''}
<link rel="canonical" href="{url}">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="icon" type="image/png" sizes="512x512" href="/favicon.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#0b0b0b">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PORRA">
<meta property="og:title" content="{_e(titulo)}">
<meta property="og:description" content="{_e(meta)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<style>
{plates_css}
{CSS_PAGINA}
{CSS_EXTRA}
</style>
</head>
<body>
<header class="cp-h">
  <a href="/" aria-label="Porra, inicio"><img src="/assets/logo-white.png" alt="Porra" height="28"></a>
  <nav><a class="pill hide-m" href="/#trabajos">Trabajos</a><a class="pill solid" href="/plan">Hablemos</a></nav>
</header>
<main>
{body}
</main>
<footer class="cp-f"><span>© 2026 Porra · Dirección creativa y producción visual con IA · Buenos Aires</span><span><a href="/">porra.studio</a> · <a href="mailto:hola@porra.studio">hola@porra.studio</a></span></footer>
<script>{ORIGEN_JS}</script>
</body>
</html>
'''


def _grilla(ids, info):
    out = []
    for cid in ids:
        c = info.get(cid)
        if not c:
            continue
        img = c.get('imagen')
        thumb = card_thumb(img) if img else None
        src = '/' + (thumb or img) if img else ''
        alt = f"{c['titulo']} · {c['bajada']}".strip(' ·')
        out.append(f'<a href="/trabajos/{cid}">' + (f'<img loading="lazy" src="{src}" alt="{_e(alt)}">' if src else '')
                   + f'<b>{_e(c["titulo"])}</b><i>{_e(c["bajada"] or c["cat"])}</i></a>')
    return '<div class="sv-grid">' + ''.join(out) + '</div>'


def pagina_servicio(sv, info, site, plates_css=''):
    path = f'/servicios/{sv["id"]}'
    faq = sv['faq'] + [SV['comun']['faq_inicio']]
    otros = [x for x in SV['servicios'] if x['id'] != sv['id']]
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Service', '@id': f'{site}{path}#servicio', 'name': sv['titulo'], 'description': sv['meta'], 'url': f'{site}{path}',
         'serviceType': sv['titulo'], 'provider': {'@id': f'{site}/#estudio'}, 'areaServed': ['Argentina', 'México', 'Estados Unidos'],
         'inLanguage': 'es'},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Porra', 'item': f'{site}/'},
            {'@type': 'ListItem', 'position': 2, 'name': sv['titulo'], 'item': f'{site}{path}'}]},
        {'@type': 'ProfessionalService', '@id': f'{site}/#estudio', 'name': 'PORRA', 'url': f'{site}/', 'logo': f'{site}/favicon.png'}]}
    body = f'''  <div class="cp-intro">
    <p class="lbl"><a href="/">Porra</a> · Servicio</p>
    <h1>{_e(sv['titulo'])}<span>{_e(sv['bajada'])}</span></h1>
    <p class="cp-txt">{_e(sv['intro'])}</p>
  </div>
  <section class="sv-sec"><h2>Qué hacemos</h2><ul class="sv-list">{''.join(f'<li>{_e(x)}</li>' for x in sv['incluye'])}</ul></section>
  <section class="sv-sec"><h2>Casos</h2>{_grilla(sv['casos'], info)}</section>
  <section class="sv-sec"><h2>Cómo trabajamos</h2><ol class="sv-steps">{''.join(f'<li><b>{_e(t)}</b><span>{_e(d)}</span></li>' for t, d in SV['comun']['proceso'])}</ol></section>
  <section class="sv-sec sv-faq"><h2>Preguntas frecuentes</h2>{''.join(f'<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>' for q, a in faq)}</section>
  <section class="cp-cta">
    <div><h2>Armemos tu plan</h2><p>Una llamada de diagnóstico para ver tu marca y qué piezas te conviene producir.</p></div>
    <div class="acts"><a class="pill solid" href="/plan">Agendar llamada →</a><a class="pill" href="/#contacto">Escribinos</a></div>
  </section>
  <section class="sv-sec"><h2 class="lbl">Otros servicios</h2><div class="sv-more">{''.join(f'<a class="pill" href="/servicios/{o["id"]}">{_e(o["titulo"])}</a>' for o in otros)}</div></section>'''
    doc = _shell(site, path, sv['titulo_seo'], sv['meta'], schema, body, plates_css=plates_css)
    return medidas(webp(doc))


def pagina_plan(info, site, plates_css=''):
    pl = SV['plan']
    schema = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': pl['titulo'], 'url': f'{site}/plan',
              'description': pl['meta'], 'publisher': {'@id': f'{site}/#estudio'}}
    tipos = ['Campaña con IA', 'Contenido para redes', 'Imagen de producto / packaging', 'Video con IA', 'Branding / identidad',
             'Real estate', 'Todavía no sé']
    body = f'''  <div class="cp-intro">
    <p class="lbl">Plan</p>
    <h1>{_e(pl['titulo'])}<span>{_e(pl['bajada'])}</span></h1>
    <p class="cp-txt">{_e(pl['intro'])}</p>
  </div>
  <section class="sv-sec"><h2>Qué vemos en la llamada</h2><ol class="sv-steps">{''.join(f'<li><b>{_e(t)}</b><span>{_e(d)}</span></li>' for t, d in pl['puntos'])}</ol></section>
  <section class="sv-sec" id="agendar"><h2>Dejanos tus datos y te escribimos para coordinar</h2>
    <form id="planForm" class="pl-form" novalidate>
      <label>Nombre *<input name="nombre" required autocomplete="name"></label>
      <label>Mail *<input name="email" type="email" required autocomplete="email"></label>
      <label>WhatsApp<input name="telefono" autocomplete="tel" inputmode="tel"></label>
      <label>Marca / empresa<input name="empresa" autocomplete="organization"></label>
      <label>Instagram o web de la marca<input name="instagram" placeholder="@marca o marca.com"></label>
      <label>¿Qué necesitás?<select name="necesidad"><option value="">Elegí una opción</option>{''.join(f'<option>{_e(t)}</option>' for t in tipos)}</select></label>
      <label class="full">¿Qué querés lograr?<textarea name="mensaje" rows="3"></textarea></label>
      <label class="hp" aria-hidden="true">Web<input name="web" tabindex="-1" autocomplete="off"></label>
      <div class="send"><button type="submit" class="pill solid">Quiero mi llamada →</button><span class="pl-msg" id="plMsg" role="status"></span></div>
    </form>
  </section>
  <section class="sv-sec"><h2>Algunos trabajos</h2>{_grilla(pl['casos'], info)}</section>
  <section class="sv-sec"><h2 class="lbl">Servicios</h2><div class="sv-more">{''.join(f'<a class="pill" href="/servicios/{o["id"]}">{_e(o["titulo"])}</a>' for o in SV['servicios'])}</div></section>
<script>
(function(){{const f=document.getElementById('planForm'),m=document.getElementById('plMsg'),b=f.querySelector('button');
f.addEventListener('submit',async ev=>{{ev.preventDefault();const d=Object.fromEntries(new FormData(f).entries());
if(!d.nombre||!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(d.email)){{m.className='pl-msg err';m.textContent='Completá tu nombre y un mail válido.';return;}}
d.tipo='PLAN · llamada de diagnóstico'+(d.necesidad?' · '+d.necesidad:'');delete d.necesidad;
let o='';try{{o=sessionStorage.getItem('porra_origen')||''}}catch(e){{}}d.origen=o;d.pagina=location.href;
const u=new URLSearchParams(location.search);d.canal=u.get('utm_medium')==='dm'?'dm '+(u.get('utm_source')||''):'web';
try{{d.casos_vistos=JSON.parse(sessionStorage.getItem('porra_vistos')||'[]').join(', ')}}catch(e){{}}
b.disabled=true;m.className='pl-msg';m.textContent='Enviando…';
try{{const r=await fetch('/api/lead',{{method:'POST',headers:{{'content-type':'application/json'}},body:JSON.stringify(d)}});const j=await r.json();
if(!r.ok||!j.ok)throw new Error(j.error||'Error');f.reset();m.className='pl-msg ok';m.textContent='¡Listo! Recibimos tus datos y te escribimos para coordinar la llamada.';}}
catch(err){{m.className='pl-msg err';m.innerHTML='No se pudo enviar. Escribinos a <a href="mailto:hola@porra.studio" style="text-decoration:underline">hola@porra.studio</a>.';}}
b.disabled=false;}});}})();
</script>'''
    doc = _shell(site, '/plan', pl['titulo_seo'], pl['meta'], schema, body, robots='noindex, follow', plates_css=plates_css)
    return medidas(webp(doc))
