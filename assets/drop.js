(()=>{
 const box=document.querySelector('#drop-box');
 if(!box)return;
 const $=s=>box.querySelector(s),form=$('form'),msg=$('[role=status]'),title=$('h2'),intro=$('p'),button=$('button');
 const footer=box.closest('footer');
 const token=!footer && location.hash.match(/^#(confirm|unsubscribe)\/([0-9a-f]{64})$/);
 const api=async fields=>{
   const res=await fetch('/api/drop.php',{method:'POST',body:new URLSearchParams(fields),referrerPolicy:'no-referrer'});
   const data=await res.json();
   if(!res.ok)throw Error(data.message);
   return data;
 };
 function manage(action,key){
   box.hidden=false;form.hidden=true;button.hidden=false;msg.textContent='';
   title.textContent=action==='confirm'?'Confirm your subscription':'Leave the Cookie Drop';
   intro.textContent=action==='confirm'?'Get a new issue every Thursday.':'You can stop these emails immediately.';
   button.textContent=action==='confirm'?'Confirm subscription':'Unsubscribe';
   button.onclick=async()=>{
     button.disabled=true;
     try{
       const d=await api({action,key});history.replaceState(null,'',location.pathname);
       button.hidden=true;title.textContent=d.message;intro.textContent='';
       if(d.testStop)testLink('unsubscribe',d.testStop);
     }catch(e){msg.textContent=e.message;button.disabled=false}
   };
   box.scrollIntoView({block:'center'});
 }
 function testLink(action,key){
   const a=document.createElement('a');a.href='/cookie-drop/#'+action+'/'+key;
   a.textContent='Test '+action;a.onclick=e=>{e.preventDefault();manage(action,key);button.disabled=false};
   msg.replaceChildren(a);
 }
 if(token){manage(token[1],token[2]);return}
 function init(){
 api({action:'status'}).then(d=>{
   if(!d.enabled&&!d.test)return;
   if(new URLSearchParams(location.search).get('demo')==='1'&&!d.test)return;
   box.hidden=false;button.hidden=true;form.hidden=false;
   $('#terms').textContent=d.terms;
   $('#sender').textContent=d.test?'Test only. Use test@example.invalid. No email will be sent.':['Toronto Cookies',d.address,'orders@torontocookies.ca'].filter(Boolean).join(' · ');
   form.onsubmit=async e=>{
     e.preventDefault();
     const submit=form.querySelector('button');submit.disabled=true;msg.textContent='Checking…';
     try{
       const result=await api(new FormData(form));form.reset();msg.textContent=result.message;
       if(result.testKey)testLink('confirm',result.testKey);
     }catch(err){msg.textContent=err.message}finally{submit.disabled=false}
   }
 }).catch(()=>{
   if(!footer)return;
   box.hidden=false;form.hidden=true;button.hidden=true;
   msg.textContent='Signup is temporarily unavailable. Please try again later.';
 });
 }
 if(!footer || !('IntersectionObserver' in window)){init();return}
 const observer=new IntersectionObserver(entries=>{
   if(entries.some(entry=>entry.isIntersecting)){observer.disconnect();init()}
 },{rootMargin:'800px 0px'});
 observer.observe(footer);
})();
