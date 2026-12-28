from pathlib import Path
import re,json,html,os,sys,unicodedata
ROOT=os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
BASE='https://torontocookies.ca'
e=lambda s:html.escape(str(s))
# Track only the canonical production host. Local/preview/CI pages must never
# load the SDK. Owners and testers can opt out per browser using ?internal=1,
# and restore tracking with ?internal=0 (neither toggle visit is tracked).
POSTHOG = """<script>
(function(){
if(location.hostname !== 'torontocookies.ca') return;
var params = new URLSearchParams(location.search);
var internal = params.get('internal');
try{
    if(internal === '1') localStorage.setItem('tc_internal_traffic','1');
    if(internal === '0') localStorage.removeItem('tc_internal_traffic');
    if(localStorage.getItem('tc_internal_traffic') === '1') return;
}catch(err){}
if(internal === '1' || internal === '0' || navigator.webdriver === true ||
   location.hash.includes('/') || params.get('demo') === '1' ||
   location.pathname === '/staging' || location.pathname.startsWith('/staging/')) return;
!function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="capture identify alias people.set people.set_once set_config register register_once unregister opt_out_capturing has_opted_out_capturing opt_in_capturing reset isFeatureEnabled onFeatureFlags getFeatureFlag getFeatureFlagPayload reloadFeatureFlags group getSurveys onSessionId".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
posthog.init('%s',{api_host:'%s',person_profiles:'identified_only'});
posthog.register({site:'torontocookies.ca',site_env:'production'});
})();
</script>""" % ('phc_sKd9PxBNJ2WvbEzjkErxoSaaoBCikwiSHFm4xSyjnF9r', 'https://us.i.posthog.com')

template=Path('assets/home.inc').read_text()
data=json.loads(Path('assets/catalog.json').read_text())
b=data['brands']
items=data['items']
def slug(x):
    return re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFD',x).encode('ascii','ignore').decode().lower()).strip('-')
def link(i):
    return '/bakeries/'+slug(b[i][0])+'/'
def classify(row):
    i,title,c,u,t,url=row
    s=(title+' '+t).lower()
    def has(r):return bool(re.search(r,s))
    tags=[]
    for tag,pat in [('Custom','custom|design|branded|logo|printed|favo[u]?r|personalized|hand-piped|decorated'),('Logo','logo|corporate|printed|brand'),('Gifts','gift|box|tin\\b|bouquet|basket|jar|crate|occasion|packaged|assort|tray|platter|sampler|mixed|thank you|thank-you|thinking of you|birthday|festive'),('Bulk','tray|platter|bulk|corporate|case|24 |48 |18 cookies|dozen|mini bites|assortment|individually wrapped'),('Same day','same.day'),('Holiday','holiday|christmas|snowman|snowball|peppermint|gingerbread|santa|rudolph|winter|candy cane|ornament'),('Birthday','birthday|funfetti|confetti|sprinkle|party|cookie cake|monster|unicorn|decorating kit'),('Chocolate chip','choc(olate|o)? (chunk|chip)|choco chunk|classic chip'),('Chocolate','choc|nutella|brownie|oreo|ferrero|rees|skor|mars |smores|s.mores|toblerone|caramilk|crinkle'),('Stuffed','stuffed|filled|filling|nutella|hazelnut explosion|dubai chocolate'),('Shortbread','shortbread|sablé'),('Matcha','matcha'),('Vegan',r'\bvegan\b'),('Gluten-free','gluten.free'),('Seasonal','december|weekly'),('Caramel','caramel|toffee|skor|caramilk'),('Fruit','berry|cherry|lemon|orange|apple|coconut|raisin')]:
        if has(pat) or (tag=='Shortbread' and i==13) or (tag in ('Vegan','Gluten-free') and tag in b[i][4].split()):tags.append(tag)
    if 'Custom' in tags and 'Custom' not in b[i][4] and i!=5:tags.remove('Custom')
    if 'Logo' in tags and 'Custom' not in tags:tags.remove('Logo')
    if 'Bulk' not in tags and ('dozen' in u or '18 cookies' in u):tags.append('Bulk')
    return tags
