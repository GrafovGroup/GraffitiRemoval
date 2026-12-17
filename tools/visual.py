#!/usr/bin/env python3
"""Read-only Chrome reference capture. Run against the live site ONLY while authorized.
Install playwright and Chrome first. To keep previous work safe, use a fresh checkout
and remove the previous reference images there before recapturing. --index works offline.
"""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import json
import argparse
import time

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / 'recovery/reference'
DOM = ROOT / 'archive/rendered'
WORK = ROOT / '.work' / 'visual-prep'
ORIGIN = 'https://graffitiremoval.ca'
DEVICES = {'desktop': (1600,1000), 'mobile': (390,844)}
# Explicit template samples. The right two fields are examples in each language.
# A dash means that the other locale has no equivalent page in this group.
PLAN = """
home / /fr
contact /contact /fr/nous-joindre
quote-preset /contact?jobType=one-time-removal&surface=brick&method=chemical&sqft=20&province=ON&estimate=%24150-%24176 /fr/nous-joindre?jobType=one-time-removal&surface=brick&method=chemical&sqft=20&province=ON&estimate=%24150-%24176
quote-emergency-removal /contact?jobType=emergency-removal /fr/nous-joindre?jobType=emergency-removal
quote-one-time-removal /contact?jobType=one-time-removal /fr/nous-joindre?jobType=one-time-removal
quote-recurring-management /contact?jobType=recurring-management /fr/nous-joindre?jobType=recurring-management
quote-coating-install /contact?jobType=coating-install /fr/nous-joindre?jobType=coating-install
quote-property-manager-bulk /contact?jobType=property-manager-bulk /fr/nous-joindre?jobType=property-manager-bulk
quote-municipal-rfp /contact?jobType=municipal-rfp /fr/nous-joindre?jobType=municipal-rfp
quote-heritage /contact?jobType=heritage /fr/nous-joindre?jobType=heritage
quote-other /contact?jobType=other /fr/nous-joindre?jobType=other
quote-preset-laser /contact?jobType=emergency-removal&surface=stone&method=laser&sqft=125&province=BC&estimate=%241%2C800-%244%2C500&emergency=1 /fr/nous-joindre?jobType=emergency-removal&surface=stone&method=laser&sqft=125&province=BC&estimate=%241%C2%A0800-%244%C2%A0500&emergency=1
quote-preset-laser-comma - /fr/nous-joindre?jobType=emergency-removal&surface=stone&method=laser&sqft=125&province=BC&estimate=%241%2C800-%244%2C500&emergency=1
quote-preset-paint-over /contact?jobType=emergency-removal&surface=stone&method=paint-over&sqft=125&province=BC&estimate=%24225-%24900&emergency=1 /fr/nous-joindre?jobType=emergency-removal&surface=stone&method=paint-over&sqft=125&province=BC&estimate=%24225-%24900&emergency=1
faq /faq /fr/faq
methods /products /fr/produits
sectors /industries /fr/secteurs
cities /cities /fr/villes
blog /blog /fr/blogue
about /about /fr/a-propos
privacy /privacy /fr/confidentialite
terms /terms /fr/conditions
pressure-washing /pressure-washing /fr/lavage-a-pression
chemical-removal /chemical-removal /fr/enlevement-chimique
sandblasting /sandblasting /fr/sablage
paint-over /paint-over /fr/recouvrement-peinture
laser-removal /laser-removal /fr/enlevement-laser
anti-graffiti-coatings /anti-graffiti-coatings /fr/revetements-anti-graffiti
emergency-removal /emergency-removal /fr/enlevement-urgence
graffiti-management /graffiti-management /fr/gestion-graffitis
heritage-building-removal /heritage-building-removal /fr/enlevement-batiments-patrimoniaux
graffiti-prevention /graffiti-prevention /fr/prevention-graffitis
commercial-graffiti-removal /commercial-graffiti-removal /fr/enlevement-graffiti-commercial
municipal-graffiti-removal /municipal-graffiti-removal /fr/enlevement-graffiti-municipal
residential-graffiti-removal /residential-graffiti-removal /fr/enlevement-graffiti-residentiel
retail-graffiti-removal /retail-graffiti-removal /fr/enlevement-graffiti-commerce
school-graffiti-removal /school-graffiti-removal /fr/enlevement-graffiti-ecoles
transit-graffiti-removal /transit-graffiti-removal /fr/enlevement-graffiti-transport
heritage-building-graffiti-removal /heritage-building-graffiti-removal /fr/enlevement-graffiti-patrimoine
warehouse-graffiti-removal /warehouse-graffiti-removal /fr/enlevement-graffiti-entrepots
hospital-graffiti-removal /hospital-graffiti-removal /fr/enlevement-graffiti-hopital
hotel-graffiti-removal /hotel-graffiti-removal /fr/enlevement-graffiti-hotel
alberta /alberta /fr/alberta
british-columbia /british-columbia /fr/british-columbia
manitoba /manitoba /fr/manitoba
new-brunswick /new-brunswick /fr/new-brunswick
newfoundland-and-labrador /newfoundland-and-labrador /fr/newfoundland-and-labrador
nova-scotia /nova-scotia /fr/nova-scotia
ontario /ontario /fr/ontario
prince-edward-island /prince-edward-island /fr/prince-edward-island
quebec /quebec /fr/quebec
saskatchewan /saskatchewan /fr/saskatchewan
yukon /yukon /fr/yukon
toronto /toronto /fr/toronto
vancouver /vancouver /fr/vancouver
montreal /montreal /fr/montreal
quebec-city /quebec-city /fr/quebec-city
edmonton /edmonton /fr/edmonton
halifax /halifax /fr/halifax
whitehorse /whitehorse /fr/whitehorse
graffiti-removal-cost /graffiti-removal-cost /fr/cout-enlevement-graffiti
best-graffiti-remover /best-graffiti-remover /fr/meilleur-nettoyant-graffiti
remove-graffiti-from-brick /remove-graffiti-from-brick /fr/enlever-graffiti-brique
remove-spray-paint-from-concrete /remove-spray-paint-from-concrete /fr/enlever-peinture-aerosol-beton
graffiti-removal-near-me /graffiti-removal-near-me /fr/enlevement-graffiti-pres-de-moi
anti-graffiti-paint /anti-graffiti-paint /fr/peinture-anti-graffiti
remove-spray-paint-from-metal /remove-spray-paint-from-metal /fr/enlever-peinture-aerosol-metal
graffiti-removal-company /graffiti-removal-company /fr/entreprise-enlevement-graffiti
graffiti-laws-canada /graffiti-laws-canada /fr/lois-graffiti-canada
graffiti-prevention-tips /graffiti-prevention-tips /fr/conseils-prevention-graffiti
remove-graffiti-from-wood /remove-graffiti-from-wood /fr/enlever-graffiti-bois
remove-graffiti-from-glass /remove-graffiti-from-glass /fr/enlever-graffiti-verre
remove-graffiti-from-stone /remove-graffiti-from-stone /fr/enlever-graffiti-pierre
remove-graffiti-from-stucco /remove-graffiti-from-stucco /fr/enlever-graffiti-stuc
graffiti-cleanup /graffiti-cleanup /fr/nettoyage-graffiti
graffiti-buffer /graffiti-buffer /fr/effaceur-graffiti
municipal-graffiti-removal-contracts /municipal-graffiti-removal-contracts /fr/contrats-enlevement-graffitis-municipaux
property-manager-graffiti-removal /property-manager-graffiti-removal /fr/gestionnaire-immobilier-enlevement-graffiti
methods-compared /blog/graffiti-removal-methods-compared /fr/blogue/methodes-enlevement-graffiti-comparees
bylaws /blog/graffiti-bylaws-canada-guide /fr/blogue/reglements-graffiti-canada-guide
coatings-guide /blog/anti-graffiti-coatings-complete-guide /fr/blogue/guide-complet-revetements-anti-graffiti
sherwin-williams-review /blog/sherwin-williams-anti-graffiti-coating-review-canada /fr/blogue/revue-revetement-anti-graffiti-sherwin-williams-canada
buyers-guide /blog/best-graffiti-removers-canada-buyers-guide-2026 /fr/blogue/meilleurs-nettoyants-graffitis-canada-guide-acheteur-2026
local-pressure-washing /toronto/pressure-washing /fr/toronto/lavage-a-pression
local-chemical-removal /edmonton/chemical-removal /fr/edmonton/enlevement-chimique
local-sandblasting /montreal/sandblasting /fr/montreal/sablage
local-paint-over /vancouver/paint-over /fr/vancouver/recouvrement-peinture
local-laser-removal /toronto/laser-removal /fr/toronto/enlevement-laser
local-anti-graffiti-coatings /calgary/anti-graffiti-coatings /fr/calgary/revetements-anti-graffiti
local-emergency-removal /saskatoon/emergency-removal /fr/saskatoon/enlevement-urgence
local-graffiti-management /montreal/graffiti-management /fr/montreal/gestion-graffitis
local-heritage-building-removal /halifax/heritage-building-removal /fr/halifax/enlevement-batiments-patrimoniaux
local-graffiti-prevention /whitehorse/graffiti-prevention /fr/whitehorse/prevention-graffitis
local-commercial-graffiti-removal /burnaby/commercial-graffiti-removal /fr/burnaby/enlevement-graffiti-commercial
local-municipal-graffiti-removal /toronto/municipal-graffiti-removal /fr/toronto/enlevement-graffiti-municipal
local-residential-graffiti-removal /quebec-city/residential-graffiti-removal /fr/quebec-city/enlevement-graffiti-residentiel
local-retail-graffiti-removal /north-york/retail-graffiti-removal /fr/north-york/enlevement-graffiti-commerce
local-school-graffiti-removal /vancouver/school-graffiti-removal /fr/vancouver/enlevement-graffiti-ecoles
local-transit-graffiti-removal /fredericton/transit-graffiti-removal /fr/fredericton/enlevement-graffiti-transport
local-heritage-building-graffiti-removal /longueuil/heritage-building-graffiti-removal /fr/longueuil/enlevement-graffiti-patrimoine
local-warehouse-graffiti-removal /calgary/warehouse-graffiti-removal /fr/calgary/enlevement-graffiti-entrepots
local-hospital-graffiti-removal /montreal/hospital-graffiti-removal /fr/montreal/enlevement-graffiti-hopital
local-hotel-graffiti-removal /toronto/hotel-graffiti-removal /fr/toronto/enlevement-graffiti-hotel
error /404 /fr/404
ottawa /ottawa /fr/ottawa
mississauga /mississauga /fr/mississauga
hamilton /hamilton /fr/hamilton
london /london /fr/london
kitchener /kitchener /fr/kitchener
brampton /brampton /fr/brampton
markham /markham /fr/markham
vaughan /vaughan /fr/vaughan
windsor /windsor /fr/windsor
oshawa /oshawa /fr/oshawa
barrie /barrie /fr/barrie
guelph /guelph /fr/guelph
surrey /surrey /fr/surrey
burnaby /burnaby /fr/burnaby
victoria /victoria /fr/victoria
kelowna /kelowna /fr/kelowna
abbotsford /abbotsford /fr/abbotsford
nanaimo /nanaimo /fr/nanaimo
laval /laval /fr/laval
gatineau /gatineau /fr/gatineau
longueuil /longueuil /fr/longueuil
calgary /calgary /fr/calgary
red-deer /red-deer /fr/red-deer
lethbridge /lethbridge /fr/lethbridge
winnipeg /winnipeg /fr/winnipeg
saskatoon /saskatoon /fr/saskatoon
regina /regina /fr/regina
fredericton /fredericton /fr/fredericton
moncton /moncton /fr/moncton
saint-john /saint-john /fr/saint-john
charlottetown /charlottetown /fr/charlottetown
st-johns /st-johns /fr/st-johns
thunder-bay /thunder-bay /fr/thunder-bay
sudbury /sudbury /fr/sudbury
cambridge /cambridge /fr/cambridge
scarborough /scarborough /fr/scarborough
etobicoke /etobicoke /fr/etobicoke
north-york /north-york /fr/north-york
richmond /richmond /fr/richmond
coquitlam /coquitlam /fr/coquitlam
sherbrooke /sherbrooke /fr/sherbrooke
trois-rivieres /trois-rivieres /fr/trois-rivieres
brandon /brandon /fr/brandon
barrie-sandblasting /barrie/sandblasting /fr/barrie/sablage
vancouver-anti-graffiti-coatings /vancouver/anti-graffiti-coatings /fr/vancouver/revetements-anti-graffiti
victoria-sandblasting /victoria/sandblasting /fr/victoria/sablage
abbotsford-laser-removal /abbotsford/laser-removal /fr/abbotsford/enlevement-laser
gatineau-sandblasting /gatineau/sandblasting /fr/gatineau/sablage
longueuil-graffiti-prevention /longueuil/graffiti-prevention /fr/longueuil/prevention-graffitis
calgary-sandblasting /calgary/sandblasting /fr/calgary/sablage
calgary-paint-over /calgary/paint-over /fr/calgary/recouvrement-peinture
edmonton-pressure-washing /edmonton/pressure-washing /fr/edmonton/lavage-a-pression
edmonton-anti-graffiti-coatings /edmonton/anti-graffiti-coatings /fr/edmonton/revetements-anti-graffiti
saskatoon-graffiti-management /saskatoon/graffiti-management /fr/saskatoon/gestion-graffitis
saskatoon-graffiti-prevention /saskatoon/graffiti-prevention /fr/saskatoon/prevention-graffitis
regina-sandblasting /regina/sandblasting /fr/regina/sablage
moncton-emergency-removal /moncton/emergency-removal /fr/moncton/enlevement-urgence
st-johns-sandblasting /st-johns/sandblasting /fr/st-johns/sablage
st-johns-laser-removal /st-johns/laser-removal /fr/st-johns/enlevement-laser
st-johns-emergency-removal /st-johns/emergency-removal /fr/st-johns/enlevement-urgence
sudbury-graffiti-prevention /sudbury/graffiti-prevention /fr/sudbury/prevention-graffitis
scarborough-pressure-washing /scarborough/pressure-washing /fr/scarborough/lavage-a-pression
north-york-pressure-washing /north-york/pressure-washing /fr/north-york/lavage-a-pression
north-york-paint-over /north-york/paint-over /fr/north-york/recouvrement-peinture
north-york-anti-graffiti-coatings /north-york/anti-graffiti-coatings /fr/north-york/revetements-anti-graffiti
richmond-pressure-washing /richmond/pressure-washing /fr/richmond/lavage-a-pression
whitehorse-sandblasting /whitehorse/sandblasting /fr/whitehorse/sablage
saskatoon-municipal-graffiti-removal /saskatoon/municipal-graffiti-removal /fr/saskatoon/enlevement-graffiti-municipal
thunder-bay-municipal-graffiti-removal /thunder-bay/municipal-graffiti-removal /fr/thunder-bay/enlevement-graffiti-municipal
quebec-city-laser-removal /quebec-city/laser-removal /fr/quebec-city/enlevement-laser
longueuil-sandblasting /longueuil/sandblasting /fr/longueuil/sablage
longueuil-laser-removal /longueuil/laser-removal /fr/longueuil/enlevement-laser
longueuil-graffiti-management /longueuil/graffiti-management /fr/longueuil/gestion-graffitis
montreal-heritage-building-graffiti-removal /montreal/heritage-building-graffiti-removal /fr/montreal/enlevement-graffiti-patrimoine
alternate-methods-compared - /fr/blogue/graffiti-removal-methods-compared
alternate-bylaws - /fr/blogue/graffiti-bylaws-canada-guide
alternate-coatings-guide - /fr/blogue/anti-graffiti-coatings-complete-guide
alternate-sherwin-williams-review - /fr/blogue/sherwin-williams-anti-graffiti-coating-review-canada
alternate-buyers-guide - /fr/blogue/best-graffiti-removers-canada-buyers-guide-2026
alternate-toronto-pressure-washing /toronto/lavage-a-pression /fr/toronto/pressure-washing
alternate-toronto-commercial /toronto/enlevement-graffiti-commercial /fr/toronto/commercial-graffiti-removal
"""

