import os,json,threading,http.server,socketserver,functools,sys,re
from playwright.sync_api import sync_playwright
import cv2,numpy as np

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
socketserver.TCPServer.allow_reuse_address=True
PORT=8791
srv=socketserver.TCPServer(('127.0.0.1',PORT),functools.partial(H,directory=os.path.abspath('..')));srv.allow_reuse_address=True
threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://localhost:{PORT}/index.html'
R=[]
def chk(n,ok,d=''):
    R.append((n,bool(ok),str(d)[:300]))
SHIM=open('shim.js').read()
LANGS=['en','es','pt','fr','ht','de','it','ja','zh','ar']
LOC=dict(en='en',es='es',pt='pt-BR',fr='fr',ht='ht',de='de',it='it',ja='ja',zh='zh-CN',ar='ar')
EXP=['Shorten','QR Code','Analytics','Edit Link','Custom Link','Link Vault','Smart Links','Schedule','Link Check','Campaigns','Compare','Link Preview']
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':1280,'height':800},permissions=['clipboard-read','clipboard-write'])
    def route(r):
        u=r.request.url
        if 'qrcode' in u and 'cdnjs' in u: r.fulfill(status=200,content_type='application/javascript',body=SHIM)
        elif u.startswith('http://localhost'): r.continue_()
        else: r.abort()
    ctx.route('**/*',route)
    pg=ctx.new_page()
    pg.on('pageerror',lambda e:errs.append('PAGEERROR '+str(e)[:200]))
    pg.on('console',lambda m:m.type=='error' and 'ERR_FAILED' not in m.text and 'Failed to load resource' not in m.text and errs.append('CONSOLE '+m.text[:200]))
    pg.on('dialog',lambda d:(errs.append('DIALOG '+d.message),d.dismiss()))
    def go(h):
        pg.evaluate(f"location.hash='{h}'");pg.wait_for_timeout(150)
    def setlang(l):
        pg.click('#lb');pg.click(f'#lm button[data-lang={l}]');pg.wait_for_timeout(200)
    def names(): return pg.eval_on_selector_all('#tg .tc h3','e=>e.map(x=>x.textContent)')
    def vis(sel): return pg.is_visible(sel)
    # ---- load
    pg.goto(URL);pg.wait_for_timeout(500)
    chk('landing loads, hero shown',vis('main#top') and not vis('#app'))
    chk('qrcode lib present (shim)',pg.evaluate('typeof qrcode')=='function')
    # ---- top nav -> Tools
    pg.click('.links a[href="#tools"]');pg.wait_for_timeout(300)
    chk('top-nav Tools opens hub',vis('#app') and not vis('main#top') and pg.evaluate('location.hash')=='#tools')
    side=pg.eval_on_selector_all('#side a','e=>e.map(x=>x.textContent.trim())')
    chk('sidebar order exact',side==['Overview','Tools','My Links','QR Codes','Analytics','Campaigns','Settings'],side)
    chk('Tools selected + key class',pg.eval_on_selector('#side a[aria-current=page]','e=>e.textContent.trim()+"|"+e.className')=='Tools|key')
    col=pg.eval_on_selector('#side a.key .ic','e=>getComputedStyle(e).color');chk('Tools icon blue (91,140,255)',col=='rgb(91, 140, 255)',col)
    chk('title Tools',pg.inner_text('#view h2')=='Tools')
    chk('subtitle exact',pg.inner_text('#view .lead')=='Everything you need to create, manage, and grow your links.')
    chk('placeholder "Search tools..."',pg.get_attribute('#hq','placeholder')=='Search tools...')
    chk('12 cards in spec order',names()==EXP,names())
    desc=pg.eval_on_selector_all('#tg .tc p','e=>e.map(x=>x.textContent)')
    SPEC=['Create short links','Generate QR codes','Track clicks and link performance','Change your link destination','Create personalized URLs','Save and organize your links','Redirect visitors intelligently','Schedule links and expiration dates','Check if your links are working','Organize your marketing campaigns','Compare campaign performance','Preview how your links appear when shared']
    chk('descriptions match spec wording (en)',desc==SPEC,desc)
    chips=pg.eval_on_selector_all('#tg .tc','e=>e.map(c=>[...c.querySelectorAll(".chips .tag")].map(t=>t.textContent))')
    expc=[['Coming Soon'],['Available'],['Coming Soon'],['Coming Soon'],['Coming Soon'],['Coming Soon'],['Pro','Coming Soon'],['Pro','Coming Soon'],['Coming Soon'],['Coming Soon'],['Pro','Coming Soon'],['Available']]
    chk('status/Pro chips correct',chips==expc,chips)
    chk('each card has arrow icon',pg.eval_on_selector_all('#tg .tc .go svg','e=>e.length')==12)
    # ---- every card destination
    for i,n in enumerate(EXP):
        go('#tools');pg.wait_for_timeout(100)
        pg.locator('#tg .tc').nth(i).click();pg.wait_for_timeout(250)
        h=pg.evaluate('location.hash');ttl=pg.inner_text('#view .th h2')
        ok=h.startswith('#tool-') and ttl==n and vis('#view .back')
        extra=''
        if n=='QR Code': ok=ok and vis('#qi') and vis('#qp')
        elif n=='Link Preview': ok=ok and vis('#pu') and vis('#pvt')
        elif n=='Shorten': ok=ok and vis('#view a.btn[href="#shorten"]')
        else: ok=ok and 'Coming Soon' in pg.inner_text('#view .panel')
        chk(f'card "{n}" opens correct page',ok,f'{h} / {ttl}')
        pg.click('#view .back');pg.wait_for_timeout(200)
        chk(f'"{n}" back link returns to Tools',pg.evaluate('location.hash')=='#tools' and pg.inner_text('#view h2')=='Tools')
    # shorten -> form
    go('#tool-shorten');pg.click('#view a.btn[href="#shorten"]');pg.wait_for_timeout(300)
    chk('Shorten page Open -> home form visible',vis('#shorten') and vis('main#top'))
    # ---- search
    go('#tools');pg.wait_for_timeout(150)
    def q(s):
        pg.fill('#hq',s);pg.wait_for_timeout(80);return names()
    chk('search "qr"',q('qr')==['QR Code'],q('qr'))
    chk('search "QR" case-insens',q('QR')==['QR Code'])
    chk('search by desc "expiration"',q('expiration')==['Schedule'],q('expiration'))
    chk('search "campaign"',set(q('campaign'))=={'Campaigns','Compare','Smart Links'.replace('Smart Links','Campaigns')} or set(q('campaign'))=={'Campaigns','Compare'},q('campaign'))
    chk('search "link" many',len(q('link'))>=8,len(q('link')))
    chk('search whitespace " qr "',q(' qr ')==['QR Code'],q(' qr '))
    q('zzzz');chk('empty result message',pg.inner_text('#tg .none')=='No tools match your search.' and names()==[])
    chk('clear restores 12',len(q(''))==12)
    # categories
    cats=pg.eval_on_selector_all('.cat','e=>e.map(x=>x.textContent)');chk('category labels',cats==['All Tools','Links','QR Codes','Analytics','Marketing'],cats)
    chk('All Tools default pressed',pg.get_attribute('.cat >> nth=0','aria-pressed')=='true')
    expcat={1:['Shorten','Edit Link','Custom Link','Link Vault','Smart Links','Schedule','Link Check','Link Preview'],2:['QR Code'],3:['Analytics','Compare'],4:['Campaigns','Compare']}
    for i,e in expcat.items():
        pg.locator('.cat').nth(i).click();pg.wait_for_timeout(100)
        chk(f'category "{cats[i]}"',names()==e,names())
        pressed=pg.eval_on_selector_all('.cat','e=>e.map(x=>x.getAttribute("aria-pressed"))')
        chk(f'category "{cats[i]}" only one pressed',pressed.count('true')==1 and pressed[i]=='true')
    pg.locator('.cat').nth(4).click();q('comp');chk('category+search combined',names()==['Compare'],names())
    q('qr');chk('category+search no match -> msg',vis('#tg .none'))
    pg.locator('.cat').nth(0).click();q('')
    chk('back to All restores 12',len(names())==12)
    # ---- sidebar routes
    for h,exp,sel in [('#overview','Overview','Overview'),('#mylinks','My Links','My Links'),('#settings','Settings','Settings'),('#qrcodes','QR Code','QR Codes'),('#analytics','Analytics','Analytics'),('#campaigns','Campaigns','Campaigns')]:
        go(h);t=pg.inner_text('#view .th h2') if vis('#view .th h2') else '';cur=pg.eval_on_selector('#side a[aria-current=page]','e=>e.textContent.trim()')
        chk(f'route {h}',t==exp and cur==sel,f'{t}|{cur}')
    go('#tool-zzz');chk('unknown tool -> hub',pg.inner_text('#view h2')=='Tools')
    go('#bogus');chk('unknown hash -> landing',vis('main#top') and not vis('#app'))
    for h in ['#overview','#mylinks','#settings']:
        go(h);chk(f'{h} says Coming Soon',pg.is_visible('#view .tag') and 'Coming Soon' in pg.inner_text('#view .th'))
    # click sidebar items
    go('#tools')
    for i,l in enumerate(['Overview','Tools','My Links','QR Codes','Analytics','Campaigns','Settings']):
        pg.locator('#side a').nth(i).click();pg.wait_for_timeout(150)
        chk(f'sidebar click {l}',pg.eval_on_selector('#side a[aria-current=page]','e=>e.textContent.trim()')==l)
    # history
    go('#tools');go('#tool-qr');pg.go_back();pg.wait_for_timeout(200);chk('browser back from tool -> hub',pg.inner_text('#view h2')=='Tools')
    # keyboard
    go('#tools');pg.focus('#tg .tc >> nth=1');pg.keyboard.press('Enter');pg.wait_for_timeout(200);chk('keyboard Enter on card',pg.evaluate('location.hash')=='#tool-qr')
    # ---- QR tool
    go('#tool-qr')
    chk('QR empty state + buttons disabled',pg.is_disabled('#qsvg') and pg.is_disabled('#qpng') and 'Enter a link' in pg.inner_text('#qp'))
    def decode(sel='#qp svg'):
        pg.locator(sel).screenshot(path='qr.png');im=cv2.imread('qr.png');im=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST)
        v,_,_=cv2.QRCodeDetector().detectAndDecode(im);return v
    TXT='https://example.com/a?x=1&y=ü'
    pg.fill('#qi',TXT);pg.wait_for_timeout(200)
    chk('QR renders svg',pg.locator('#qp svg').count()==1 and pg.locator('#qp svg rect').count()>100)
    chk('QR decodes to input (square)',decode()==TXT,decode())
    pg.select_option('#qs','rd');pg.wait_for_timeout(100)
    chk('QR rounded uses circles',pg.locator('#qp svg circle').count()>100)
    chk('QR decodes (rounded)',decode()==TXT,decode())
    pg.eval_on_selector('#qf','e=>{e.value="#1a3cff";e.dispatchEvent(new Event("input",{bubbles:true}))}')
    chk('QR color change applied',pg.eval_on_selector('#qp svg g','e=>e.getAttribute("fill")')=='#1a3cff')
    chk('QR decodes (blue fg)',decode()==TXT,decode())
    pg.click('#qsvg');pg.wait_for_timeout(200)
    clip=pg.evaluate('navigator.clipboard.readText()')
    chk('Copy SVG -> clipboard has svg',clip.startswith('<svg') and 'fill="#1a3cff"' in clip,clip[:60])
    chk('Copy SVG shows Copied',pg.inner_text('#qsvg')=='Copied');pg.wait_for_timeout(1800);chk('Copy SVG label reverts',pg.inner_text('#qsvg')=='Copy SVG')
    pg.click('#qpng');pg.wait_for_timeout(500)
    types=pg.evaluate('navigator.clipboard.read().then(i=>i.map(x=>x.types.join(",")))')
    chk('Copy PNG -> image/png on clipboard',types and 'image/png' in types[0],types)
    with pg.expect_download() as info: pg.click('#qsvgdl')
    chk('Download SVG creates a named file',info.value.suggested_filename=='b3links-qr.svg',info.value.suggested_filename)
    with pg.expect_download() as info: pg.click('#qpngdl')
    chk('Download PNG creates a named file',info.value.suggested_filename=='b3links-qr.png',info.value.suggested_filename)
    # capacity limits
    pg.fill('#qi','x'*700);pg.wait_for_timeout(200);chk('QR 700 ASCII chars renders',pg.locator('#qp svg').count()==1)
    pg.fill('#qi','\u4e2d'*700);pg.wait_for_timeout(300);chk('QR 700 CJK chars (2100 bytes) renders',pg.locator('#qp svg').count()==1,pg.inner_text('#qp')[:50])
    chk('QR input has maxlength=700',pg.get_attribute('#qi','maxlength')=='700')
    pg.fill('#qi',TXT)
    setlang('ja');chk('QR state survives language switch',pg.input_value('#qi')==TXT and pg.locator('#qp svg').count()==1 and pg.input_value('#qs')=='rd')
    setlang('en')
    pg.fill('#qi','');chk('QR cleared -> disabled again',pg.is_disabled('#qsvg') and pg.locator('#qp svg').count()==0)
    # ---- Preview tool
    go('#tool-preview');pg.fill('#pu','https://sub.example.com/path?q=1');pg.fill('#pt','Hello B3');pg.fill('#pd','A description')
    chk('Preview shows domain/title/desc',pg.inner_text('#pvd')=='sub.example.com' and pg.inner_text('#pvt')=='Hello B3' and pg.inner_text('#pvx')=='A description',[pg.inner_text('#pvd'),pg.inner_text('#pvt')])
    pg.fill('#pu','example.org');chk('Preview url without scheme',pg.inner_text('#pvd')=='example.org')
    pg.fill('#pu','ht!tp:// x');chk('Preview invalid url -> placeholder',pg.inner_text('#pvd')=='Link',pg.inner_text('#pvd'))
    pg.fill('#pt','<img src=x onerror=alert(1)>');chk('Preview escapes HTML',pg.locator('#view img').count()==0 and 'onerror' in pg.inner_text('#pvt'))
    pg.fill('#pt','');pg.fill('#pd','');pg.fill('#pu','')
    chk('Preview empty -> placeholders',pg.inner_text('#pvt')=='Title' and pg.inner_text('#pvx')=='Description')
    # ---- landing form
    pg.goto(URL+'#top');pg.wait_for_timeout(300)
    for v,exp in [('','Enter a link to shorten.'),('javascript:alert(1)','Only http and https links are allowed.'),('ftp://x.com/a','Only http and https links are allowed.'),('https://user:pw@example.com','Links with embedded credentials are not allowed.'),('localhost','Enter a full domain, such as example.com.'),('http://','That does not look like a valid link.'),('example.com','The link service is temporarily unavailable. Please try again later.')]:
        pg.fill('#url',v);pg.click('#go');pg.wait_for_timeout(300)
        chk(f'hero form "{v}"',pg.inner_text('#msg')==exp,pg.inner_text('#msg'))
    chk('hero: no fake short link shown',not vis('#res'))
    # ---- languages
    go('#tools');pg.wait_for_timeout(150)
    KEYS=['ov','tl','ml','qrc','an','cm','st','tlsub','ts','ca','cl','cmk','nr','open','back','s_av','s_soon','s_pro','soonP','sh_p','q_in','q_c','q_st','q_sq','q_rd','q_svg','q_png','q_empty','q_note','p_u','p_t','p_d','nf','ns','np','nq','start','copy','copied','e_copy']+[f'n{i}' for i in range(1,13)]+[f'd{i}' for i in range(1,13)]
    for l in LANGS:
        setlang(l);go('#tools');pg.wait_for_timeout(150)
        T=pg.evaluate('T[%s]'%json.dumps(l))
        miss=[k for k in KEYS if k not in T]
        chk(f'[{l}] no missing tool/UI keys',not miss,miss)
        chk(f'[{l}] html lang/dir',pg.evaluate('document.documentElement.lang')==LOC[l] and pg.evaluate('document.documentElement.dir')==('rtl' if l=='ar' else 'ltr'))
        sb=pg.eval_on_selector_all('#side a','e=>e.map(x=>x.textContent.trim())')
        chk(f'[{l}] sidebar translated',sb==[T[k] for k in ['ov','tl','ml','qrc','an','cm','st']],sb)
        ok=(pg.inner_text('#view h2')==T['tl'] and pg.inner_text('#view .lead')==T['tlsub'] and pg.get_attribute('#hq','placeholder')==T['ts'])
        cs=pg.eval_on_selector_all('.cat','e=>e.map(x=>x.textContent)')
        chk(f'[{l}] title/subtitle/placeholder/categories',ok and cs==[T[k] for k in ['ca','cl','qrc','an','cmk']],cs)
        cn=names();cd=pg.eval_on_selector_all('#tg .tc p','e=>e.map(x=>x.textContent)')
        chk(f'[{l}] 12 names+descriptions',cn==[T[f'n{i}'] for i in range(1,13)] and cd==[T[f'd{i}'] for i in range(1,13)])
        st=pg.eval_on_selector_all('#tg .tag','e=>e.map(x=>x.textContent)');chk(f'[{l}] status labels translated',set(st)<= {T['s_av'],T['s_soon'],T['s_pro']} and len(st)==15,set(st))
        fb=[k for k in ['nf','ns','np','nq','start','copy'] if k not in T]
        # search in language
        target=T['n9'];res=q(target);chk(f'[{l}] search finds "{target}"',target in res,res)
        pg.fill('#hq','qqqq');pg.wait_for_timeout(80);chk(f'[{l}] empty msg translated',pg.inner_text('#tg .none')==T['nr'])
        pg.fill('#hq','')
        # category in language
        pg.locator('.cat').nth(3).click();pg.wait_for_timeout(80);chk(f'[{l}] category Analytics -> 2',len(names())==2,names());pg.locator('.cat').nth(0).click()
        chk(f'[{l}] no "undefined" in page text','undefined' not in pg.inner_text('body'))
        # tool page strings
        go('#tool-qr');chk(f'[{l}] QR page translated',pg.inner_text('#qsvg')==T['q_svg'] and pg.inner_text('#qp')==T['q_empty'] and pg.inner_text('#view .back').strip()==T['back'])
        go('#tool-edit');chk(f'[{l}] coming soon panel translated',T['soonP'] in pg.inner_text('#view .panel'))
        go('#tools')
        if l in('ar','ja','de'): pg.screenshot(path=f'shots/hub_{l}.png')
    # RTL geometry
    setlang('ar');go('#tools');pg.wait_for_timeout(200)
    sb=pg.locator('#side').bounding_box();vw=pg.locator('#view').bounding_box()
    chk('RTL: sidebar on the right',sb['x']>vw['x'],(sb['x'],vw['x']))
    c=pg.locator('#tg .tc').first.bounding_box();a=pg.locator('#tg .tc .go').first.bounding_box()
    chk('RTL: arrow on the left of card',a['x']<c['x']+c['width']/2,(a['x'],c['x']))
    chk('RTL: text right-aligned',pg.eval_on_selector('#tg .tc h3','e=>getComputedStyle(e).direction')=='rtl')
    mb=None;pg.click('#lb');mb=pg.locator('#lm').bounding_box();chk('RTL: lang menu inside viewport',mb['x']>=0 and mb['x']+mb['width']<=1280,mb);pg.keyboard.press('Escape')
    pg.screenshot(path='shots/ar_menu.png')
    setlang('en')
    # ---- responsive
    for w,h,exp in [(1280,800,3),(1100,800,3),(1000,800,2),(900,800,2),(768,1024,2),(601,900,2),(560,900,1),(390,844,1),(360,740,1)]:
        pg.set_viewport_size({'width':w,'height':h});go('#tools');pg.wait_for_timeout(200)
        lefts=pg.eval_on_selector_all('#tg .tc','e=>[...new Set(e.map(x=>Math.round(x.getBoundingClientRect().left)))].length')
        ov=pg.evaluate('document.documentElement.scrollWidth>document.documentElement.clientWidth')
        hs=pg.eval_on_selector_all('#tg .tc','e=>[...new Set(e.map(x=>Math.round(x.getBoundingClientRect().height)))]')
        minw=pg.eval_on_selector_all('#tg .tc','e=>Math.min(...e.map(x=>x.getBoundingClientRect().width))')
        chk(f'{w}px: {exp} column(s), no h-overflow',lefts==exp and not ov,f'cols={lefts} overflow={ov} heights={hs} minw={minw:.0f}')
        if w in(1280,768,390): pg.screenshot(path=f'shots/hub_{w}.png')
    # mobile specifics
    pg.set_viewport_size({'width':390,'height':844});pg.goto(URL);pg.wait_for_timeout(400)
    chk('mobile: Tools button in top bar',vis('.mtools'))
    pg.click('.mtools');pg.wait_for_timeout(300);chk('mobile: Tools button opens hub',pg.evaluate('location.hash')=='#tools' and vis('#tg'))
    sbb=pg.locator('#side').bounding_box();chk('mobile: sidebar is horizontal strip',sbb['height']<80,sbb)
    pg.click('#lb');mb=pg.locator('#lm').bounding_box();chk('mobile: lang menu inside viewport',mb['x']>=0 and mb['x']+mb['width']<=390,mb);pg.screenshot(path='shots/m_menu.png');pg.keyboard.press('Escape')
    pg.mouse.wheel(0,600);pg.wait_for_timeout(300);pg.screenshot(path='shots/m_scrolled.png')
    bg=pg.eval_on_selector('#side','e=>getComputedStyle(e).backgroundColor');chk('mobile: sticky sidebar strip has opaque background',bg not in('rgba(0, 0, 0, 0)','transparent'),bg)
    pg.click('#side a >> nth=3');pg.wait_for_timeout(300);chk('mobile: sidebar item works (QR Codes)',vis('#qi'))
    # mobile QR + preview layout
    pg.fill('#qi','https://example.com');pg.wait_for_timeout(200);pg.screenshot(path='shots/m_qr.png')
    chk('mobile QR: no overflow',not pg.evaluate('document.documentElement.scrollWidth>document.documentElement.clientWidth'))
    # duplicate ids
    pg.set_viewport_size({'width':1280,'height':800})
    for h in ['#tools','#tool-qr','#tool-preview','#tool-edit','#overview','#top']:
        go(h);d=pg.evaluate('(()=>{const c={};document.querySelectorAll("[id]").forEach(e=>c[e.id]=(c[e.id]||0)+1);return Object.entries(c).filter(x=>x[1]>1)})()')
        chk(f'no duplicate ids at {h}',not d,d)
    # dead code static checks
    src=open('../index.html').read()
    chk('unused function toolsView removed','function toolsView' not in src)
    chk('unused .open css removed','.open{' not in src)
    # console
    chk('no uncaught errors / console errors',not errs,errs[:5])
    pg.screenshot(path='shots/final.png')
    b.close()
fails=[r for r in R if not r[1]]
print('TOTAL',len(R),'PASS',len(R)-len(fails),'FAIL',len(fails))
for n,ok,d in fails: print('FAIL:',n,'|',d)
json.dump(R,open('results.json','w'))