seen=set()
for j,row in enumerate(items):
    key=slug(b[row[0]][0]+' '+row[1])
    if key in seen:key+='-'+str(j)
    seen.add(key)
    row.extend([key,classify(row)])
for i,brand in enumerate(b):brand.append(link(i))
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
def referral(url,content):
    parts=urlsplit(url)
    assert parts.scheme=='https' and parts.hostname
    args=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if not k.lower().startswith('utm_')]
    args.extend([('utm_source','torontocookies.ca'),('utm_medium','referral'),('utm_campaign','cookie_directory'),('utm_content',content)])
    return urlunsplit(parts._replace(query=urlencode(args)))
pages={}
from datetime import date
feed=json.loads(Path('assets/feed.json').read_text())
data.update(feed)
data.update(json.loads(Path('assets/areas.json').read_text()))
def stamp(d):
    return date.fromisoformat(d).strftime('%b %d, %Y')
def checked(row):
    return feed['checks'].get(row[6],feed['initial'][str(row[0])])
def guide(path,title,description,rows,tip):
    if not rows:return
    details='<section class="priceguide"><h2>'+e(tip)+'</h2>'
    for r in rows:
        i,name,price,unit,_,_,key,tags=r
        details+='<div><a href="/?cookie='+key+'">'+e(name)+'</a><span>'+e(b[i][0])+' · '+e(b[i][1].replace('|',' / '))+'</span><strong>'+('$%.2f'%price if price else 'Ask bakery')+' '+e(unit)+'</strong><small>Checked '+stamp(checked(r))+'</small></div>'
    page(path,title,description,'info',content=details+'</section><p>Prices in CAD before delivery. Confirm stock and pickup with the bakery.</p><div class="links"><a class="btn" href="/">Compare near me →</a></div>')
def signup(footer=False):
    heading='The Toronto Cookie Drop' if footer else 'Get the next Cookie Drop'
    link='<a href="/cookie-drop/">Read the latest issue →</a>' if footer else ''
    return f'''<section class="dropbox" id="drop-box" aria-labelledby="drop-heading" hidden>
<div class="drop-copy"><h2 id="drop-heading">{heading}</h2><p>What’s new at GTA bakeries, where to find it and what it costs.</p>{link}</div>
<button class="btn" type="button" hidden>Confirm</button>
<form class="ph-no-capture ph-mask" method="post" action="/api/drop.php" hidden>
<input type="hidden" name="action" value="join"><input type="hidden" name="website">
<label for="drop-address">Email address</label><input class="ph-no-capture ph-mask" placeholder="Your email address" type="email" id="drop-address" name="email" autocomplete="email" maxlength="254" required>
<label><input type="checkbox" name="consent" value="yes" required><span id="terms"></span></label>
<small id="sender"></small><button class="btn" type="submit">Subscribe</button>
<small>We use your email for the newsletter and to record your choice. We don’t share it with bakeries.</small></form><div role="status"></div></section>'''