MEASURE = """() => {
 const vals = el => {
  const {x,y,width,height} = el.getBoundingClientRect(), s=getComputedStyle(el);
  return {x,y,width,height,...Object.fromEntries(
   ['fontFamily','fontSize','fontWeight','lineHeight','letterSpacing','color',
    'backgroundColor','backgroundImage','borderRadius','padding','margin','gap',
    'display','position','maxWidth','gridTemplateColumns','textTransform']
    .map(k => [k, k==='backgroundImage' && s[k].includes('data:') ? '(embedded)' : s[k]]))};
 };
 const components = ['body','header','header nav','header nav > div','header nav svg',
   'header [aria-controls=header-dropdown]','header button[aria-label]:not([aria-controls])','header nav + div',
   'header a[href^="tel"]','main','section','section:first-of-type > div','section:first-of-type img',
   'section:nth-of-type(2)','section:nth-of-type(2) .grid','section a.group',
   'section a[href$="/contact"]','h1','h2','h3','p','.eyebrow','.btn-primary','img','main button[aria-expanded]','form','form label',
   'input[type=text]','input[type=tel]','input[type=number]','input[type=checkbox]','iframe','button[type=submit]',
   'select','textarea','article','table','table th','table td','footer','footer > div','footer .grid'];
 return {scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,
         components:Object.fromEntries(components.filter(k=>document.querySelector(k))
           .map(k=>[k,vals(document.querySelector(k))]))}
}"""
LINKS = """() => ({
 links:[...document.querySelectorAll('a[href],area[href]')].map(x=>x.href).filter(u=>typeof u==='string'),
 renderedAssets:[...document.querySelectorAll('[src],link[href],video[poster]')].flatMap(x=>[x.src,x.currentSrc,x.href,x.poster]).filter(u=>typeof u==='string' && u.startsWith('http'))
})"""
# Trigger the production IntersectionObserver reveals by actually traversing the page.
# Keep source markup unchanged.
SETTLE = """async()=> {
  const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
  const images=[...document.images];
  const original=images.map(i=>i.getAttribute('loading'));
  const problems=[];
  await Promise.all(images.map(async (img,j)=>{
    img.loading='eager';
    try{await img.decode()}catch{}
    if(!img.complete||!img.naturalWidth)problems.push(img.currentSrc||img.src);
    if(original[j]===null)img.removeAttribute('loading');else img.setAttribute('loading',original[j]);
  }));
  await document.fonts.ready;
  for(let y=0;y<document.documentElement.scrollHeight;y+=innerHeight*.65) {
    window.scrollTo({top:y,behavior:'instant'});
    await frame(); await frame();
  }
  window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'});
  await frame(); await frame();
  window.scrollTo({top:0,behavior:'instant'});
  const hidden=()=>Array.from(document.querySelectorAll('[style*="opacity"]'))
    .filter(el=>getComputedStyle(el).opacity<.99 && el.style.transform && el.getBoundingClientRect().height>0 && el.textContent.trim());
  await pause(390);
  for(let tries=0;tries<25 && hidden().length;tries++)await pause(100);
  await document.fonts.ready;
  await frame();await frame();
  return {problems,hidden:hidden().map(el=>el.textContent.trim().slice(0,50))};
}"""
def save(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')

def states(page,example,device,w,h,photo):
    """Apply the same non-submitting UI actions for live and local screenshots."""
    def center(selector,idx=0):
        target=page.locator(selector).nth(idx)
        target.evaluate("x=>x.scrollIntoView({block:'center',behavior:'instant'})")
        page.wait_for_timeout(150)
        return target
    if example=='home':
        if device=='desktop':
            page.locator('header a').first.hover()
            photo('brand','Animated logo hover')
            for i,title in enumerate(['Methods','Sectors','Cities']):
                item=page.locator('header [aria-controls=header-dropdown]').nth(i)
                item.hover()
                page.locator('#header-dropdown').wait_for(state='visible')
                photo('nav-'+title.lower(),title+' dropdown')
            page.mouse.move(1,h-1)
        else:
            nav=page.locator('header button[aria-label]:not([aria-controls])')
            nav.click()
            photo('nav','Mobile navigation')
            nav.click()
            page.wait_for_timeout(480)
        center('#compare')
        photo('compare','Scrolled header and method comparison')
        if device=='desktop':
            card='main section a.group'
            center(card).hover()
            photo('hover','Quote button hover')
            page.mouse.move(1,h-1)
        page.evaluate("window.scrollTo({top:document.body.scrollHeight,behavior:'instant'})")
        photo('footer','Footer and fixed header')
    if example in ('home','faq','local-pressure-washing','local-commercial-graffiti-removal','graffiti-removal-cost','commercial-graffiti-removal','pressure-washing'):
        faq='main button[aria-expanded]'
        if page.locator(faq).count()>1:
            center(faq,1).click()
            page.wait_for_timeout(360)
            center(faq,1)
            photo('answer','Second answer opened')
            center(faq,1).click()
            photo('closed','Second answer closed')
    if example=='graffiti-removal-cost':
        number='input[type=number]'
        estimate='main a[href*="jobType="]'
        center(number)
        photo('calculator','Default cost estimate')
        page.locator('main select').first.select_option('stone')
        page.locator('main select').nth(1).select_option('laser')
        page.locator(number).fill('125')
        page.locator('main select').nth(2).select_option('BC')
        page.locator('main input[type=checkbox]').check()
        center(number)
        photo('urgent','Urgent laser removal on 125 sq ft of stone')
        center(estimate)
        photo('price','Emergency estimate and quote link')
        page.locator('main select').nth(1).select_option('paint-over')
        center(number)
        photo('tip','Alternate method recommendation')
    if example.startswith('quote-preset'):
        center('#message')
        photo('prefilled','Quote form opened from '+{'quote-preset':'default cost estimate',
              'quote-preset-laser-comma':'alternate number format',
              'quote-preset-laser':'urgent laser estimate','quote-preset-paint-over':'urgent paint-over estimate'}[example])
    if example=='contact':
        center('#jobType').focus()
        photo('focus','Quote form and focused service selector')
        page.locator('#jobType').select_option('emergency-removal')
        page.locator('#propertyType').select_option('commercial')
        page.locator('#timeline').select_option('same-day')
        center('#propertyType').focus()
        photo('selected','Quote choices for an urgent commercial job')
        center('#message').focus()
        photo('message','Focused quote message')

def capture(args):
    from playwright.sync_api import sync_playwright
    for d in [WORK/'visual',REF/'images', DOM]:
        d.mkdir(parents=True,exist_ok=True)
    cache={}
    # Optional shared subresource cache. Always request each document directly.
    # Only use a checked, local public archive, and negotiate AVIF for Chrome.
    disk={}
    if args.archive_assets:
        for file in ['responses','representations']:
            for entry in map(json.loads,(ROOT/'archive'/(file+'.jsonl')).read_text(encoding='utf-8').splitlines()):
                if entry['status']!=200:continue
                if entry.get('kind')=='asset' or entry.get('mode')=='browser':
                    disk[entry['url']]=entry
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome',args=['--disable-background-networking','--no-first-run'])
        for line in PLAN.strip().splitlines():
            example,en,fr = line.split()
            if args.only and example not in args.only: continue
            for lang,path in [('en',en),('fr',fr)]:
                if path=='-' or (args.lang and args.lang!=lang): continue
                for device,(w,h) in DEVICES.items():
                    if args.device and args.device!=device: continue
                    name=f'{example}-{lang}-{device}'
                    log = WORK/'visual'/(name+'.json')
                    if log.exists() and not args.repeat: continue
                    if (REF/'images'/(name+'.jpg')).exists() and not args.repeat:
                        raise SystemExit(f'{name} already captured. Preserve it before using --repeat.')
                    print(name, path, flush=True)
                    ctx=browser.new_context(viewport={'width':w,'height':h},locale=lang+'-CA',
                          timezone_id='America/Toronto',service_workers='block',
                          is_mobile=device=='mobile',has_touch=device=='mobile',reduced_motion='reduce')
                    activity={k:set() for k in ('requests','blocked','links','renderedAssets')}
                    errors=[]
                    disk_urls=set()
                    def guard(route):
                        req=route.request
                        u=urlsplit(req.url)
                        if '_rsc=' in u.query or 'next-router-prefetch' in req.headers or req.headers.get('purpose')=='prefetch':
                            return route.abort('blockedbyclient')
                        if (req.method!='GET' or u.hostname!='graffitiremoval.ca' or u.scheme!='https' or
                            u.path.startswith(('/admin','/api')) or req.resource_type not in
                              ('document','script','stylesheet','font','image','media','manifest','other')):
                            activity['blocked'].add(req.url)
                            if req.resource_type=='document' and u.hostname=='maps.google.com':
                                return route.fulfill(status=200,content_type='text/html',body='<!doctype html><title>Offline</title>')
                            return route.abort('blockedbyclient')
                        activity['requests'].add(req.url)
                        if req.resource_type=='document':
                            if req.url!=ORIGIN+path: return route.abort('blockedbyclient')
                            return route.continue_()
                        if req.url in disk:
                            disk_urls.add(req.url)
                            if req.url not in cache:
                                import hashlib
                                entry=disk[req.url]
                                src=(ROOT/entry['path']).resolve()
                                if not src.is_relative_to(ROOT):raise ValueError('Unexpected asset location')
                                raw=src.read_bytes()
                                if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('Asset integrity check failed')
                                cache[req.url]=dict(status=entry['status'],body=raw,content_type=entry['mime'])
                        if req.url not in cache:
                            # Same-session subresource cache. Preserve browser image negotiation.
                            time.sleep(.16)
                            result=route.fetch(max_redirects=0,headers={k:v for k,v in req.headers.items() if k!='range'},timeout=24000)
                            if result.status in (403,429): raise SystemExit('Pause on restriction')
                            cache[req.url]=dict(status=result.status,body=result.body(),content_type=result.headers.get('content-type','application/octet-stream'))
                            result.dispose()
                        return route.fulfill(**cache[req.url])
                    ctx.route('**/*',guard)
                    page=ctx.new_page()
                    page.set_default_timeout(5000)
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.on('response',lambda r:errors.append([r.status,r.url]) if r.status>=400 and not (r.status==404 and example=='error' and r.url==ORIGIN+path) else None)
                    records=[]
                    source_hash={}
                    def photo(state='',label='Full page',full=False,motion='reduce'):
                        slug = (example+('-'+state if state else '')+'-'+lang+'-'+device)
                        if state:
                            page.wait_for_timeout(460)
                        for key,values in page.evaluate(LINKS).items():activity[key].update(values)
                        file='images/'+slug+'.jpg'
                        raw = page.screenshot(type='jpeg',quality=91,full_page=full,timeout=30000)
                        # Read JPG SOF0 information from the Chrome export.
                        pos=max(raw.find(b'\xff\xc0'),raw.find(b'\xff\xc2'))
                        h2,w2=[int.from_bytes(raw[pos+i:pos+i+2],'big') for i in [5,7]]
                        extent=w2
                        if full and w2>w:
                            # Retain the intended viewport if a wide price block overflows.
                            # Recapture at native viewport width and full document height.
                            raw=page.screenshot(type='jpeg',quality=91,full_page=True,clip=dict(x=0,y=0,width=w,height=h2),timeout=30000)
                            pos=max(raw.find(b'\xff\xc0'),raw.find(b'\xff\xc2'))
                            h2,w2=[int.from_bytes(raw[pos+i:pos+i+2],'big') for i in [5,7]]
                        (REF/file).write_bytes(raw)
                        records.append(dict(example=example,language=lang,device=device,viewport=[w,h],
                           url=ORIGIN+path,finalUrl=page.url,status=response.status,title=page.title(),
                           captured=datetime.now(timezone.utc).isoformat(),chrome=browser.version,
                           state=state,description=label,fullPage=full,motion=motion,
                           image=file,width=w2,height=h2,chromeExtent=extent,scrollY=page.evaluate('scrollY')))
                    try:
                        response=page.goto(ORIGIN+path,wait_until='load',timeout=35000)
                        if response.status>=400 and example!='error':
                            print('STATUS',response.status,flush=True)
                            if response.status in (403,429): raise SystemExit('Pause on restriction')
                            continue
                        import hashlib
                        source_hash[response.url] = hashlib.sha256(response.body()).hexdigest()
                        page.wait_for_timeout(360)
                        details=page.evaluate(SETTLE)
                        if details['problems'] or details['hidden']:errors.append(details)
                        markup=page.content()
                        (DOM/(name+'.html.txt')).write_text(markup,encoding='utf-8')
                        layout=page.evaluate(MEASURE)
                        photo(full=True,label={'error':'Error page'}.get(example,'Full page'))
                        states(page,example,device,w,h,photo)
                        print(len(records),'captures',errors,flush=True)
                    except Exception as e:
                        print('CAPTURE FAILED',name,str(e)[:500],flush=True)
                        errors.append(str(e)[:500])
                    finally:
                        ctx.close()
                        if records:
                            source_hash.update({u:hashlib.sha256(cache[u]['body']).hexdigest() for u in activity['requests'] if u in cache})
                            save(log,dict(diskCache=sorted(disk_urls),sourceSHA256=source_hash,captures=records,layout=layout,issues=errors,activity={k:sorted(v) for k,v in activity.items()}))
                        time.sleep(.16)
        browser.close()

def gather():
    items={}
    if not (WORK/'visual').is_dir(): return items
    for file in sorted((WORK/'visual').glob('*.json')):
        record=json.loads(file.read_text())
        items[file.stem]=record
    keys=['requests','blocked','links','renderedAssets']
    activity={k:sorted({v for record in items.values() for v in record['activity'][k]}) for k in keys}
    save(WORK/'visual-urls.json',activity)
    return items

def group_name(entry):
    case = entry['example']
    if case.startswith('alternate-'):return 'Alternate URLs'
    if case.startswith('quote-') or case=='contact':return 'Quote forms'
    if case=='error':return 'Error pages'
    path = next(en for label,en,fr in map(str.split,PLAN.strip().splitlines()) if label==case)
    if path in ['/pressure-washing', '/chemical-removal', '/sandblasting', '/paint-over', '/laser-removal', '/anti-graffiti-coatings', '/emergency-removal', '/graffiti-management', '/heritage-building-removal', '/graffiti-prevention', '/products']:return 'Methods'
    if path in ['/commercial-graffiti-removal', '/municipal-graffiti-removal', '/residential-graffiti-removal', '/retail-graffiti-removal', '/school-graffiti-removal', '/transit-graffiti-removal', '/heritage-building-graffiti-removal', '/warehouse-graffiti-removal', '/hospital-graffiti-removal', '/hotel-graffiti-removal', '/industries']:return 'Sectors'
    if path in ['/alberta', '/british-columbia', '/manitoba', '/new-brunswick', '/newfoundland-and-labrador', '/nova-scotia', '/ontario', '/prince-edward-island', '/quebec', '/saskatchewan', '/yukon']:return 'Provinces and Yukon'
    if path in ['/toronto', '/ottawa', '/mississauga', '/hamilton', '/london', '/kitchener', '/brampton', '/markham', '/vaughan', '/windsor', '/oshawa', '/barrie', '/guelph', '/vancouver', '/surrey', '/burnaby', '/victoria', '/kelowna', '/abbotsford', '/nanaimo', '/montreal', '/quebec-city', '/laval', '/gatineau', '/longueuil', '/calgary', '/edmonton', '/red-deer', '/lethbridge', '/winnipeg', '/saskatoon', '/regina', '/halifax', '/fredericton', '/moncton', '/saint-john', '/charlottetown', '/st-johns', '/thunder-bay', '/sudbury', '/cambridge', '/scarborough', '/etobicoke', '/north-york', '/richmond', '/coquitlam', '/sherbrooke', '/trois-rivieres', '/brandon', '/whitehorse', '/cities']:return 'Cities'
    if path in ['/graffiti-removal-cost', '/best-graffiti-remover', '/remove-graffiti-from-brick', '/remove-spray-paint-from-concrete', '/graffiti-removal-near-me', '/anti-graffiti-paint', '/remove-spray-paint-from-metal', '/graffiti-removal-company', '/graffiti-laws-canada', '/graffiti-prevention-tips', '/remove-graffiti-from-wood', '/remove-graffiti-from-glass', '/remove-graffiti-from-stone', '/remove-graffiti-from-stucco', '/graffiti-cleanup', '/graffiti-buffer', '/municipal-graffiti-removal-contracts', '/property-manager-graffiti-removal']:return 'Guides and pricing'
    if path in ['/blog/graffiti-removal-methods-compared', '/blog/graffiti-bylaws-canada-guide', '/blog/anti-graffiti-coatings-complete-guide', '/blog/sherwin-williams-anti-graffiti-coating-review-canada', '/blog/best-graffiti-removers-canada-buyers-guide-2026', '/blog']:return 'Blog'
    if path.count('/')>1:return 'City services and sectors'
    return 'General pages'

def index():
    items=gather()
    if items:
        order=[ln.split()[0] for ln in PLAN.strip().splitlines()]
        images=sorted((r for it in items.values() for r in it['captures']),
            key=lambda r:(order.index(r['example']),r['state'],r['language'],r['device']))
        for image in images:image['group']=group_name(image)
        save(REF/'index.json',images)
        save(REF/'layout.json',{k:r['layout'] for k,r in items.items()})
        save(REF/'observations.json',{k:dict(activity=r['activity'],diskCache=r.get('diskCache',[]),issues=r['issues'],sourceSHA256=r['sourceSHA256']) for k,r in items.items()})
    else:
        images=json.loads((REF/'index.json').read_text(encoding='utf-8'))
    template=(Path(__file__).parent/'visual-template.html').read_text(encoding='utf-8')
    (REF/'index.html').write_text(template.replace('/*CATALOG*/',json.dumps(images, ensure_ascii=False).replace('<','\\u003c')),encoding='utf-8')

def check():
    """Check file relationships without Chrome or internet access."""
    import hashlib
    def require(ok,label):
        if not ok: raise ValueError(label)
    rows,layout,observations=[json.loads((REF/(name+'.json')).read_text(encoding='utf-8'))
                              for name in ('index','layout','observations')]
    expected={f'{case}-{lang}-{device}':ORIGIN+url
              for case,en,fr in map(str.split, PLAN.strip().splitlines())
              for lang,url in [('en',en),('fr',fr)] if url!='-' for device in DEVICES}
    files={str(p.relative_to(REF)) for p in (REF/'images').glob('*.jpg')}
    hashes=set()
    require(len(rows)==len(files)==len(set(r['image'] for r in rows)), 'JPEG count')
    require(set(expected)==layout.keys()==observations.keys(), 'Layout or network inventory')
    require({p.name for p in DOM.glob('*.html.txt')}=={s+'.html.txt' for s in expected}, 'DOM inventory')
    bases=set()
    for row in rows:
        image=row['image']
        require(image in files, image)
        raw=(REF/image).read_bytes()
        pos=max(raw.find(b'\xff\xc0'),raw.find(b'\xff\xc2'))
        require(pos>0 and raw.startswith(b'\xff\xd8') and raw.endswith(b'\xff\xd9'),image)
        h,w=[int.from_bytes(raw[pos+i:pos+i+2],'big') for i in (5,7)]
        require((w,h)==(row['width'],row['height']) and w==row['viewport'][0],image)
        require(tuple(row['viewport'])==DEVICES[row['device']],image)
        hashes.add(hashlib.sha256(raw).hexdigest())
        if not row['state']:
            key=Path(image).stem
            require(row['url']==expected[key] and row['fullPage'],key)
            require(h>=layout[key]['scrollHeight']-2,key)
            require('<body' in (DOM/(key+'.html.txt')).read_text(encoding='utf-8'),key)
            bases.add(key)
    require(bases==expected.keys(),'A base capture is missing')
    template=(Path(__file__).parent/'visual-template.html').read_text(encoding='utf-8')
    require((REF/'index.html').read_text(encoding='utf-8')==template.replace('/*CATALOG*/',
            json.dumps(rows, ensure_ascii=False).replace('<','\\u003c')),'Gallery HTML index out of date')
    print(f'{len(rows)} JPEG captures, {len(hashes)} unique digests, {len(bases)} base renders, '
          f'{len(rows)-len(bases)} state captures. File relationships OK.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive-assets',action='store_true',help='Allow a verified local static cache while capturing fresh live HTML.')
    p.add_argument('--live',action='store_true',help='Explicitly enable original site reads.')
    p.add_argument('--index',action='store_true',help='Regenerate offline HTML from local records.')
    p.add_argument('--check',action='store_true',help='Check the published gallery offline.')
    p.add_argument('--repeat',action='store_true',help='Overwrite named working captures.')
    p.add_argument('--only',nargs='+')
    p.add_argument('--device',choices=DEVICES)
    p.add_argument('--lang',choices=['en','fr'])
    args=p.parse_args()
    if args.live: capture(args)
    if args.index: index()
    if args.check: check()
    if not (args.live or args.index or args.check): p.print_help()
