(()=>{
'use strict';
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],{mode,page,pick}=document.body.dataset;
const icons={heart:'M20.8 4.7a5.4 5.4 0 0 0-7.6 0L12 6l-1.2-1.3a5.4 5.4 0 0 0-7.6 7.7L12 21l8.8-8.6a5.4 5.4 0 0 0 0-7.7Z',pin:'M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5',menu:'M3 6h18M3 12h18M3 18h18',close:'M5 5l14 14M5 19L19 5',tune:'M3 6h4m4 0h10M3 17h10m4 0h4M7 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0M13 17a2 2 0 1 0 4 0 2 2 0 1 0-4 0',sort:'M7 3v18m-4-4 4 4 4-4M17 21V3m-4 4 4-4 4 4'};
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="${icons[k]}"/></svg>`;
$$('[data-i]').forEach(x=>x.innerHTML=icon(x.dataset.i));
$('#menu').onclick=e=>e.currentTarget.setAttribute('aria-expanded',$('#nav').classList.toggle('open'));
$$('nav a').forEach(a=>{if(a.pathname===location.pathname)a.setAttribute('aria-current','page')});
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[’']/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const load=k=>{try{return new Set(JSON.parse(localStorage.getItem(k)||'[]'))}catch{return new Set()}};
const save=(s,k,x)=>{s.has(x)?s.delete(x):s.add(x);try{localStorage.setItem(k,JSON.stringify([...s]))}catch{alert('Your browser could not save this for your next visit.')}};
const likes=load('tc-hearts'),following=load('tc-shops'),count=()=>$('#count').textContent=likes.size||'';
count();
const demo=new URLSearchParams(location.search).get('demo')==='1';
if(demo)$$('a[href^="/"]').forEach(a=>{const u=new URL(a.href);u.searchParams.set('demo','1');a.href=u.href});
if(mode==='info')return;
const track=(event,p={})=>{if(!demo&&window.posthog&&!location.hash.includes('/'))window.posthog.capture('directory_'+event,p)};
const {brands:B,items:raw}=window.catalog;
const areas=[...new Set(B.flatMap(b=>b[1].split('|')))].sort(), money=v=>'$'+Number(v).toFixed(2);
const isBrand=['brands','map'].includes(mode);
const urlFor=s=>s+(demo?'?demo=1':'');
const pics=['decorated-cookie-designs','gift-box','bakery-assortment','thank-you-cookie-box','christmas-cookie-box','printed-logo-cookies','cookie-gift-tin','office-tray','client-gifts','assorted-cookie-tray','gourmet-gift-box','realtor-house-key','wrapped-event-cookies'];
function imageKey(i,s,t){
 if(/logo|printed|branded|corporate/.test(s))return 21;
 if(/gift|tray|assort|tin\b|box|jar|platter|bouquet|basket|crate|mix\b/.test(s))return /holiday|christmas/.test(s)?20:/tray|platter/.test(s)?23:/jar|tin\b/.test(s)?22:/thank|signature/.test(s)?19:[17,18,24,25,26][i%5];
 if(t.includes('Custom')||/sugar|decorat|favou?r|icing|kit\b/.test(s))return /holiday|christmas|snow|gingerbread|santa|rudolph/.test(s)?20:16;
 const tests=[[/ube/,1],[/matcha|pandan/,4],[/red velvet/,6],[/marshmallow|s.mores|campfire|smores/,11],[/oreo|creamio|cookies.*cream/,7],[/pistachio|dubai/,13],[/raspberry|berry|cherry/,15],[/peanut|pb cup|reese/,5],[/oat|granola|breakfast/,8],[/shortbread|sabl|butter cookie|vanilla|almond|lemon/,12],[/ginger|molasses|snickerdo|cinnamon/,14],[/caramel|skor|toffee|caramilk|biscoff/,9],[/confetti|funfetti|sprinkle|unicorn|birthday/,2],[/monster|m&m|mini egg|pride|rainbow/,10],[/dark|truffle|brownie|double|triple|nutella|chocolate melt|crinkle|ferrero|hazelnut/,3],[/choc|chunk/,0]];
 return tests.find(([re])=>re.test(s))?.[1]??[25,18,0,26,23][i%5];
}
const illustration=n=>`<div class="pic" aria-hidden="true" style="${n<16?'--xy:'+(n%4)*100/3+'% '+Math.floor(n/4)*100/3+'%':'--pic:url(/assets/'+pics[n-16]+'.webp);--size:cover'}"></div>`;
const priority=[[1,'Chocolate Chip Cookie'],[15,'Ooh Bae'],[2,'Koala Matcha Cookie'],[3,'Double chocolate'],[0,'Red Velvet'],[4,'Funfetti Cookies'],[16,'Sticky Toffee Pudding'],[5,'Baked Oatmeal Chocolate Chip Cookies'],[56,'Sourdough Chocolate Chip Cookie'],[6,'Chocolate Chunk Cookie'],[27,'Custom cookies'],[58,'Danish Butter Cookie · Raspberry'],[14,'Signature Cookie Gift Box - 6 (Same Day Delivery)']];
const seen={},list=raw.map(([i,name,price,unit,hint,source,id,tags],j)=>{
 const [shop,place,site,note,services,href]=B[i],s=(name+' '+hint).toLowerCase();
 const n=unit==='each'||unit.startsWith('each at')?1:['dozen','1 dozen'].includes(unit)?12:['2-dozen','2 dozen'].includes(unit)?24:Number(unit.match(/(?:box of )?(\d+)\s*(?:pack|pk|cookies?|fatties|pieces|$)/i)?.[1]||0);
 const minimum=Number(hint.match(/min(\d+)/)?.[1]||0);
 const rate=n&&price?price/n:0;
 const rank=priority.findIndex(([k,v])=>i===k&&name===v);
 const order=rank<0?100+(seen[i]=(seen[i]||0)+1)*1000+i:rank;
 return {status:window.catalog.availability?.[id],example:window.catalog.examples?.includes(id),photo:window.catalog.photos?.[id],i,name,shop,price,unit,rate,minimum,id,place,site,note,source:source||site,href:urlFor(href),tags,services,img:imageKey(i,s,tags),order,terms:norm([name,hint,shop,place,tags.join(' '),services.replace('Custom','')].join(' ')),pack:tags.includes('Custom')?'Custom':n===1&&!minimum?'Single':n===12?'Dozen':n>1||tags.includes('Gifts')?'Pack':''}
}).sort((a,b)=>a.order-b.order);
 const coords={'Toronto':[43.655,-79.383],'Ajax':[43.85,-79.02],'Aurora':[44,-79.47],'Brampton':[43.69,-79.76],'Burlington':[43.33,-79.8],'Etobicoke':[43.64,-79.54],'Markham':[43.87,-79.26],'Mississauga':[43.59,-79.64],'Newmarket':[44.05,-79.46],'North York':[43.77,-79.41],'Oakville':[43.45,-79.69],'Pickering':[43.84,-79.09],'Richmond Hill':[43.88,-79.44],'Scarborough':[43.77,-79.25],'Vaughan':[43.81,-79.56]};
const byId=new Map(list.map(x=>[x.id,x])), q=$('#q'),area=$('#area'),sort=$('#sort'),grid=$('#grid'),dialog=$('#detail');
const {prefixes,bakeries,checks,initial,added,nutrition}=window.catalog;
const postal=$('#postal'),radius=$('#radius'),hint=$('#locationHint'),defaultHint=hint.textContent;
let prefix='';
const rad=n=>n*Math.PI/180;
function km([a,b],[c,d]){
 return 12742*Math.asin(Math.hypot(Math.sin(rad(c-a)/2),Math.sqrt(Math.cos(rad(a))*Math.cos(rad(c)))*Math.sin(rad(d-b)/2)));
}
const distances=new Map();
function locate(value){
 const code=value.toUpperCase().trim().replace(/\s/g,'');
 if(!/^[LM]\d[ABCEGHJKLMNPRSTVWXYZ](?:\d[ABCEGHJKLMNPRSTVWXYZ]\d)?$/.test(code)||!prefixes[code.slice(0,3)]){
   hint.textContent='Enter a local postal code like L4G or M5V 2T6.';postal.setAttribute('aria-invalid','true');postal.focus();return false
 }
 prefix=code.slice(0,3);postal.value=prefix;postal.removeAttribute('aria-invalid');
 B.forEach((brand,i)=>{
   const spots=bakeries[i]?.map(k=>[k,prefixes[k]])||brand[1].split('|').map(k=>[k+' centre',coords[k]]);
   const [distance,label]=spots.map(([key,point])=>[km(prefixes[prefix],point),key]).sort((a,b)=>a[0]-b[0])[0];
   distances.set(i,{distance,label})
 });
 radius.disabled=false;$('#forget').hidden=false;
 hint.textContent='From '+prefix+' · Approximate straight-line distances to postal areas or town centres.';
 try{sessionStorage.setItem('tc-area',prefix)}catch{}
 sort.value='near';update();return true
}
function clearNear(){
 prefix='';postal.value='';postal.removeAttribute('aria-invalid');radius.value='';radius.disabled=true;$('#forget').hidden=true;
 distances.clear();hint.textContent=defaultHint;if(sort.value==='near')sort.selectedIndex=0;
 try{sessionStorage.removeItem('tc-area')}catch{}
}
function distanceText(x){
 if(!prefix)return '';
 const {distance,label}=distances.get(x.i);
 return '<small class="miles">'+(distance===0?'Same area':distance<1?'Under 1 km':'≈ '+Math.round(distance)+' km')+' · '+esc(label)+'</small>'
}
const dateFor=x=>checks[x.id]||initial[x.i];
const formatDate=d=>new Date(d+'T12:00:00Z').toLocaleDateString('en-CA',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
const score=x=>{try{return Number(localStorage.getItem('tc-rate-'+x.id))||0}catch{return 0}};
function facts(x){
 const info=nutrition[x.id];
 return '<p>'+(info?esc(info.calories)+' Cal · <a class="out" '+outbound(x,'nutrition')+' target="_blank" rel="noopener">Bakery menu ↗</a> · Serving size unspecified.':'Calories per serving unavailable.')+'</p>'
}

let chip='',limit=16,comparison=new Set();
areas.forEach(a=>area.add(new Option(a,a)));
if(mode==='brand'){
 const follow=$('#follow'),label=()=>{follow.textContent=following.has(B[pick][5])?'Following ✓':'Follow bakery';follow.setAttribute('aria-pressed',following.has(B[pick][5]))};
 follow.onclick=()=>{save(following,'tc-shops',B[pick][5]);label();track('follow',{bakery:B[pick][0]})};label();
}
if(mode==='week' && new Date()>new Date('2026-12-28T05:00:00Z')){
 $('#stamp').textContent='Past menu · December 23, 2026. Visit each shop for this week’s flavours.';$('.intro h1').textContent='The last menu check';
}
const favourite=x=>`<button class="like" data-save="${x.id}" aria-label="Save ${esc(x.name)}" aria-pressed="${likes.has(x.id)}">${icon('heart')}</button>`;
const place=x=>`${x.status&&!isBrand?'<strong class="stock">'+esc(x.status)+'</strong>':''}<div class="meta">${icon('pin')}${esc(x.place.replaceAll('|',' · '))}</div>${distanceText(x)}`;
const cost=x=>x.price?money(x.price):'';
const covers=new Map();
for(const x of list)if(x.photo&&!covers.has(x.i))covers.set(x.i,x);
const photo=x=>{
 const image=x.photo?`<img src="${esc(x.photo)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer">`:'';
 return illustration(x.img).replace('</div>',image+(x.example?'<span class="sample">Bakery example</span>':'')+'<span class="example">Illustration</span></div>');
};
document.addEventListener('error',event=>{
 const img=event.target;
 if(img.matches?.('.pic img'))img.remove();
},true);
function outbound(x,placement){
 const link=new URL(x.source);
 for(const key of [...link.searchParams.keys()])if(/^utm_/i.test(key))link.searchParams.delete(key);
 const tags={utm_source:'torontocookies.ca',utm_medium:'referral',utm_campaign:'cookie_directory',utm_content:x.id+'__'+placement};
 for(const [key,value] of Object.entries(tags))link.searchParams.set(key,value);
 return `data-shop="${x.i}" data-product="${esc(x.id)}" data-placement="${placement}" href="${esc(link.href)}"`;
}
function trackReferral(event){
 if(event.type==='auxclick'&&event.button!==1)return;
 const a=event.target.closest('a.out[data-shop]');
 if(!a||event.defaultPrevented||location.hostname!=='torontocookies.ca')return;
 const {shop,product,placement}=a.dataset;
 const url=new URL(a.href);
 track('bakery_visit',{host:url.hostname,bakery:B[Number(shop)][0],cookie:product||null,placement,source_page:location.pathname,destination:url.origin+url.pathname,utm_content:url.searchParams.get('utm_content')});
}
document.addEventListener('click',trackReferral);
document.addEventListener('auxclick',trackReferral);
const bakeryPhoto=(x,placement='card_photo')=>`<a class="photo-link out" ${outbound(x,placement)} target="_blank" rel="noopener noreferrer" aria-label="View ${esc(x.name)} at ${esc(x.shop)} (opens in a new tab)">${photo(x)}<span class="visit" aria-hidden="true">↗</span></a>`;
function tile(x){
 if(isBrand)return `<article><a href="${x.href}">${photo(covers.get(x.i)||x)}${place(x)}<h3>${esc(x.shop)} ↗</h3><p>${esc(x.note)}</p></a></article>`;
 return `<article>${bakeryPhoto(x)}<a href="?${demo?'demo=1&':''}cookie=${x.id}" data-dish="${x.id}">${place(x)}<div class="line"><h3>${esc(x.name)}</h3><span class="price">${cost(x)}</span></div></a>${favourite(x)}<div class="row"><a href="${x.href}">${esc(x.shop)}</a><small>${x.price?esc(x.unit||'starting price'):'See menu ↗'}</small></div>${x.rate&&x.rate<x.price?'<small class="rate">'+money(x.rate)+' each</small>':''}${nutrition[x.id]?'<small class="rate">'+nutrition[x.id].calories+' Cal listed</small>':''}<label class="check"><input type="checkbox" data-compare="${x.id}" ${comparison.has(x.id)?'checked':''}> Compare</label></article>`
}
function detail(x){
 $('#inside').innerHTML=bakeryPhoto(x,'detail_photo')+`<div class="pad">${place(x)}<h2 id="dish">${esc(x.name)}</h2><a href="${x.href}">${esc(x.shop)} →</a><p><b>${x.price?(x.unit?'':'From ')+cost(x)+' '+esc(x.unit):'Check the bakery for pricing'}</b>${x.rate&&x.rate<x.price?' · '+money(x.rate)+' per cookie':''}${x.minimum?' · Minimum '+x.minimum+' cookies':''}</p><p>${esc(x.note)}</p>${facts(x)}<label class="personal">My rating <select id="stars"><option value="">Unrated</option>${[1,2,3,4,5].map(n=>'<option value="'+n+'" '+(score(x)===n?'selected':'')+'>'+n+' / 5</option>').join('')}</select></label><small>Private to this browser</small><div class="links"><a class="btn out" ${outbound(x,'detail_button')} target="_blank" rel="noopener">View at bakery ↗</a>${favourite(x)}</div><small>Menu checked ${formatDate(dateFor(x))}. Confirm the price, availability and allergens with the baker.</small></div>`;
 $('#stars').onchange=e=>{try{localStorage.setItem('tc-rate-'+x.id,e.target.value);draw()}catch{alert('Rating could not be saved.')}};
 if(!dialog.open)dialog.showModal();dialog.scrollTop=0;track('cookie_view',{cookie:x.id});
}
function address(){
 const u=new URL(location.href);u.searchParams.delete('cookie');history.replaceState(null,'',u)
}
dialog.querySelector('.close').onclick=()=>dialog.close();dialog.onclose=address;dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
const titles={brands:'Browse bakeries',map:'Nearby bakeries',saved:'Saved cookies',week:'Menu picks',brand:'On the menu',custom:'Compare options'};
$('#resultHeading').textContent=titles[mode]||(page?'Browse options':'Explore cookies');
if(isBrand){sort.options[0].text='A to Z';sort.remove(1);sort.remove(1);sort.remove(1);}else{sort.add(new Option('Price each','each'));sort.add(new Option('Newly added','recent'));sort.add(new Option('My rating','rating'));sort.add(new Option('Calories','calories'))}
sort.add(new Option('Closest to me','near'));
const base=list.filter(x=>mode==='brand'?x.i===Number(pick):!pick||x.tags.includes(pick));
const labels=['All','Chocolate chip','Stuffed','Matcha','Gifts','Custom','Chocolate','Shortbread','Vegan','Gluten-free','Caramel','Fruit','Birthday','Holiday'];
function draw(){
 let words=norm(q.value).split(' ').filter(w=>w&&!['cookie','cookies','in','near','me'].includes(w));
 let category=mode==='saved'?base.filter(x=>likes.has(x.id)):base;
 const choices=labels.filter(c=>c==='All'||(c!==pick&&category.some(x=>x.tags.includes(c))));
 $('#chips').innerHTML=choices.map((c,i)=>`<button data-chip="${i?c:''}" aria-pressed="${chip===(i?c:'')}">${c==='All'&&!isBrand?'All cookies':c==='Gifts'?'Gifts & boxes':c}</button>`).join('');
 let results=category.filter(x=>(!$('#stock').value||!x.status)&&(!$('#nutrition').value||nutrition[x.id])&&(!chip||x.tags.includes(chip))&&words.every(w=>x.terms.includes(w))&&(!area.value||x.place.split('|').includes(area.value))&&(!$('#cost').value||(x.rate&&x.rate<=Number($('#cost').value)))&&(!$('#pack').value||x.pack===$('#pack').value)&&(!$('#diet').value||x.tags.includes($('#diet').value))&&x.services.includes($('#service').value));
 if(isBrand)results=results.filter((x,n,v)=>v.findIndex(a=>a.i===x.i)===n).sort((a,b)=>a.shop.localeCompare(b.shop));
 if(radius.value&&prefix)results=results.filter(x=>distances.get(x.i).distance<=Number(radius.value));
 if(sort.value==='near'&&prefix)results.sort((a,b)=>distances.get(a.i).distance-distances.get(b.i).distance);
 if(sort.value==='recent')results.sort((a,b)=>(added[b.id]||'').localeCompare(added[a.id]||''));
 if(sort.value==='calories')results.sort((a,b)=>(nutrition[a.id]?.calories||Infinity)-(nutrition[b.id]?.calories||Infinity));
 if(sort.value==='rating')results.sort((a,b)=>score(b)-score(a));
 if(sort.value==='each')results.sort((a,b)=>(a.rate||Infinity)-(b.rate||Infinity));
 if(sort.value==='az')results.sort((a,b)=>a.name.localeCompare(b.name));
 if(['low','high'].includes(sort.value))results.sort((a,b)=>a.price&&b.price?(sort.value==='low'?1:-1)*(a.price-b.price):b.price-a.price);
 $('#total').textContent=results.length+' '+(results.length===1?'result':'results');
 $('#grid').innerHTML=results.slice(0,limit).map(tile).join('')||(mode==='saved'&&!likes.size?'<div class="empty"><h3>No saved cookies yet</h3><p>Tap the heart on a cookie to save it here.</p><a class="btn" href="/">Explore cookies</a></div>':'<div class="empty"><h3>No matches here</h3><p>Try another flavour or a wider area.</p><button class="reset">Clear filters</button> <a href="/">Explore all cookies</a></div>');
 $('#more').hidden=results.length<=limit;
 const used=['cost','pack','service','diet','radius','stock','nutrition'].filter(k=>$('#'+k).value).length+(prefix?1:0);
 $('#toggle').innerHTML=icon('tune')+'Filters'+(used?' ('+used+')':'');
 $('#summary').innerHTML=(used||area.value||chip||q.value||prefix||sort.value?'<button class="reset">Clear filters</button>':'')+(!isBrand&&comparison.size?`<button class="compare" ${comparison.size<2?'disabled':''}>Compare selected (${comparison.size})</button>`:'');
 if(mode==='saved')$('#following').innerHTML=following.size?'<b>Following</b>'+B.filter(b=>following.has(b[5])).map(b=>`<a href="${urlFor(b[5])}">${esc(b[0])} ↗</a>`).join(''):'';
 $$('[data-area]').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.area===area.value));
}
function update(){limit=16;draw()}
const desktop=window.matchMedia('(min-width: 960px)');
const panel=$('#filters'),toggle=$('#toggle');
function showFilters(open){
 panel.hidden=!open;
 toggle.setAttribute('aria-expanded',String(open));
}
function syncLayout(){showFilters(desktop.matches)}
desktop.addEventListener('change',syncLayout);
syncLayout();
toggle.onclick=()=>showFilters(panel.hidden);
$('#finder').onsubmit=e=>{e.preventDefault();update();$('#results').scrollIntoView();track('search',{location_filter:area.value,results:$('#total').textContent})};
q.oninput=update;$$('#directory select').forEach(s=>s.onchange=update);
$('#more').onclick=()=>{limit+=16;draw()};
document.addEventListener('change',e=>{const id=e.target.dataset.compare;if(id){e.target.checked?comparison.add(id):comparison.delete(id);draw()}});
document.addEventListener('click',e=>{
 const el=e.target.closest('a,button');if(!el)return;
 const d=el.dataset;
 if(d.save){save(likes,'tc-hearts',d.save);comparison.delete(d.save);count();el.setAttribute('aria-pressed',likes.has(d.save));track('save',{cookie:d.save,saved:likes.has(d.save)});if(mode==='saved')draw();else $$('[data-save]').filter(n=>n.dataset.save===d.save).forEach(n=>n.setAttribute('aria-pressed',likes.has(d.save)))}
 if(d.dish&&!e.metaKey&&!e.ctrlKey){e.preventDefault();let u=new URL(location.href);u.searchParams.set('cookie',d.dish);history.replaceState(null,'',u);detail(byId.get(d.dish))}
 if(d.chip!==undefined){chip=d.chip;update()}
 if(d.area!==undefined){area.value=d.area;update();$('#results').scrollIntoView()}
 if(el.matches('.reset')){clearNear();comparison.clear();chip='';q.value='';$$('#directory select').forEach(s=>s.selectedIndex=0);update()}

 if(el.matches('.compare')){
 track('compare',{count:comparison.size});
 $('#inside').innerHTML='<div class="pad"><h2 id="dish">Compare cookies</h2><p>Starting prices before delivery</p>'+[...comparison].map(id=>byId.get(id)).map(x=>`<div class="line"><div><b>${esc(x.name)}</b><br><a href="${x.href}">${esc(x.shop)}</a>${distanceText(x)}<br>Checked ${formatDate(dateFor(x))}${score(x)?'<br>My rating '+score(x)+'/5':''}${nutrition[x.id]?facts(x):''}</div><div>${cost(x)||'Ask bakery'} ${esc(x.unit)}<br>${x.rate?money(x.rate)+' each':'Unit price unknown'}${x.minimum?'<br>Min. '+x.minimum:''}</div></div>`).join('')+'</div>';dialog.showModal()}
});

if(mode==='map'){

 $('#places').innerHTML=['',...areas].map(a=>`<button data-area="${a}">${a||'All areas'}</button>`).join('');
 if(window.L){
 const map=L.map('map',{scrollWheelZoom:false}).fitBounds(Object.values(coords),{padding:[32,32]});
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'}).addTo(map);
 areas.forEach(a=>{const n=B.filter(b=>b[1].split('|').includes(a)).length;
 L.marker(coords[a],{title:a,icon:L.divIcon({className:'pin',html:String(n),iconSize:[34,34]})}).bindTooltip(a).on('click',()=>{area.value=a;update();map.setView(coords[a],11);$('#results').scrollIntoView()}).addTo(map)})
 }else $('#map').style.height='auto'
}
if($('#quantity')){
 const calculate=()=>{const n=Number($('#quantity').value);$('#estimates').innerHTML=Number.isInteger(n)&&n>0&&n<=10000?[[17,18,85,6],[4,36,84,12],[18,36,100,12]].map(([i,min,price,step])=>{
 const qty=Math.max(min,Math.ceil(n/step)*step);
 return `<a class="estimate" href="${urlFor(B[i][5])}">${esc(B[i][0])} ↗<strong>${money(qty*price/12)}+</strong>${qty} cookies · $${price}/dozen</a>`}).join(''):'Enter a whole number from 1 to 10,000.'};
 $('#quantity').oninput=calculate;calculate()
}
const params=new URLSearchParams(location.search);q.value=params.get('q')||'';
if(areas.includes(params.get('area')))area.value=params.get('area');
$('#near').onsubmit=e=>{e.preventDefault();if(locate(postal.value))track('distance_sort')};
$('#forget').onclick=()=>{clearNear();update()};
postal.oninput=()=>{if(prefix){const v=postal.value;clearNear();postal.value=v;update()}};
sort.onchange=()=>{if(sort.value==='near'&&!prefix){showFilters(true);if(!postal.value.trim()){sort.selectedIndex=0;postal.focus();postal.scrollIntoView({block:'center'});update();return}if(!locate(postal.value)){sort.selectedIndex=0;postal.scrollIntoView({block:'center'})}}else update();track('sort',{sort:sort.value})};
try{const saved=sessionStorage.getItem('tc-area');if(saved)locate(saved)}catch{}
draw();
if(byId.has(params.get('cookie'))&&!location.hash)detail(byId.get(params.get('cookie')));
})();
