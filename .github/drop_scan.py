"""Run from the repo root. stdout is a candidate report, never a published menu."""
import json,subprocess,re,concurrent.futures,urllib.parse as url,urllib.robotparser as rp,time
from datetime import datetime,timezone
from html.parser import HTMLParser
from pathlib import Path
data=json.loads(Path('assets/catalog.json').read_text())
agent='TorontoCookiesMenuBot'
def fetch(u):
    p=subprocess.run(['curl','--proto','=https','--proto-redir','=https','--max-redirs','3','--max-filesize','6000000','-sL','-A',agent+' (+https://torontocookies.ca/about/)','--max-time','12','-w','%{http_code}',u],capture_output=True)
    if p.returncode:raise ValueError('fetch failed')
    return p.stdout[:-3].decode('utf8','replace'),int(p.stdout[-3:])
class Menu(HTMLParser):
    def __init__(self):
        super().__init__();self.links=set()
    def handle_starttag(self,tag,attrs):
        h=dict(attrs).get('href') or ''
        if tag=='a' and re.search(r'cookie|shortbread|biscuit',h,re.I):self.links.add(h)
def scan(pair):
    i,b=pair;site=b[2];base=url.urljoin(site,'/');rows=[r for r in data['items'] if r[0]==i]
    result={'shop':b[0],'source':site,'review':[]}
    try:
        rules,status=fetch(base+'robots.txt')
        if status not in [200,404]:raise ValueError('check robots manually')
        robot=rp.RobotFileParser();robot.parse(rules.splitlines() if status==200 else [])
        def get(u):
            if not robot.can_fetch(agent,u) or (robot.crawl_delay(agent) or 0)>3:raise ValueError('review manually')
            time.sleep(max(1,robot.crawl_delay(agent) or 0))
            return fetch(u)
        known={r[5].split('/products/')[-1].split('?')[0]:r for r in rows if '/products/' in r[5]}
        if known or i<15:
            raw,status=get(base+'products.json?limit=250')
            if status!=200:raise ValueError('feed HTTP '+str(status))
            products=json.loads(raw)['products']
            result['sample']=len(products)
            if not products:raise ValueError('empty feed')
            for p in products:
                slug=p['handle'];r=known.get(slug)
                if not r and not re.search('cookie|biscuit|shortbread',p['title']+' '+str(p.get('product_type')),re.I) and i!=0:continue
                prices=[v['price'] for v in p['variants'] if v.get('available') is True]
                if not r or not prices or (r[2] and float(r[2]) not in map(float,prices)):
                    result['review'].append(['unmatched' if not r else 'check price or stock',p['title'],prices[:4],base+'products/'+slug])
            result['not_seen']=sorted(set(known)-{p['handle'] for p in products})
        else:
            raw,status=get(site)
            if status!=200:raise ValueError('menu HTTP '+str(status))
            parser=Menu();parser.feed(raw)
            result['sample']=len(parser.links)
            for h in sorted(parser.links):
                u=url.urljoin(site,h).split('#')[0].split('?')[0]
                if url.urlsplit(u).netloc==url.urlsplit(base).netloc and u not in {r[5] for r in rows}:
                    result['review'].append(['check menu link',u])
            if not parser.links:result['manual']='no readable cookie links'
    except Exception as exc:result['manual']=str(exc)[:100]
    return result
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        print(json.dumps({'checked':datetime.now(timezone.utc).isoformat(),'bakeries':list(pool.map(scan,enumerate(data['brands'])))},ensure_ascii=False,indent=1))
