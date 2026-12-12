// Compute the Toronto calendar date, then add whole calendar days across DST.
function tcTorontoDate(days, now){
  var parts=new Intl.DateTimeFormat("en-US",{timeZone:"America/Toronto",year:"numeric",month:"2-digit",day:"2-digit"})
    .formatToParts(now||new Date());
  var date={};parts.forEach(function(p){date[p.type]=Number(p.value);});
  return new Date(Date.UTC(date.year,date.month-1,date.day+days)).toISOString().slice(0,10);
}
(function(){
  // Prefill the package on /order/?package=...
  var sel=document.getElementById('package');
  if(sel){var m=location.search.match(/[?&]package=([\w-]+)/);if(m){sel.value=m[1];}}
  // Lightweight PostHog events (autocapture also records clicks)
  document.addEventListener('click',function(ev){
    var a=ev.target.closest('[data-track]');
    if(a&&window.posthog){posthog.capture(a.getAttribute('data-track'),{package:a.getAttribute('data-package')||null,href:a.getAttribute('href')});}
  });
  var f=document.querySelector('form[data-track-form]');
  if(f){f.addEventListener('submit',function(){
    if(window.posthog){var d=new FormData(f);posthog.capture(f.getAttribute('data-track-form'),{package:d.get('package'),area:d.get('area'),dietary:d.get('dietary')});}
  });}
})();

