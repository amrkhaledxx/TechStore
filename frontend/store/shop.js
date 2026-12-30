"use strict";
(() => {
const $ = id => document.getElementById(id);
const dialog = $("panel");
const escape = value => String(value ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const icon = key => `<svg class="ic" aria-hidden="true"><use href="#${key}"/></svg>`;
const artwork = item => {
  const fallback=`<svg class="art" viewBox="0 0 360 252" aria-hidden="true"><use href="#art-${kind(item)}"/></svg>`;
  if(!item.image_url?.startsWith("/products/photos/"))return fallback;
  const fit=item.image_url.endsWith("/loq.jpg")?" contain":"";
  return `<img alt="${escape(item.name)}" class="shopPhoto${fit}" src="${escape(item.image_url)}" decoding="async">${fallback}`;
};
document.addEventListener("error",event=>{
  if(event.target instanceof HTMLImageElement&&event.target.classList.contains("shopPhoto"))event.target.remove();
},true);
const nameOf = item => `<bdi>${escape(item.name)}</bdi>`;
const price = value => `<span class="price">${Number(value).toLocaleString("en-US",{minimumFractionDigits:Number(value)%1?2:0,maximumFractionDigits:2})} <small dir="rtl">ج.م</small></span>`;
const date = value => escape(new Date(value).toLocaleString("ar-EG",{day:"numeric",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"}));
const stateNames = {pending:"بانتظار الدفع",paid:"مدفوع",shipped:"تم الشحن",delivered:"تم التسليم",cancelled:"ملغي"};
const badge = state => `<span class="tag ${["pending","cancelled"].includes(state)?"warn":""}">${stateNames[state]||escape(state)}</span>`;
const categories = new Map([["Laptops","لابتوبات"],["Accessories","إكسسوارات"],["Monitors","شاشات"],["Smartphones","موبايلات"],["Gaming","ألعاب"],["Audio","صوتيات"]]);
const categoryName = c => categories.get(c)||c;
const titles = {headphones:"صوت يعيّشك اللعبة",laptop:"جاهز للتحدّي؟",controller:"اللعبة في إيدك",monitor:"شوف كل تفصيلة",keyboard:"كل ضغطة تفرق",mouse:"دقّة في كل حركة"};
const aliases = {headphones:"سماعة سماعات هيدسيت",mouse:"ماوس فأرة",keyboard:"كيبورد لوحة مفاتيح",laptop:"لابتوب لاب توب لينوفو",monitor:"شاشة سامسونج",controller:"دراع يد تحكم",phone:"موبايل هاتف"};
const btn = (action,label,cls="primary",id="") => `<button type="button" class="${cls}" data-act="${action}" data-id="${id}">${label}</button>`;
const smallBtn = (action,key,title,id,cls="") => `<button type="button" data-act="${action}" data-id="${id}" class="${cls}" aria-label="${escape(title)}" title="${escape(title)}">${icon(key)}</button>`;
const empty = (key,msg,label="تصفّح المنتجات",action="home") => `<div class="empty">${icon(key)}<p>${msg}</p>${btn(action,label,"outline")}</div>`;
let catalog=[], group="", savedOnly=false, featured=[], slide=0, busy=false, noteTimer, expiryTimer;
let auth=null, cart=null, resume=null, review=null, orderPage=0;
let likes=new Set();
try {
  const ids=JSON.parse(localStorage.getItem("techstore.favorites")||"[]");
  if(Array.isArray(ids))likes=new Set(ids.filter(Number.isSafeInteger));
} catch {}
function kind(p) {
  const n=p.name.toLowerCase();
  for(const [pattern,key] of [[/head(set|phones?)|سماع/,"headphones"],[/mouse|ماوس/,"mouse"],[/keyboard|كيبورد/,"keyboard"],[/controller|gamepad|ذراع/,"controller"],[/monitor|شاشة/,"monitor"],[/laptop|lenovo loq|لابتوب/,"laptop"],[/phone|موبايل/,"phone"]]){
    if(pattern.test(n))return key;
  }
  return new Map([["Monitors","monitor"],["Laptops","laptop"],["Smartphones","phone"]]).get(p.category)||"box";
}
function notify(s) {
  clearTimeout(noteTimer);
  $("toast").textContent=s;
  $("toast").hidden=false;
  noteTimer=setTimeout(()=>$("toast").hidden=true,3600);
}
function problem(s){
  if(!dialog.open)return notify(s);
  $("problem").textContent=s;
  $("problem").hidden=false;
}
function open(title,html) {
  $("toast").hidden=true;
  $("problem").hidden=true;
  $("heading").textContent=title;
  $("inside").innerHTML=html;
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
  (dialog.querySelector("input")||dialog.querySelector("[data-act=close]")).focus({preventScroll:true});
}
function close(){
  dialog.close();
  $("inside").replaceChildren();
  resume=null;
}
function updateBar(){
  $("username").textContent=auth?.user.name||"تسجيل الدخول";
  $("account").title=auth?.user.name||"تسجيل الدخول";
  $("qty").textContent=cart?.total_quantity||0;
}
function signOut(message){
  clearTimeout(expiryTimer);
  auth=null;cart=null;review=null;orderPage=0;
  close();updateBar();
  if(message)notify(message);
}
async function api(path,method="GET",body,token=auth?.token){
  const headers={};
  if(token)headers.Authorization="Bearer "+token;
  if(body)headers["Content-Type"]="application/json";
  let response;
  try{
    response=await fetch(path,{method,headers,body:body?JSON.stringify(body):undefined,cache:"no-store",signal:AbortSignal.timeout(18000)});
  }catch{
    throw Error(method==="GET"?"تعذّر الاتصال بالمتجر. تأكد من تشغيل السيرفر.":"الاتصال اتقطع. راجع حسابك قبل ما تكرر العملية.");
  }
  if(token && path!=="/auth/me" && token!==auth?.token)throw Error("سجّل الدخول مرة تانية.");
  if(response.ok)return response.json();
  const error=await response.json().catch(()=>({}));
  if(response.status===401){
    if(path==="/auth/login")throw Error("راجع البريد الإلكتروني وكلمة المرور.");
    signOut();loginForm();
    throw Error("انتهت الجلسة. سجّل الدخول مرة تانية.");
  }
  if(response.status===409){
    if(path==="/auth/register")throw Error("البريد ده مسجّل بالفعل. اختار تسجيل الدخول.");
    if(path.startsWith("/cart"))throw Error("الكمية المطلوبة أكبر من المخزون المتاح.");
    if(path==="/orders/checkout")throw Object.assign(Error("السلة أو السعر أو المخزون اتغيّر. راجع السلة قبل التأكيد."),{status:409});
    throw Error("حالة الطلب اتغيّرت. افتح طلباتي للتحديث.");
  }
  if(response.status===404)throw Error("العنصر ده مش متاح حاليًا. حدّث الصفحة.");
  if(response.status===422){
    if(error.detail?.[0]?.loc?.includes("email"))throw Error("اكتب بريد إلكتروني صحيح.");
    throw Error("راجع البيانات المطلوبة وحاول مرة تانية.");
  }
  throw Error("تعذّر تنفيذ العملية. حاول مرة تانية.");
}
async function run(fn){
  if(busy)return;
  busy=true;
  $("problem").hidden=true;
  document.body.setAttribute("aria-busy","true");
  try{await fn()}catch(e){problem(e.message)}finally{
    document.body.removeAttribute("aria-busy");
    busy=false;
  }
}
function drawHero(){
  const item=featured[slide];
  $("hero").hidden=!item||savedOnly||!!group||!!$("query").value.trim();
  if($("hero").hidden)return;
  const key=kind(item);
  $("hero").className=key;
  $("hero").innerHTML=`
    <div class="promo"><div class="eyebrow">اختياراتنا لك</div>
      <h2>${titles[key]||"منتج مميّز"}</h2>
      <p>${nameOf(item)}${price(item.price)}</p>
      ${btn("detail","اكتشف المنتج"+icon("arrow"),"lime",item.id)}
    </div>
    <div class="scene ${key}">${artwork(item)}<i class="spark"></i><i class="spark second"></i></div>
    ${featured.length>1?`<div class="turn">${smallBtn("next","prev","المنتج التالي",0)}${smallBtn("prev","next","المنتج السابق",0)}</div>
    <div class="dots" aria-hidden="true">${featured.map((_,i)=>`<i class="${slide===i?"on":""}"></i>`).join("")}</div>`:""}`;
}
function render(){
  const q=$("query").value.trim().toLowerCase();
  const groups=["",...new Set(catalog.map(p=>p.category))];
  if(!groups.includes(group))group="";
  $("filters").innerHTML=groups.map((c,i)=>`<button class="chip" data-act="category" data-id="${i}" aria-pressed="${group===c}">${c?escape(categoryName(c)):icon("grid")+"الكل"}</button>`).join("");
  $("favorites").setAttribute("aria-pressed",String(savedOnly));
  $("headline").textContent=savedOnly?"المفضلة":q?"نتائج البحث":"كل المنتجات";
  const items=catalog.filter(p=>(!group||p.category===group)&&(!savedOnly||likes.has(p.id))&&
    [p.name,p.category,categoryName(p.category),aliases[kind(p)]||""].join(" ").toLowerCase().includes(q));
  const sort=$("sortBy").value;
  if(sort==="asc")items.sort((a,b)=>a.price-b.price);
  if(sort==="desc")items.sort((a,b)=>b.price-a.price);
  if(sort==="stock")items.sort((a,b)=>b.stock-a.stock);
  $("count").textContent=items.length;
  $("products").innerHTML=items.map(p=>`
    <article class="tile">
      <button class="favorite" data-act="like" data-id="${p.id}" aria-label="المفضلة، ${escape(p.name)}" aria-pressed="${likes.has(p.id)}">${icon("heart")}</button>
      <button class="open-product" data-act="detail" data-id="${p.id}">
        <span class="picture">${artwork(p)}</span>
        <span class="caption"><small>${escape(categoryName(p.category))}</small>${nameOf(p)}</span>
      </button>
      <div class="buy between">${price(p.price)}
        ${p.stock>0?smallBtn("add","cart","أضف للسلة، "+p.name,p.id,"add"):'<span class="tag warn">نفد المخزون</span>'}
      </div>
    </article>`).join("")||empty(savedOnly?"heart":"find",savedOnly&&!likes.size?"لسه ما أضفتش منتجات للمفضلة.":"مفيش منتجات مطابقة.");
  drawHero();
}
async function loadCatalog(){
  const products=await api("/products");
  catalog=products;
  const available=catalog.filter(p=>p.stock>0);
  featured=["headphones","laptop","controller"].map(k=>available.find(p=>kind(p)===k)).filter(Boolean);
  if(!featured.length)featured=available.slice(0,3);
  slide=0;render();
}
async function refresh(){
  try{await loadCatalog()}catch(e){notify(e.message)}
}
async function detail(id){
  const p=await api("/products/"+id);
  open("تفاصيل المنتج",`<div class="stack">
    <div class="picture">${artwork(p)}</div>
    <div><small>${escape(categoryName(p.category))}</small><h3>${nameOf(p)}</h3></div>
    ${p.description?`<p dir="auto">${escape(p.description)}</p>`:""}
    <div class="between">${price(p.price)}<span class="tag ${p.stock?"":"warn"}">${p.stock?"المتاح "+p.stock:"نفد المخزون"}</span></div>
    ${p.photo_kind==="upload"?"":"<small>الصورة للتوضيح فقط.</small>"}
    ${p.stock?btn("add",icon("cart")+" أضف للسلة","primary",id):""}
  </div>`);
}
function loginForm(register=false){
  open(register?"حساب جديد":"تسجيل الدخول",`
   <form id="sign" data-mode="${register?"register":"login"}" method="post">
     ${register?'<label>الاسم<input name="name" required maxlength="100" autocomplete="name"></label>':""}
     <label>البريد الإلكتروني<input type="email" name="email" maxlength="254" autocomplete="username" dir="ltr" required></label>
     <label>كلمة المرور<input name="password" type="password" dir="ltr" autocomplete="${register?"new":"current"}-password" minlength="${register?15:1}" maxlength="128" required>
     ${register?'<small>من 15 لـ 128 حرف.</small>':""}</label>
     <button class="primary" type="submit">${register?"إنشاء حساب":"دخول"}</button>
     ${register?btn("login","عندي حساب بالفعل","textlink"):btn("register","إنشاء حساب جديد","textlink")}
   </form>`);
}
async function authenticate(form){
  const data=Object.fromEntries(new FormData(form));
  if(form.dataset.mode==="register"){
    if(!data.name.trim()||!data.password.trim())throw Error("اكتب الاسم وكلمة المرور.");
    await api("/auth/register","POST",data);
    loginForm();$("sign").elements.email.value=data.email;
  }
  const session=await api("/auth/login","POST",{email:data.email,password:data.password});
  const user=await api("/auth/me","GET",null,session.access_token);
  auth={user,token:session.access_token};
  expiryTimer=setTimeout(()=>signOut("انتهت الجلسة. سجّل الدخول مرة تانية."),session.expires_in*1000);
  const next=resume;
  close();updateBar();
  await readCart();
  if(next)return act(next.action,next.id);
  notify("أهلًا، "+user.name);
}
function account(){
  if(!auth)return loginForm();
  open("حسابي",`<div class="stack"><div><h3>${nameOf(auth.user)}</h3><bdi>${escape(auth.user.email)}</bdi></div>
    ${btn("orders","طلباتي")}${btn("logout","تسجيل الخروج","outline danger")}</div>`);
}
function putCart(data){
  cart=data;
  review=null;
  updateBar();
}
async function readCart(){putCart(await api("/cart"))}
function row(p,controls=false){
  return `<div class="line">${artwork(catalog.find(c=>c.id===p.product_id)||p)}
   <div class="grow"><strong>${nameOf(p)}</strong>
    <small><bdi>${p.quantity} × ${Number(p.price).toLocaleString("en-US")}</bdi> ج.م</small>
    ${p.available===false?'<span class="tag warn">الكمية غير متاحة</span>':""}
    ${controls?`<div class="stepper">${smallBtn("plus","plus","زيادة",p.product_id)}<b>${p.quantity}</b>
      ${p.quantity>1?smallBtn("minus","minus","تقليل",p.product_id):""}${smallBtn("remove","trash","حذف",p.product_id)}</div>`:""}
   </div>${price(p.subtotal)}</div>`;
}
const total = data=>`<div class="between total">الإجمالي${price(data.total)}</div>`;
function showCart(){
  if(!cart?.items.length)return open("السلة",empty("cart","سلتك فاضية حاليًا."));
  open("سلة التسوّق",`<div>${cart.items.map(p=>row(p,true)).join("")}</div>
    ${total(cart)}<div class="stack">
    ${cart.ready_for_checkout?btn("review","مراجعة الطلب"+icon("arrow")):'<p class="help">قلّل الكمية أو احذف المنتجات غير المتاحة.</p>'}
    ${btn("close","كمّل التسوّق","textlink")}</div>`);
}
async function changeCart(action,id){
  const previous=cart?.items.find(p=>p.product_id===id);
  let data;
  try{
    if(action==="add")data=await api("/cart/items","POST",{product_id:id,quantity:1});
    else if(action==="remove")data=await api("/cart/items/"+id,"DELETE");
    else if(previous)data=await api("/cart/items/"+id,"PUT",{quantity:previous.quantity+(action==="plus"?1:-1)});
    if(data){putCart(data);showCart()}
  }catch(e){
    if(auth){await readCart();showCart()}
    throw e;
  }
}
async function reviewOrder(){
  await readCart();
  if(!cart.ready_for_checkout)return showCart();
  review={request_id:crypto.randomUUID(),items:cart.items.map(({product_id,price,quantity})=>({product_id,price,quantity}))};
  open("مراجعة الطلب",`<div>${cart.items.map(p=>row(p)).join("")}</div>
   ${total(cart)}<div class="stack"><p class="help">تأكيد الطلب هيخصم الكمية من المخزون. الدفع تجريبي في الخطوة اللي بعدها.</p>
   ${btn("confirm","تأكيد الطلب")}${btn("cart","تعديل السلة","textlink")}</div>`);
}
async function checkout(){
  if(!review)return;
  let order;
  try{order=await api("/orders/checkout","POST",review)}
  catch(e){
    if(auth&&e.status===409){await readCart();showCart()}
    throw e;
  }
  putCart(null);
  open("تم إنشاء الطلب",`<div class="stack"><p>رقم الطلب ${order.id}</p>${btn("receipt","تفاصيل الطلب","primary",order.id)}</div>`);
  await refresh();
  await receipt(order.id);
}
async function orders(page=0){
  const items=await api("/orders?limit=11&offset="+page*10);
  orderPage=page;
  open("طلباتي",items.length||page?`
    ${items.slice(0,10).map(o=>`<button class="line" data-act="receipt" data-id="${o.id}">
      <div class="grow"><b>طلب رقم ${o.id}</b><small>${date(o.created_at)}</small></div>
      ${badge(o.status)}${price(o.total)}${icon("prev")}</button>`).join("")}
      <div class="between total">${page?btn("newer","الأحدث","textlink"):""}${items.length>10?btn("older","الأقدم","textlink"):""}</div>`:empty("box","لسه معندكش طلبات."));
}
async function receipt(id,message=""){
  const o=await api("/orders/"+id);
  const history=await api("/orders/"+id+"/history");
  const payment=["paid","shipped","delivered"].includes(o.status)?await api("/orders/"+id+"/payment"):null;
  open("طلب رقم "+id,`<div class="between">${badge(o.status)}<small>${date(o.created_at)}</small></div>
   <div>${o.items.map(p=>row(p)).join("")}</div>${total(o)}
   <div class="stack">
    ${message?`<div class="help">${escape(message)}</div>`:""}
    ${o.status==="pending"?`<p class="help">محاكاة محلية فقط. مش هتدفع فلوس ومش مطلوب بيانات بطاقة.</p>
      ${btn("approve","محاكاة دفع ناجح","primary",id)}
      ${btn("decline","تجربة رفض الدفع","outline",id)}
      ${btn("cancelAsk","إلغاء الطلب","textlink danger",id)}`:""}
    ${payment?`<div class="help">إيصال الدفع التجريبي<br><bdi>${escape(payment.reference)}</bdi><br>${date(payment.paid_at)}</div>`:""}
    <strong>متابعة الطلب</strong><ol class="steps">
      ${history.map(e=>`<li>${stateNames[e.status]||escape(e.status)}<small>${date(e.created_at)}</small></li>`).join("")}
    </ol>${btn("backOrders","كل الطلبات","textlink")}
   </div>`);
}
async function act(action,id){
  if(!auth&&["cart","orders","add"].includes(action)){resume={action,id};return loginForm()}
  switch(action){
    case "close":return close();
    case "home":close();group="";savedOnly=false;$("query").value="";$("sortBy").value="default";render();window.scrollTo(0,0);return;
    case "retry":return loadCatalog();
    case "category":group=["",...new Set(catalog.map(p=>p.category))][id];render();return;
    case "favorites":savedOnly=!savedOnly;group="";$("query").value="";render();return;
    case "like":{
      if(likes.has(id))likes.delete(id);else likes.add(id);
      try{localStorage.setItem("techstore.favorites",JSON.stringify([...likes]))}catch{}
      render();return;
    }
    case "next":case "prev":slide=(slide+(action==="next"?1:-1)+featured.length)%featured.length;return drawHero();
    case "detail":return detail(id);
    case "account":return account();
    case "login":return loginForm();
    case "register":return loginForm(true);
    case "logout":return signOut("تم تسجيل الخروج.");
    case "cart":await readCart();return showCart();
    case "plus":case "minus":case "remove":case "add":return changeCart(action,id);
    case "review":return reviewOrder();
    case "confirm":return checkout();
    case "orders":return orders();
    case "backOrders":return orders(orderPage);
    case "newer":return orders(Math.max(0,orderPage-1));
    case "older":return orders(orderPage+1);
    case "receipt":return receipt(id);
    case "approve":case "decline":{
      const result=await api("/orders/"+id+"/simulate-payment","POST",{outcome:action==="approve"?"approved":"declined"});
      return receipt(id,result.payment_status==="paid"?"تم تسجيل الدفع التجريبي.":"اترفض الدفع التجريبي. طلبك لسه بانتظار الدفع.");
    }
    case "cancelAsk":return open("إلغاء الطلب",`<div class="stack"><p>إلغاء الطلب رقم ${id} هيرجّع الكميات للمخزون. متأكد؟</p>
      ${btn("cancel","نعم، إلغاء الطلب","outline danger",id)}${btn("receipt","الاحتفاظ بالطلب","primary",id)}</div>`);
    case "cancel":await api("/orders/"+id+"/cancel","POST");await refresh();return receipt(id);
  }
}
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-act]");
  if(!b)return;
  e.preventDefault();
  run(()=>act(b.dataset.act,Number(b.dataset.id||0)));
});
dialog.addEventListener("submit",e=>{e.preventDefault();run(()=>authenticate(e.target))});
dialog.addEventListener("cancel",e=>{e.preventDefault();if(!busy)close()});
$("query").addEventListener("input",render);
$("sortBy").addEventListener("change",render);
run(async()=>{
  try{await loadCatalog()}catch(e){
    $("products").innerHTML=empty("box","تعذّر تحميل المنتجات.","إعادة المحاولة","retry");
    throw e;
  }
});
})();

// TechStore product photos v1
