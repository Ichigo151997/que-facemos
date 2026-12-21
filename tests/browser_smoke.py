"""Browser smoke test on the current public files, independent of external sites.
Run: playwright install chromium; python tests/browser_smoke.py
Set CHROMIUM_EXECUTABLE for a preinstalled compatible browser.
"""
import os
import json
import threading
from datetime import datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT/'dist'),**kwargs)
    def log_message(self,*args): pass

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as p:
        opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        if os.getenv('CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
        b=p.chromium.launch(**opts)
        page=b.new_page(viewport={'width':1366,'height':1000},timezone_id='Europe/Madrid')
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        # Keep browser tests independent of remote image host availability.
        events=json.loads((ROOT/'events.json').read_text())
        approved_urls={e['image_url'] for e in events if 'image_url' in e}
        assert len(approved_urls)>=2
        fail_url=sorted(approved_urls)[-1]
        def route_image(route):
            if route.request.url==fail_url: route.abort()
            else: route.fulfill(status=200,content_type='image/webp',body=(ROOT/'dist/images/activities/craft.webp').read_bytes())
        page.route('https://www.cultura.gal/**',route_image)
        # Auth and proposal UI contract test: avoid sending email or storing fake production rows.
        mock_supabase = '''
        window.qfMock={calls:[]};
        window.supabase={createClient:()=>({
          auth:{
            onAuthStateChange:fn=>{window.qfMock.auth=fn;fn('INITIAL_SESSION',null)},
            resetPasswordForEmail:async(email,options)=>{window.qfMock.calls.push({method:'reset',email,options});return {error:null}},
            updateUser:async(data)=>{window.qfMock.calls.push({method:'update',data});return {error:null}},
            signUp:async()=>({data:{session:null},error:null}),
            signInWithPassword:async()=>({data:{session:null},error:null}),
          },
          from:name=>({
            insert:async(row)=>{window.qfMock.calls.push({method:'insert',name,row});return {error:null}},
            select:()=>({eq:async()=>({data:[],error:null})})
          })
        })};
        '''
        page.route('https://cdn.jsdelivr.net/npm/@supabase/**',lambda route:route.fulfill(content_type='application/javascript',body=mock_supabase))
        page.clock.install(time=datetime(2026,12,17,12,0))
        page.goto(url,wait_until='networkidle')
        page.wait_for_selector('#homeView .home-stat')
        assert page.locator('#homeStats .home-stat').count()==4
        assert page.locator('#viewNav button').all_inner_texts()[:3]==['Inicio','Para ti','Explorar']
        page.get_by_role('button',name='Para ti',exact=True).click()
        assert page.locator('#favoritesToggle').is_visible()
        assert page.locator('.personal-group').count()>=3
        assert page.locator('.personal-group[data-category=Cursos] article').count()<=3
        page.locator('[data-personal-age=senior]').click()
        assert page.evaluate("matchesAudience({audience:'all'},'senior') && !matchesAudience({audience:'kids'},'senior') && !matchesAudience({audience:'adult'},'all') && matchesAudience({audience:'adult'},'')")
        page.locator('[data-personal-age=senior]').click()
        page.locator('#homeHighlights .favorite-button').first.click()
        page.locator('#favoritesToggle').click()
        assert page.locator('#favoritesList .favorite-entry').count()==1
        page.locator('#favoritesList button').first.click()
        assert page.locator('#favoritesList .favorite-entry').count()==0
        print('Personalized groups, age separation and guest favorites: PASS',flush=True)

        page.get_by_role('button',name='Explorar',exact=True).click()
        page.get_by_role('button',name='Calendario',exact=True).click()
        assert page.locator('#calendarView').is_visible()
        page.wait_for_selector('#items article')
        print('Desktop:',page.title(),page.locator('#resultCount').inner_text(),page.locator('#sourceCount').inner_text(),flush=True)
        assert page.locator('#items article').count()>30
        # Every current and future card gets a local, loadable photo.
        page.locator('#allUpcoming').click()
        all_cards=page.locator('#items article').count()
        assert page.locator('#items .card-photo img').count()==all_cards
        assert page.locator('#items .activity-summary').count()==all_cards
        assert page.evaluate("priceLabel({price:null}) === 'Consultar prezo' && t('unknown') === 'Idade sen confirmar'")
        thumbs=page.locator('#items .card-photo img').evaluate_all(
            "(imgs) => [...new Set(imgs.map(img => img.getAttribute('src')))]"
        )
        assert len(thumbs)>=10,thumbs
        for thumb in thumbs:
            if thumb.startswith('./images/'): assert page.request.get(url+thumb[2:]).ok,thumb
            else: assert thumb in approved_urls,thumb
        page.locator('#items .card-photo img').evaluate_all("(imgs) => imgs.forEach(img => img.loading='eager')")
        page.wait_for_function("Array.from(document.querySelectorAll('#items .card-photo img')).every(img => img.complete && img.naturalWidth > 0)")
        assert page.locator('#items .card-photo figcaption').first.inner_text()=='Imaxe ilustrativa · IA'
        assert page.locator('#items .card-photo.original').count()>=1
        credits=[credit.strip() for credit in page.locator('#items .card-photo.original figcaption').all_inner_texts()]
        assert credits and all(credits),f'Missing official image credits: {credits!r}'
        assert 'Cultura de Galicia · Xunta de Galicia' in credits,f'Expected Xunta credit absent; actual credits: {credits!r}'
        assert page.locator('#items .card-photo img[src="'+fail_url+'"]').count()==0
        assert page.locator('#items a.original-link').count()>=2
        page.locator('#items .card-photo.original button').first.click()
        poster=page.locator('dialog[open]')
        assert poster.is_visible()
        poster.get_by_role('button',name='Zoom +').click()
        assert poster.get_by_role('button',name='Zoom −').is_visible()
        poster.get_by_role('button',name='Pechar ×').click()
        assert not poster.count()
        print('Original image priority and automatic fallback: PASS',flush=True)
        assert page.locator('#items .card-photo img').first.get_attribute('decoding')=='async'
        print(f'Activity photos: {all_cards} cards, {len(thumbs)} distinct topics, every image decoded',flush=True)
        page.locator('#allUpcoming').click()
        assert 'decembro' in page.locator('#calendarTitle').text_content()
        # A nonconsecutive course exposes all scheduled days and no invented session.
        page.locator('#q').fill('Bienestar Físico y Emocional')
        page.locator('#nextMonth').click()
        schedule=page.locator('#items .card .activity-schedule').first
        assert '4 días confirmados' in schedule.inner_text()
        assert '11 de xaneiro de 2027' in schedule.inner_text() and '15 de xaneiro de 2027' in schedule.inner_text()
        assert '13 de xaneiro de 2027' not in schedule.inner_text()
        page.get_by_role('button',name='13 de xaneiro de 2027: 0 actividades',exact=True).click()
        assert page.locator('#items article').count()==0
        page.get_by_role('button',name='14 de xaneiro de 2027: 1 actividades',exact=True).click()
        assert page.locator('#items article').count()==1
        page.locator('#prevMonth').click()
        page.locator('#reset').click()
        page.locator('#q').fill('Xuvenlugo')
        all_dates=page.locator('#items .card .session-details').first
        assert '16 días confirmados' in all_dates.locator('summary').inner_text()
        all_dates.locator('summary').click()
        assert all_dates.locator('.session-list li').count()==16
        assert '21 de decembro' not in all_dates.inner_text()
        page.locator('#reset').click()
        print('Multi-day cards and calendar: published dates and exact gaps PASS',flush=True)
        directory=json.loads((ROOT/'directory.json').read_text())['sources']
        page.wait_for_function('document.querySelectorAll(".source-item").length > 0')
        assert page.locator('.source-item').count()==len(directory)
        assert page.evaluate('document.documentElement.scrollWidth===document.documentElement.clientWidth')
        if os.getenv('SMOKE_SCREENSHOTS'):page.screenshot(path='/tmp/qf-desktop.png',full_page=False)
        page.locator('#q').fill('galletas');assert page.locator('#items article').count()>=2
        page.locator('#reset').click();page.locator('#town').select_option('Monforte de Lemos');assert page.locator('#items article').count()>=10
        assert page.locator('#town option[value=Online]').count()==0
        page.locator('#reset').click();page.locator('#modality').select_option('online');assert page.locator('#items article').count()>0;assert all('Online' in x or 'online' in x for x in page.locator('#items .card .meta').all_inner_texts())
        page.locator('#reset').click();page.locator('#lang').click();assert page.locator('html').get_attribute('lang')=='es';assert page.locator('#filterTitle').inner_text()=='Encuentra tu próximo plan'
        assert page.locator('#kind option[value=Talleres]').inner_text()=='Talleres'
        page.reload(wait_until='networkidle');assert page.locator('html').get_attribute('lang')=='es'
        if not page.locator('#calendarView').is_visible():page.get_by_role('button',name='Calendario',exact=True).click()
        page.locator('#nextMonth').click();assert 'enero' in page.locator('#calendarTitle').inner_text().lower(),page.locator('#calendarTitle').inner_text()
        page.locator('#prevMonth').click();page.get_by_role('button',name='19 de diciembre de 2026:',exact=False).click();assert page.locator('#heading').inner_text().startswith('19')
        page.get_by_role('button',name='Fuentes',exact=True).click();page.locator('#sourceDetails summary').click();page.locator('#sourceType').select_option('private');assert page.locator('.source-item').count()==sum(s['kind']=='private' for s in directory)
        page.locator('#sourceQuery').fill('ceramica');assert page.locator('.source-item').count()>1
        page.get_by_role('button',name='Mi cuenta',exact=False).click()
        assert page.locator('#accountForm').is_visible()
        assert page.locator('#registerButton').is_visible()
        page.locator('#accountEmail').fill('qa@example.invalid')
        page.locator('#recoverButton').click()
        assert page.evaluate("qfMock.calls.some(x=>x.method==='reset' && x.email==='qa@example.invalid')")
        page.locator('#closeAccount').click()
        page.evaluate("qfMock.auth('PASSWORD_RECOVERY',{user:{id:'qa'}})")
        page.wait_for_selector('#updatePassword',state='visible')
        page.locator('#accountPassword').fill('test-password-123')
        page.locator('#updatePassword').click()
        assert page.evaluate("qfMock.calls.some(x=>x.method==='update')")
        page.locator('#closeAccount').click()
        page.get_by_role('button',name='Publicar actividad',exact=True).click()
        for name,value in [('submitName','Prueba local'),('submitOrganizer','QA'),('submitTown','Lugo'),('submitDate','2027-01-21'),('submitUrl','https://example.invalid/'),('submitContact','qa@example.invalid')]:
            page.locator('#'+name).fill(value)
        page.locator('#submitButton').click()
        assert page.evaluate("qfMock.calls.some(x=>x.method==='insert' && x.name==='activity_submissions')")
        print('Mocked recovery request, password update and private submission: PASS',flush=True)

        assert not errors,errors
        print('Desktop: search, municipality, modality, calendar day/month, language persistence, source directory PASS',flush=True)
        mobile=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,timezone_id='Europe/Madrid')
        mobile.route('https://www.cultura.gal/**',route_image)
        mobile.route('https://cdn.jsdelivr.net/npm/@supabase/**',lambda route:route.fulfill(content_type='application/javascript',body=mock_supabase))
        mobile.clock.install(time=datetime(2026,12,17,12,0));mobile.goto(url,wait_until='networkidle');mobile.wait_for_selector('#homeView .home-stat');mobile.get_by_role('button',name='Explorar',exact=True).click();mobile.get_by_role('button',name='Calendario',exact=True).click();mobile.wait_for_selector('#items .card')
        assert mobile.evaluate('document.documentElement.scrollWidth===document.documentElement.clientWidth')
        if os.getenv('SMOKE_SCREENSHOTS'):mobile.screenshot(path='/tmp/qf-mobile.png',full_page=False)
        mobile.locator('#items .card-photo img').first.scroll_into_view_if_needed()
        mobile.wait_for_function("document.querySelector('#items .card-photo img').naturalWidth > 0")
        assert mobile.locator('#items .card-photo').first.bounding_box()['height']==112
        mobile.locator('#items .card-photo.original button').first.tap()
        assert mobile.locator('dialog[open]').is_visible()
        mobile.locator('dialog[open]').get_by_role('button',name='Zoom +').tap()
        assert mobile.locator('dialog[open]').get_by_role('button',name='Zoom −').is_visible()
        mobile.locator('dialog[open]').get_by_role('button',name='Pechar ×').tap()
        assert not mobile.locator('dialog[open]').count()
        mobile.locator('#price').select_option('free');assert mobile.locator('#items .card').count()>0;assert all(i=='De balde' for i in mobile.locator('#items .card .price').all_inner_texts())
        print('Mobile 390px: no horizontal overflow; free-price filter PASS',flush=True)
        b.close()
    server.shutdown()
if __name__=='__main__':main()