/* Occasion planner: pure calculator plus progressively enhanced form handoff. */
(function(){
  "use strict";
  function number(value, min, max, fallback){
    var n=Number(value); return value===""||!Number.isFinite(n)?fallback:Math.min(max,Math.max(min,n));
  }
  function money(n){return new Intl.NumberFormat("en-CA",{style:"currency",currency:"CAD",maximumFractionDigits:0}).format(n);}
  function calculate(f,s){
    var people=Math.round(number(s.count,1,5000,1)), per=Math.round(number(s.servings,1,4,2)), allowance=number(s.allowance,0,50000,0), target=number(s.target,0,1000000,0), needed=people*per, lo=0,hi=0,units="",note="",kind=f.model,quoted=kind!=="rush",packageId="not-sure";
    if(kind==="box"){needed=people*6;lo=hi=people*59;units=people+" gift box"+(people===1?"":"es");packageId=s.holiday?"single-gift":"not-sure";note="Six-cookie holiday box price used as a reference; final format and price confirmed.";}
    else if(kind==="tray"){var trays=Math.ceil(needed/24);lo=hi=trays*129;units=trays+" tray"+(trays===1?"":"s")+" ("+(trays*24)+"–"+(trays*30)+" cookies)";packageId=s.holiday?"office-tray":"not-sure";note="Uses 24 cookies per tray for conservative planning. The actual assortment contains 24–30 per tray.";}
    else if(kind==="campaign"){var packs=Math.ceil(people/10);needed=people*6;lo=hi=packs*590;units=packs+" ten-box pack"+(packs===1?"":"s");packageId=s.holiday?"client-gift-pack":"not-sure";note="Rounded up to full ten-box reference packs ("+(packs*10)+" boxes). Ask for an exact-recipient quote if you need fewer.";}
    else if(kind==="printed"||kind==="decorated"){var min=Math.round(number(s.minimum,1,5000,kind==="printed"?50:12)), ordered=Math.max(needed,min), a=number(s.low,.5,100,kind==="printed"?3.5:4),b=number(s.high,.5,100,6);lo=Math.max(79,ordered*Math.min(a,b)*1.2);hi=Math.max(79,ordered*Math.max(a,b)*1.2);units=ordered+" planned custom cookies";packageId="logo-cookies";note="Assumed bakery unit prices plus 20% concierge fee, $79 minimum; these are not supplier quotes."+(ordered>needed?" Includes a planning minimum of "+min+" per design; change it if your bakery allows less.":"");}
    else {needed=people*per;units=people+" recipient"+(people===1?"":"s")+" / "+needed+" suggested cookies";allowance=0;note="No automatic price estimate for urgent orders. Your target budget is sent with the availability request.";}
    if(quoted){lo+=allowance;hi+=allowance;}
    var status=!quoted?(target?money(target)+" target budget. Availability check required.":"Set your target budget to guide the availability check."):!target?"Add a target budget to compare your estimate.":target>=hi?"Within target by "+money(target-hi)+" at the high estimate.":target<lo?"At least "+money(lo-target)+" above your target.":"The estimate range crosses your target.";
    return {people:people,per:per,needed:needed,units:units,lo:lo,hi:hi,allowance:allowance,target:target,quoted:quoted,total:quoted?(lo===hi?money(lo):money(lo)+"–"+money(hi)):(target?money(target)+" target":"Quote required"),status:status,note:note,packageId:packageId};
  }
  function init(root){
    var cfg=JSON.parse(root.querySelector("[data-planner-config]").textContent);
    var pictures=[["gourmet-gift-box","Gourmet cookies in a cream gift box"],["assorted-cookie-tray","Assorted whole gourmet cookies on a platter"],["ribbon-gift-boxes","Individual gift boxes with satin ribbon"],["printed-logo-cookies","Printed round sugar cookies, individually wrapped"],["decorated-cookie-designs","Custom iced cookie designs"],["welcome-gift-box","Gourmet cookies with a personalized card"],["realtor-house-key","House and key shaped realtor gift cookies"],["christmas-cookie-box","Christmas cookies in a gold ribbon gift box"],["wrapped-event-cookies","Individually wrapped gourmet cookies for an event"],["thank-you-cookie-box","Cookie thank-you gift with card and ribbon"],["bakery-assortment","Assorted whole cookies in a kraft bakery box"],["cookie-gift-tin","Assorted cookies in a sage green gift tin"]];
    function el(k){return root.querySelector('[data-field="'+k+'"]');}
    function val(k){var e=el(k);return e?e.value:"";}
    function out(k,v){var e=root.querySelector('[data-out="'+k+'"]');if(e)e.textContent=v;}
    function choice(){return cfg.formats[Math.max(0,Math.min(cfg.formats.length-1,Number(val("format"))||0))];}
    var date=el("date");if(date)date.min=tcTorontoDate(0);
    function render(){
      var f=choice(),custom=f.model==="printed"||f.model==="decorated",fixed=f.model==="box"||f.model==="campaign",rush=f.model==="rush";
      root.querySelector("[data-custom-price]").hidden=!custom;
      root.querySelector("[data-servings-field]").hidden=fixed;
      root.querySelector("[data-allowance-field]").hidden=rush;
      var result=calculate(f,{count:val("count"),servings:val("servings"),allowance:val("allowance"),target:val("target"),low:val("low"),high:val("high"),minimum:val("minimum"),holiday:cfg.holiday});
      out("total",result.total);out("cookies",String(result.needed));out("units",result.units);out("allowance",money(result.allowance));out("status",result.status);out("note",result.note);
      out("unit",result.quoted?money(result.lo/result.people)+(result.lo===result.hi?"":"–"+money(result.hi/result.people))+" per "+(cfg.countLabel.toLowerCase().includes("guest")?"guest / recipient":"recipient")+" (before tax)":"Availability and final pricing must be confirmed.");
      out("preview-title",f.label);out("preview-details",result.units+" · "+val("packaging")+" · "+val("delivery"));
      out("preview-personal",val("personal")+(val("message")?" · "+val("message"):"")+" · Dietary: "+val("dietary"));
      out("preview-date",(val("date")?"Requested date: "+val("date"):"Delivery date to be confirmed")+(val("time")?" by "+val("time"):"")+(val("area")?" · "+val("area"):""));
      out("preview-price",result.total+(result.quoted?" estimated before tax":""));
      var suggestion=root.querySelector('[data-out="recommendation"]');suggestion.hidden=true;
      if(result.quoted&&result.target&&result.hi>result.target){var alternatives=cfg.formats.filter(function(x){return x!==f&&x.model!=="rush";}).map(function(x){return {f:x,r:calculate(x,{count:val("count"),servings:val("servings"),allowance:val("allowance"),low:val("low"),high:val("high"),minimum:x.model==="decorated"?12:50,holiday:cfg.holiday})};}).filter(function(x){return x.r.hi<=result.target;}).sort(function(x,y){return x.r.hi-y.r.hi;});if(alternatives.length){suggestion.hidden=false;suggestion.textContent="Budget alternative: "+alternatives[0].f.label+" ("+alternatives[0].r.total+"). Compare this format above; quantities and presentation may differ.";}}
      var preview=root.querySelector(".occasion-preview-photo"),picture=f.pic,pack=val("packaging");if(pack==="Individually wrapped")picture=8;else if(pack==="Gift box with ribbon")picture=2;else if(pack==="Shared tray")picture=1;
      if(pictures[picture]){preview.src="/assets/"+pictures[picture][0]+".webp";preview.alt=pictures[picture][1];}
      var link=root.querySelector("[data-planner-quote]"),params=new URLSearchParams({package:result.packageId,occasion:cfg.slug,format:f.label,quantity:cfg.countLabel+": "+result.people+"; "+result.units,budget:result.total,packaging:pack,personalization:val("personal"),delivery:val("delivery"),delivery_date:val("date"),dietary:val("dietary"),area:val("area"),time:val("time"),target:result.target?money(result.target):""});
      link.href="/order/?"+params.toString();link.dataset.package=result.packageId;
      return {format:f.label,quantity:result.people,message:val("message"),notes:result.note,slug:cfg.slug};
    }
    root.querySelectorAll("[data-field]").forEach(function(e){e.addEventListener("input",render);e.addEventListener("change",function(){if(e===el("format")){var f=choice();el("minimum").value=f.model==="decorated"?12:50;el("low").value=f.model==="decorated"?4:3.5;}render();});});
    root.querySelectorAll("[data-choose-format]").forEach(function(a){a.addEventListener("click",function(){el("format").value=a.dataset.chooseFormat;el("format").dispatchEvent(new Event("change"));});});
    root.querySelector("[data-planner-quote]").addEventListener("click",function(ev){if(date&&date.value&&!date.checkValidity()){ev.preventDefault();date.reportValidity();return;}var r=render();try{sessionStorage.setItem("tc_planner_notes",JSON.stringify(r));}catch(e){}if(window.posthog){posthog.capture("occasion_planner_completed",{occasion:r.slug,format:r.format,quantity:r.quantity});}});
    render();
  }
  function prefill(){
    var form=document.querySelector("form[data-track-form]");if(!form)return;var date=form.elements.namedItem("delivery_date");if(date)date.min=tcTorontoDate(0);var p=new URLSearchParams(location.search);
    function set(name,value){var e=form.elements.namedItem(name);if(e&&value)e.value=value;}
    function get(k){return (p.get(k)||"").slice(0,500);}
    var allowed=["single-gift","office-tray","client-gift-pack","logo-cookies","not-sure"];if(allowed.indexOf(get("package"))>=0)set("package",get("package"));
    if(get("area")==="gta")set("area","Elsewhere in the GTA");
    if(!get("occasion"))return;
    set("quantity",get("quantity"));set("budget","Total: "+get("budget")+(get("target")?" (target "+get("target")+")":""));set("delivery_date",get("delivery_date"));if(get("area"))set("area",get("area"));else if(get("delivery").includes("GTA"))set("area","Elsewhere in the GTA");set("dietary",get("dietary"));
    var n=["Occasion: "+get("occasion"),"Requested format: "+get("format"),"Packaging: "+get("packaging"),"Personalization: "+get("personalization"),"Delivery: "+get("delivery")+(get("time")?" by "+get("time"):""),"Planning budget: "+get("budget")];
    try{var stored=JSON.parse(sessionStorage.getItem("tc_planner_notes")||"null");if(stored&&stored.slug===get("occasion")&&stored.format===get("format")){if(stored.message)n.push("Customer notes: "+String(stored.message).slice(0,300));if(stored.notes)n.push("Planner assumptions: "+String(stored.notes).slice(0,500));}sessionStorage.removeItem("tc_planner_notes");}catch(e){}
    set("notes",n.join("\n"));
  }
  document.querySelectorAll("[data-occasion-planner]").forEach(init);prefill();
})();