def page(path,name,desc,mode='items',pick='',content='',after='',fallback=''):
    updated=stamp(max(checked(r) for r in items if mode!='brand' or r[0]==pick))
    reading='<div class="reading"><a href="/guides/six-cookies-toronto/">Six cookies for $30 or less</a><a href="/guides/chocolate-chip-toronto/">Chocolate chip prices</a><a href="/new-cookies/">New listings</a><a href="/popular-cookies/">Most clicked</a></div>'
    home=not path
    intro='<div class="hero"><h1>Find your next <em>Toronto Cookie</em></h1><p>Browse '+str(len(items))+' cookies and gifts from '+str(len(b))+' bakeries across Toronto and the GTA.</p></div>' if home else '<div class="wrap intro"><a href="/">Explore</a>  /  '+e(name)+'<h1>'+e(name)+'</h1><p>'+e(desc)+'</p></div>'
    title=name+' | Toronto Cookies' if not home else 'Toronto Cookies | Find Cookies and Bakeries Across the GTA'
    extra=''
    if mode=='map':extra='<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script defer src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>'
    if mode=='saved' or path=='thanks' or path=='404.html':extra+='<meta name="robots" content="noindex">'
    if mode in ('items','custom','week') and not fallback:
        choices=[x for x in items if not pick or pick in x[7]]
        fallback='<ul>'+''.join('<li><a href="'+link(x[0])+'">'+e(x[1])+' · '+e(b[x[0]][0])+'</a></li>' for x in choices[:8])+'</ul>'
    url=BASE+'/'+(path+'/' if path else '')
    tracking=POSTHOG.replace('person_profiles:', 'autocapture:false,disable_session_recording:true,person_profiles:')
    if path=='cookie-drop':
        tracking=''
    newsletter='' if path=='cookie-drop' else signup(footer=True)
    values=locals().copy()
    values.update(title=e(title),page=path,desc=e(desc),hidden='hidden' if mode=='info' else '',pick=str(pick))
    pages[path]=re.sub(r'\{\{(\w+)\}\}',lambda m:values[m[1]],template)
def cta():
    return '<aside><div><h2>Need a custom order?</h2><p>Tell us what you need and we’ll ask local bakers for quotes.</p></div><a class="btn" href="#request">Ask for quotes →</a></aside>'
