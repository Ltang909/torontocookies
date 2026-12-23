'use strict';
const $=s=>document.querySelector(s), panel=$('#panel'), form=$('#search');
const params=new URLSearchParams(location.search), demo=params.get('demo')==='1',ref=params.get('ref')||'';
const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Toronto'}).format(new Date());
form.elements.date.min=today;
if(demo){
 document.body.insertAdjacentHTML('afterbegin','<div style="text-align:center;background:#351b17;color:white;padding:7px;font-size:14px">Test mode · Use sample details. No emails will be sent.</div>');
 document.querySelectorAll('a[href="/"]').forEach(a=>a.href='/?demo=1');
}
if(/^[0-9a-f]{16}$/.test(ref)) {$('#source').hidden=false;$('#source').innerHTML='Looking for another baker? <a href="#request">Send one request to local bakers</a>.'}
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const contact='<label>Your name<input name="name" autocomplete="name" required maxlength="100"></label><label>Email<input type="email" name="email" autocomplete="email" required maxlength="160"></label>';
const bakery='<label class="wide">Bakery name<input required name="bakery" maxlength="100"></label>';
const back='<a href="/'+(demo?'?demo=1':'')+'">← Back to the directory</a>';
const cash='type="number" min="0.01" step="0.01" max="9999999"';
const read=f=>Object.fromEntries(new FormData(f));
const link=(url,title)=>'<p><label>'+title+'<input readonly value="'+esc(url)+'"></label><button class="btn" type="button" data-copy>Copy link</button></p>';
function show(content){
 panel.innerHTML=back+content+'<p class="error" role="alert"></p>';
 panel.focus({preventScroll:true});window.scrollTo(0,0);
}
panel.addEventListener('click',async e=>{
 if(e.target.hasAttribute('data-copy')){
 const input=e.target.previousElementSibling.querySelector('input');
 try{await navigator.clipboard.writeText(input.value);e.target.textContent='Copied'}catch{input.select();e.target.textContent='Select and copy the link'}
 }
});
async function api(action,data){
 const res=await fetch('/api/match.php',{method:'POST',body:new URLSearchParams({...data,action,demo:demo?'1':'0'})});
 const out=await res.json().catch(()=>({error:'We couldn’t reach the site. Please try again.'}));
 if(!res.ok||out.error)throw Error(out.error||'Please try again.');
 return out;
}
function capture(event){if(!demo && !location.hash.includes('/') && window.posthog)posthog.capture(event,{referred:!!ref})}
function fields(content,button){
 return '<form id="entry" method="post"><div class="fields"><input hidden tabindex="-1" name="website" autocomplete="off">'+content+'</div><button class="btn">'+button+' →</button></form>';
}
function submit(action,success,extra={}){
 const f=$('#entry');
 f.onsubmit=async e=>{
 e.preventDefault();const b=f.querySelector('button');b.disabled=true;
 const route=location.href;
 try{const out=await api(action,{...read(f),...extra});if(location.href===route){success(out);capture('market_'+action)}}catch(err){if(location.href===route) $('.error').textContent=err.message}finally{b.disabled=false}
 };
}
form.onsubmit=e=>{e.preventDefault();location.hash='request'};
document.querySelectorAll('[data-style]').forEach(a=>a.onclick=()=>{form.elements.style.value=a.dataset.style});
function request(){
 show('<h2>What would you like?</h2><p>We’ll check with local bakers and email you when we hear back.</p>'+fields(
 form.innerHTML.split('<button')[0]+
 '<label>How will you get them?<select name="delivery"><option>Either</option><option>Delivery</option><option>Pickup</option></select></label><label>Total budget in CAD (optional)<input name="budget" '+cash+' placeholder="250"></label>'+
 '<label class="wide">What should the baker know?<textarea name="details" rows="4" required maxlength="900" placeholder="Pink and white flowers for a baby shower. Please wrap each cookie separately."></textarea>Leave out names, addresses and contact details. You can send artwork later.</label>'+contact+
 '<label class="wide check"><input type="checkbox" name="consent" value="yes" required>Toronto Cookies can share my order details with bakers. Only the baker I choose will get my name and email.</label>','Request free quotes'));
 const f=$('#entry'); for(const [k,v] of Object.entries(read(form)))f.elements[k].value=v;
 f.elements.date.min=today;f.oninput=()=>{for(const k of Object.keys(read(form)))form.elements[k].value=f.elements[k].value};
 submit('request',r=>show('<h2>Request received</h2><p>Save this private link to check prices. Anyone with it can choose a baker for you. The link expires in 30 days.</p>'+link(r.buyer,'Your private link')+'<a class="btn" href="'+esc(r.buyer)+'">See my quotes →</a>'+(demo?'<p><a target="_blank" rel="noopener" href="'+esc(r.baker)+'">Try the baker’s side in another tab ↗</a></p>':'')),{ref});
}
function bakers(){
 show('<h2>Join the bakery directory</h2><p>Tell us about your bakery. We’ll review your listing by email. When you’re booked, send customers your referral link. They can ask other GTA bakers for a quote. We’ll track which requests came from you.</p><p>Want orders too? Tell us what you bake and where you work. We’ll email you when a request fits. You set the price and collect payment.</p>'+fields(bakery+contact+
 '<label class="wide">Where do you offer pickup or delivery?<input name="area" required maxlength="175" placeholder="Pickup in Aurora. Delivery across York Region."></label><label class="wide">What orders can you take?<textarea name="work" rows="3" required maxlength="500" placeholder="Hand-decorated cookies, 2 dozen minimum. I need 10 days’ notice."></textarea></label><label class="wide">I’d like to<select name="interest"><option>List or update my bakery only</option><option>Send referrals and receive requests</option><option>Only send referrals</option><option>Only receive requests</option></select></label>','Sign up')+'<small>Free during the pilot. There are no referral payments yet.</small>');
 submit('baker',r=>show('<h2>We received your details.</h2><p>We’ll review your listing by email. You can also use this optional link on days when you’re fully booked.</p>'+link(r.url,'Your referral link')+'<p>Try this reply when someone asks about a date you can’t take.</p><div class="offer">Thanks for asking! I’m booked that day. You can use this link to check with other local bakers. '+esc(r.url)+'</div>'));
}
async function quotes(id,key){
 const route=location.href;
 show('<p>Checking this request…</p>');
 const data={id,key};
 const r=await api('view',data);
 if(location.href!==route)return;
 const q=r.q;
 const brief='<div class="offer"><strong>'+esc(q.quantity+' cookies · '+q.city)+'</strong><p>'+esc(q.style+' · '+q.delivery+' · By '+q.date)+(q.budget?' · Budget $'+esc(q.budget):'')+'</p>'+esc(q.details)+'</div>';
 if(!r.owner){
 show('<h2>Can you take this order?</h2>'+brief+(r.closed?'<p>This request has closed.</p>':fields(bakery+contact+'<label>Total in CAD, including tax and delivery if needed<input name="total" required '+cash+'></label><label>Ready by<input type="date" name="ready" min="'+today+'" max="'+esc(q.date)+'" required></label><label class="wide">What’s included? Give pickup or delivery details and any deposit you need.<textarea name="terms" rows="4" required maxlength="750"></textarea></label>','Send quote')));
 if(!r.closed)submit('offer',()=>show('<h2>Quote sent</h2><p>We’ll email you if the customer asks for an introduction.</p>'),data);
 return;
 }
 show('<h2>Your quotes</h2>'+brief+(r.chosen!==null?'<p>We’ll introduce you by email. Confirm the order and payment with your baker.</p>':r.closed?'<p>This request has closed.</p>':r.offers.length?'<p>Ask for an introduction to share your name and email with one baker. You’ll still need to confirm the order with them.</p>':'<p>No quotes yet. Check back here for updates.</p>')+
 r.offers.map((o,i)=>'<div class="offer"><h3>'+esc(o.bakery)+'</h3><p><strong>$'+esc(o.total)+' CAD</strong> · Ready '+esc(o.ready)+'</p><p>'+esc(o.terms)+'</p>'+(r.chosen===i?'<strong>Introduction requested</strong>':r.closed?'':'<button class="btn" data-index="'+i+'">Ask for an introduction</button>')+'</div>').join('')+
 (!r.closed?'<button class="btn" id="refresh">Refresh quotes</button>':''));
 if($('#refresh'))$('#refresh').onclick=render;
 panel.querySelectorAll('[data-index]').forEach(b=>b.onclick=async()=>{
 if(!confirm('Share your name and email with this baker and close the request?'))return;
 b.disabled=true;try{await api('choose',{...data,index:b.dataset.index});await render()}catch(e){$('.error').textContent=e.message;b.disabled=false}
 });
}
async function render(){
 const [page,id,key]=location.hash.slice(1).split('/');
 panel.hidden=!['request','bakers','quotes','offer'].includes(page);$('#home').hidden=!panel.hidden;
 if(panel.hidden){panel.replaceChildren();if(['how','faq','home'].includes(page))document.getElementById(page).scrollIntoView();else window.scrollTo(0,0);return}
 if(page==='request')request();else if(page==='bakers')bakers();else try{await quotes(id,key)}catch(e){show('<p>'+esc(e.message)+'</p>')}
}
window.addEventListener('hashchange',render);render();