/* Order inbox (/api/order.php emails orders@): save in the background; if it fails, keep the buyer on our page. */
function inboxOf(f){return f.dataset.inbox||"";}
function saveOrder(f,data,ok,fail){
  var url=f.getAttribute("action");
  var done=false,finish=function(good,message){if(done)return;done=true;clearTimeout(t);(good?ok:fail)(message);};
  var t=setTimeout(function(){finish(false);},12000);
  fetch(url,{method:"POST",body:data,headers:{Accept:"application/json"}})
    .then(function(r){return r.json().then(function(j){finish(!!(j&&j.ok===true),r.status===422&&j?j.message:null);});})
    .catch(function(){finish(false);});
}
function showFailure(status,f,subject,extra){
  var lines=[];new FormData(f).forEach(function(v,k){v=String(v).trim();if(k.charAt(0)!=="_"&&k!=="box"&&v)lines.push(k.replace(/_/g," ")+": "+v);});
  var box=f.querySelector('input[name="box"]:checked');if(box)lines.unshift("box: "+box.value);
  var mail="mailto:"+inboxOf(f)+"?subject="+encodeURIComponent(subject)+"&body="+encodeURIComponent(lines.join("\n"));
  status.innerHTML="";
  var p=document.createElement("span");p.textContent="We couldn't save your order just now: our order inbox isn't responding. "+(extra?extra+" ":"")+"Try again in a minute, or email it to us and we'll reply within one business day. ";
  var a=document.createElement("a");a.href=mail;a.textContent="Email us this order";a.className="text-link";
  status.appendChild(p);status.appendChild(a);status.classList.add("status-error");
  if(window.posthog)posthog.capture("order_save_failed",{form:f.id||f.getAttribute("data-track-form")});
}
/* Business list / quote form on /order/ */
(function(){
  var f=document.querySelector("form.order[data-track-form]");if(!f||!window.fetch)return;
  var btn=f.querySelector('button[type="submit"]'),status=document.createElement("p");
  status.className="small";status.setAttribute("role","status");status.setAttribute("aria-live","polite");btn.insertAdjacentElement("afterend",status);
  f.addEventListener("submit",function(ev){
    ev.preventDefault();if(f.elements.namedItem("_honey").value)return;
    btn.disabled=true;btn.textContent="Sending…";status.textContent="";status.classList.remove("status-error");
    var data=new FormData(f);data.delete("_next");data.delete("_honey");
    saveOrder(f,data,function(){location.href="/thanks/";},function(message){btn.disabled=false;btn.textContent="Try again";if(message){status.textContent=message;status.classList.add("status-error");}else{showFailure(status,f,"Cookie list or quote request","");}});
  });
})();