def build():
    page('','Explore cookies','Discover cookie flavours, local bakeries, gift boxes and custom cookie prices across Toronto and the GTA.',after=cta())
    page('bakeries','Bakeries','Browse local shops and independent bakers. Pick a bakery to see its cookies, prices and ordering details.','brands',fallback=''.join('<a href="'+link(i)+'">'+e(x[0])+'</a> ' for i,x in enumerate(b)))
    for i,(name,area,url,note,service,href) in enumerate(b):
        rows=[r for r in items if r[0]==i]
        fallback='<ul>'+''.join('<li><a href="'+e(referral(r[5] or url,r[6]+'__menu'))+'">'+e(r[1])+'</a>'+(' · $%g '%r[2]+e(r[3]) if r[2] else '')+'</li>' for r in rows)+'</ul>'
        page(href.strip('/'),name,area.replace('|',', ')+' · '+note,'brand',i,'<div class="links"><a class="btn out" data-placement="profile" data-shop="'+str(i)+'" href="'+e(referral(url,slug(name)+'__profile'))+'" target="_blank" rel="noopener">Visit bakery ↗</a><a href="https://www.google.com/maps/search/?api=1&amp;query='+slug(name+' '+area.split('|')[0]+' Ontario').replace('-','+')+'" target="_blank" rel="noopener">Find on Google Maps ↗</a></div>',cta() if 'Custom' in service else '',fallback)
    page('map','Cookie map','Pick an area to see its bakeries. Pins show area centres. Open a bakery for directions or pickup details.','map',content='<div id="map">Choose an area below to browse local bakeries.</div><div id="places"></div>')
    page('saved','Saved cookies','Your saved cookies stay in this browser. Select two or more cookies to compare prices.','saved')
    page('this-week','On the menu this week','Get Stuffed has six flavours on its year-end menu in Mississauga. Check its order form for pickup dates and availability.','week','Seasonal','<div id="stamp">Menu check · December 28, 2026</div>')
    page('for-bakers','For bakers','Add your bakery, correct a listing or let us know what’s on your menu this week. Listings are free.','info',content="""<div class="story"><h2>Get listed</h2><p>Share your shop name, area and what you bake. Include your menu link and any prices you’d like us to check. We’ll confirm the details by email.</p><a href="#bakers" class="btn">Add or update a bakery</a><h2>Already booked?</h2><p>Give customers a referral link so they can find another baker for their date. You can also sign up to receive requests when you have room. You set the price and collect payment.</p><a href="#bakers">Get a referral link →</a></div>""")
    page('about','About Toronto Cookies','An independent directory of cookies, cookie gifts and local bakers across the Greater Toronto Area.','info',content="""<div class="story"><h2>How we check listings</h2><p>We read bakery menus and order pages. Each listing links back to its source. We link to bakery photos. “Bakery example” means the photo shows a sample design or assortment. We label illustrations separately.</p><h2>How prices work</h2><p>All prices are in Canadian dollars. We list a starting price or a specific pack size when the bakery publishes one. A per-cookie price helps compare packs. It doesn’t mean the shop sells singles.</p><p>You order directly from the bakery. We don’t charge you for browsing or requesting quotes. No one paid to appear in this directory.</p><a href="/for-bakers/">Suggest a correction →</a></div>""")
    faq=[('Can I buy cookies here?','Open a listing and follow the bakery link to order. The bakery handles payment, pickup and delivery.'),('Is the price for one cookie?','Look for the pack size beside the price. Check the bakery for minimum orders, tax, packaging and delivery fees.'),('Which shops can deliver today?','The same-day guide lists products that advertise this option. Confirm your address and the cutoff time with the bakery.'),('What about food allergies?','Ask the bakery directly about ingredients and shared equipment. Dietary labels reflect what bakers publish and do not guarantee allergy safety.'),('How do quotes work?','Send a request and we’ll check with bakers. They see your order details. We share your contact details with the baker you choose for an introduction. A quote does not reserve a date.'),('Are these photos of the actual cookies?','Photos come from the bakeries. A bakery example shows a sample design or assortment. An illustration shows the style of cookie. Select a cookie photo to visit the bakery or its name to see details here.'),('How do I save a cookie?','Tap the heart on a cookie. Open Saved in the same browser to see your picks and compare prices.')]
    page('faq','Common questions','How to use the directory, compare prices and contact a bakery.','info',content='<div class="story">'+''.join('<details><summary>'+q+'</summary><p>'+a+'</p></details>' for q,a in faq)+'</div>')
    prices='<div class="calc"><label>How many decorated cookies?<input id="quantity" type="number" min="1" max="10000" value="24"></label><div id="estimates"></div><small>Estimates use the baker’s starting rate and minimum order, rounded up to whole dozens or half-dozens. Confirm quantities, design fees and tax with the baker.</small></div>'
    for path,title,desc,tag in guides:
        page(path,title,desc,'custom' if tag in ('Custom','Logo','Bulk') else 'items',tag,prices if path in ['custom-cookie-prices-toronto','custom-cookies'] else '',cta() if tag in ('Logo','Custom','Bulk','Birthday') else '')
    page('thanks','Request received','Save the private link from your request to check for quotes. Contact us if you need help.','info',content='<p class="story"><a href="/">Back to the directory →</a></p>')
    page('404.html','We couldn’t find that page','Try a different cookie or browse the bakery directory.','info',content='<p class="story"><a class="btn" href="/">Explore cookies</a></p>')
    active=[r for r in items if not data['availability'].get(r[6])]
    def picks(ids):
        return sorted([r for r in active if r[6] in ids and r[2]],key=lambda r:r[2])
    six=[r for r in picks(feed['six']) if r[2]<=30 and '6' in r[3] and 'min' not in r[4]]
    guide('guides/six-cookies-toronto','Six cookies for $30 or less in the GTA','Compare six-packs before delivery. Look for a single flavour if everyone agrees, or an assorted box if you’re sharing.',six,'One box, six cookies. The lowest price here works out to $%.2f each.'%(six[0][2]/6))
    singles=[r for r in active if r[3]=='each' and 'Chocolate chip' in r[7] and r[2] and 'min' not in r[4]]
    single=sorted(singles,key=lambda r:r[2])
    guide('guides/chocolate-chip-toronto','Chocolate chip cookie prices in Toronto','Compare single chocolate chip and chunk cookies. Weight varies by bakery, so the lowest price may mean a smaller cookie.',single,'$%.2f to $%.2f for a single cookie'%(single[0][2],single[-1][2]))
    added=feed['added']
    guide('new-cookies','New cookies in the directory','These are the latest additions to Toronto Cookies. Some are longtime favourites at the bakery.',sorted([r for r in active if r[6] in added],key=lambda r:added[r[6]],reverse=True)[:20],'Added '+stamp(max(added.values())))
    trending=[r for k in feed['popular'] for r in active if r[6]==k]
    if trending:
        guide('popular-cookies','Most clicked cookies in Toronto','Ranked by distinct visitors who clicked through to a bakery over 30 days. Sales and reviews are separate.',trending,'30 days ending '+stamp(feed['through']))
    else:
        page('popular-cookies','Most clicked cookies in Toronto','We’ll publish the first list when at least five cookies have each drawn ten different visitors to a bakery in 30 days.','info',content='<div class="links"><a class="btn" href="/new-cookies/">See new listings →</a></div>')
        pages['popular-cookies']=pages['popular-cookies'].replace('</head>','<meta name="robots" content="noindex"></head>')
    drop=json.loads(Path('assets/drop.json').read_text())
    article='<article class="issue"><small>'+stamp(drop['date'])+'</small><h2>'+e(drop['subject'])+'</h2><p>'+e(drop['intro'])+'</p>'
    for label,key,note in drop['picks']:
        row=next((r for r in active if r[6]==key),None)
        if not row:continue
        i,name,price,unit=row[:4]
        article+='<section><small>'+e(label)+'</small><h2><a href="/?cookie='+e(key)+'">'+e(name)+'</a></h2><b>'+e(b[i][0])+' · '+('$%.2f '%price+e(unit) if price else 'Check menu')+'</b><p>'+e(note)+'</p></section>'
    article+='<a class="btn" href="'+e(drop['link'])+'">'+e(drop['label'])+' →</a><p>Prices before delivery. Confirm stock and pricing with the bakery.</p></article>'
    page('cookie-drop','The Toronto Cookie Drop','A weekly look at new cookies, interesting flavours and what they cost around the GTA.','info',content=signup()+article)
    paths=[]
    for path,content in pages.items():
        out=Path(path)/'index.html' if path!='404.html' else Path(path)
        out.parent.mkdir(exist_ok=True,parents=True);out.write_text(content)
        if (trending or path!='popular-cookies') and path not in ['404.html','thanks','saved','for-bakers','about','faq']:paths.append('/'+(path+'/' if path else ''))
    Path('assets/listings.js').write_text('window.catalog='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';')
    Path('sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+BASE+p+'</loc></url>\n' for p in paths)+'</urlset>')
    Path('llms.txt').write_text('# Toronto Cookies\n\nGTA cookie directory. Order directly from each bakery. Check prices, allergens and stock with the bakery.\n\n'+'\n'.join('- '+BASE+p for p in paths))
    print(len(pages),'pages',len(b),'bakeries',len(items),'listings')
guides=[
('custom-cookies','Custom cookies','Compare bakers by style, price and minimum order. For a firm quote, send your design and date.','Custom'),
('custom-cookie-prices-toronto','Custom cookie prices in Toronto','See what a small order could cost once you account for each bakery’s minimum.','Custom'),
('bulk-cookie-orders-toronto','Bulk cookie orders','Compare large packs and trays. Check how many pieces come in each order before you plan for a crowd.','Bulk'),
('birthday-cookies-toronto','Birthday cookies','Choose a sprinkle cookie, a box to share or a cookie cake with room for a birthday message.','Birthday'),
('logo-cookies-toronto','Logo cookies','Compare print options. Ask the baker about artwork size, a proof and the earliest pickup date.','Logo'),
('branded-event-cookies-toronto','Branded event cookies','Need one per guest? Ask about individual wrapping and how many cookies fit in each case.','Logo'),
('conference-cookies-toronto','Cookies for conferences','Check minimums for printed cookies and leave time for your team to approve the proof.','Logo'),
('corporate-cookie-gifts-toronto','Corporate cookie gifts','Compare gift boxes for clients and teams. Ask about shipping to multiple addresses before you pay.','Gifts'),
('client-appreciation-cookies-toronto','Client thank-you gifts','Look for a box that fits your budget. Ask if the bakery can include a note and leave out the receipt.','Gifts'),
('client-cookie-gift-pack-toronto','Cookie packs for clients','Choose a pack size and confirm how many addresses the bakery can handle on your delivery date.','Gifts'),
('corporate-christmas-cookies-toronto','Corporate Christmas cookies','Check seasonal tins and cookies. Ask about volume discounts and the last day to submit a list of recipients.','Holiday'),
('holiday-cookie-gift-box-toronto','Holiday cookie boxes','Browse seasonal boxes and tins. Some bakeries take preorders weeks before the holidays.','Holiday'),
('holiday-cookies-toronto','Holiday cookies','Look for gingerbread, peppermint and holiday sets. Seasonal items can sell out early.','Holiday'),
('guides/holiday-cookie-gift-deadlines-toronto-2026','Holiday ordering in Toronto','Check the date shown at checkout. A shipping date tells you when a box leaves the bakery. Ask when it will arrive.','Holiday'),
('cookies-for-family-in-toronto','Cookies for family','Compare mixed boxes for a family gathering. Check serving sizes and ask about allergies before ordering.','Gifts'),
('employee-appreciation-cookies-toronto','Cookies for your team','Look for trays with enough pieces for everyone or ask about wrapping individual portions.','Bulk'),
('employee-onboarding-cookies-toronto','Welcome gifts for new hires','Sending cookies for someone’s first day? Check the delivery window and building access with the baker.','Gifts'),
('office-cookie-tray-toronto','Office cookie trays','Compare trays, platters and bulk packs by size. Check the drop-off window for your meeting.','Bulk'),
('same-day-cookie-delivery-toronto','Same-day cookie delivery','These menu items advertise same-day service. Check the cutoff time and postal code on the bakery site.','Same day'),
('realtor-closing-gift-cookies-toronto','Cookies for closing day','Compare boxed gifts for new homeowners. Confirm the handover date before you schedule delivery.','Gifts'),
('thank-you-cookies-toronto','Thank-you cookies','Pick a small gift box or a tray the whole team can share.','Gifts'),
('congratulations-cookies-toronto','Congratulations cookies','Look for gift boxes or a decorated cookie with room for a short message.','Gifts'),
('get-well-cookies-toronto','Get-well cookie gifts','Check food and delivery rules with the recipient’s building or hospital before ordering.','Gifts'),
('sympathy-cookies-toronto','Sympathy cookie gifts','Browse boxes and baskets for a family. Ask about a personal note and a quiet drop-off.','Gifts'),
('just-because-cookies-toronto','Cookies to send a friend','Look through smaller boxes and treats for a friend. Confirm pickup or delivery with the bakery.','Gifts'),
('gift-boxes','Cookie gift boxes','Compare boxes, tins and trays. Prices don’t include delivery.','Gifts'),
('send','Send a cookie gift','Choose a gift and order from the bakery. Confirm they deliver to the recipient’s address.','Gifts'),
('order','Plan a custom order','Compare prices below or ask local bakers for a quote.','Custom')]
def check():
    errors = []
    req = ["index.html", "404.html", ".htaccess", "robots.txt", "robots-staging.txt", "sitemap.xml", "llms.txt",
           "CREDITS.md", "api/order.php", "assets/site.css", "assets/site.js", "assets/logo.png",
           "assets/hero.webp", "assets/hero-800.webp", "assets/gift-box.webp", "assets/office-tray.webp", "assets/client-gifts.webp", "assets/gourmet-gift-box.webp", "assets/assorted-cookie-tray.webp", "assets/ribbon-gift-boxes.webp", "assets/printed-logo-cookies.webp", "assets/decorated-cookie-designs.webp", "assets/welcome-gift-box.webp", "assets/realtor-house-key.webp", "assets/christmas-cookie-box.webp", "assets/wrapped-event-cookies.webp", "assets/thank-you-cookie-box.webp", "assets/bakery-assortment.webp", "assets/cookie-gift-tin.webp",
           "assets/fonts/poppins-400.woff2", "assets/fonts/poppins-600.woff2", "assets/fonts/poppins-700.woff2",
           "_legacy-2022/index.html", "_legacy-2022/assets/torontocookies.jpg"]
    for r in req:
        if not os.path.exists(os.path.join(ROOT, r)):
            errors.append("missing " + r)
    htmls = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in (".git", ".github", "_legacy-2022", "node_modules")]
        htmls += [os.path.join(d, f) for f in files if f.endswith(".html")]
    for fpath in htmls:
        rel = os.path.relpath(fpath, ROOT)
        s = open(fpath, encoding="utf-8").read()
        if s.count("<h1") != 1: errors.append(f"{rel}: expected exactly one <h1>")
        t = re.search(r"<title>(.*?)</title>", s)
        if not t or not (15 <= len(html.unescape(t.group(1))) <= 70): errors.append(f"{rel}: title length")
        dm = re.search(r'<meta name="description" content="(.*?)">', s)
        if not dm or not (20 <= len(html.unescape(dm.group(1))) <= 170): errors.append(f"{rel}: description length {len(dm.group(1)) if dm else 0}")
        if '<link rel="canonical"' not in s: errors.append(f"{rel}: no canonical")
        for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try: json.loads(blk)
            except Exception as ex: errors.append(f"{rel}: bad JSON-LD {ex}")
        if s.count('id="drop-box"')!=1 or s.count('src="/assets/drop.js?')!=1:errors.append(f"{rel}: expected one Cookie Drop form and script")
        if rel!="cookie-drop/index.html" and 'id="drop-box"' not in s.partition('<footer>')[2]:errors.append(f"{rel}: missing footer signup")
        if rel=="cookie-drop/index.html":
            if "posthog.init(" in s or 'id="drop-box"' not in s:errors.append('Cookie Drop privacy or form check failed')
        elif s.count(POSTHOG.replace('person_profiles:', 'autocapture:false,disable_session_recording:true,person_profiles:')) != 1:
            errors.append(f"{rel}: missing or stale guarded PostHog snippet")
        for href in re.findall(r'(?:href|src)="(/[^"#?]*)', s):
            target = os.path.join(ROOT, href.lstrip("/"))
            if href.endswith("/"): target = os.path.join(target, "index.html")
            if not os.path.exists(target): errors.append(f"{rel}: broken internal link {href}")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    for loc in re.findall(r"<loc>(.*?)</loc>", sm):
        p = loc.replace(BASE, "").lstrip("/")
        if not os.path.exists(os.path.join(ROOT, p, "index.html") if (p == "" or p.endswith("/")) else os.path.join(ROOT, p)):
            errors.append("sitemap points to missing page " + loc)
    if "Disallow: /\n" not in open(os.path.join(ROOT, "robots-staging.txt")).read():
        errors.append("robots-staging.txt must disallow everything")
    if re.search(r"^Disallow: /\s*$", open(os.path.join(ROOT, "robots.txt")).read(), re.M):
        errors.append("production robots.txt blocks the whole site")
    if errors:
        print("QA FAILED:\n  " + "\n  ".join(errors)); sys.exit(1)
    print(f"QA OK: {len(htmls)} pages, schema, links, sitemap, robots")

if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