/* Consumer checkout on /send/: save the details to the order inbox, then hand off to Stripe. */
(function(){
  "use strict";
  var f=document.querySelector("form[data-checkout]");if(!f)return;
  var links={},prices={},ideas={};
  try{links=JSON.parse(f.dataset.links);prices=JSON.parse(f.dataset.prices);ideas=JSON.parse(f.dataset.ideas||"{}");}catch(e){}
  var q=new URLSearchParams(location.search),el=function(n){return f.elements.namedItem(n);};
  function box(){var r=f.querySelector('input[name="box"]:checked');return r?r.value:"single-gift";}
  // Prefill from links: ?box= (or legacy ?package=), ?occasion=, ?message=
  var want=q.get("box")||q.get("package");
  if(want&&prices[want]){var r=f.querySelector('input[name="box"][value="'+want+'"]');if(r)r.checked=true;}
  var occ=q.get("occasion");if(occ&&el("occasion").querySelector('option[value="'+occ+'"]'))el("occasion").value=occ;
  var msg=q.get("message");if(msg)el("card_message").value=msg.slice(0,300);
  // Keep the existing two-calendar-day checkout lead time in Toronto.
  el("delivery_date").min=tcTorontoDate(2);
  // Order reference shared by the inbox email and the Stripe payment.
  var ref="TC-"+Date.now().toString(36).toUpperCase().slice(-5)+Math.random().toString(36).slice(2,5).toUpperCase();
  el("order_ref").value=ref;
  var count=f.querySelector("[data-count]"),chips=f.querySelector("[data-ideas]");
  function render(){
    var p=prices[box()];
    if(p){f.querySelector("[data-sum-name]").textContent=p.name;f.querySelector("[data-sum-price]").textContent="$"+p.price;f.querySelector("[data-sum-total]").textContent="$"+p.price;}
    count.textContent=el("card_message").value.length;
    var list=ideas[el("occasion").value]||[];
    chips.innerHTML="";chips.hidden=!list.length;
    list.forEach(function(t){var b=document.createElement("button");b.type="button";b.textContent=t;
      b.addEventListener("click",function(){el("card_message").value=t;render();el("card_message").focus();});chips.appendChild(b);});
  }
  f.addEventListener("input",render);f.addEventListener("change",render);render();
  var started=false;
  f.addEventListener("focusin",function(){if(!started&&window.posthog){started=true;posthog.capture("checkout_started",{package:box()});}});
  var pc=el("recipient_postal");
  pc.addEventListener("blur",function(){var v=pc.value.replace(/\s+/g,"").toUpperCase();if(v.length===6)pc.value=v.slice(0,3)+" "+v.slice(3);});
  f.addEventListener("submit",function(ev){
    var link=links[box()];if(!link)return; // no payment link: plain submit, we email one
    ev.preventDefault();
    if(el("_honey").value)return;
    var btn=f.querySelector("[data-submit]"),status=f.querySelector("[data-status]");
    btn.disabled=true;btn.textContent="Saving your order…";
    var email=el("email").value.trim();
    var pay=link+(link.indexOf("?")<0?"?":"&")+"prefilled_email="+encodeURIComponent(email)+"&client_reference_id="+encodeURIComponent(ref);
    if(window.posthog)posthog.capture("checkout_submitted",{package:box(),occasion:el("occasion").value||null});
    var data=new FormData(f);data.delete("_next");data.delete("_honey");status.classList.remove("status-error");
    saveOrder(f,data,function(){status.textContent="Taking you to secure payment…";location.href=pay;},function(message){
      btn.disabled=false;btn.textContent="Try again";
      if(message){status.textContent=message;status.classList.add("status-error");}
      else{showFailure(status,f,"Cookie order "+ref,"Nothing has been charged.");}
    });
  });
})();
