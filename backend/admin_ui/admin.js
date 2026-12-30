"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const icon = id => `<svg class="ico" aria-hidden="true"><use href="#${id}"/></svg>`;
const bidi = value => `<bdi>${esc(value)}</bdi>`;
const number = new Intl.NumberFormat('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const money = n => `<bdi dir="ltr">${number.format(Number(n))} EGP</bdi>`;
const when = value => esc(new Date(value).toLocaleString("ar-EG-u-nu-latn",{dateStyle:"medium",timeStyle:"short"}));
const pages={home:"نظرة عامة",orders:"الطلبات",products:"المنتجات",customers:"العملاء"};
const labels={pending:"بانتظار الدفع",paid:"مدفوع",shipped:"تم الشحن",delivered:"تم التسليم",cancelled:"ملغي",active:"نشط",hidden:"مخفي",low:"مخزون منخفض",inactive:"موقوف"};
const filters={orders:["pending","paid","shipped","delivered","cancelled"],products:["active","hidden","low"],customers:["active","inactive"]};
const tag = s => `<span class="tag ${esc(s)}">${esc(labels[s]||s)}</span>`;
const button=(action,id,label,cls="mini")=>`<button type="button" class="${cls}" data-do="${action}" data-id="${id}">${label}</button>`;
const table=(heads,rows)=>rows.length?`<div class="sheet"><table><thead><tr>${heads.map(h=>`<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`:'<div class="empty">لا توجد نتائج لعرضها</div>';
const pageSize=12;
let token="",view="home",offset=0,query="",filter="all",items=[],generation=0,pending=false,expiry;
function say(msg="",bad=false){
    $("notice").hidden=!msg;
    $("notice").classList.toggle("bad",bad);
    $("notice").textContent=msg;
}
function logout(msg=""){
    generation++;
    token=""; clearTimeout(expiry); items=[];
    $("popup").close(); $("detail").replaceChildren(); $("content").replaceChildren();
    $("who").textContent=""; $("shell").hidden=true; $("gate").hidden=false;
    $("loginForm").reset(); $("loginError").textContent=msg; say();
}
async function api(path,method="GET",body=null){
    const headers={};
    const key=token;
    if(key)headers.Authorization="Bearer "+key;
    const raw=body instanceof Uint8Array;
    if(body)headers["Content-Type"]=raw?"application/octet-stream":"application/json";
    const r=await fetch(path,{method,headers,body:raw?body:(body?JSON.stringify(body):undefined),cache:"no-store"});
    if(key && key!==token)throw Error("تغيّرت الجلسة");
    if(!r.ok){
        if(path==="/auth/login" && r.status===401)throw Error("راجع البريد الإلكتروني وكلمة المرور.");
        if(r.status===401||r.status===403){
            const msg=r.status===403?"الدخول متاح لحساب الأدمن فقط.":"انتهت الجلسة. سجّل الدخول من جديد.";
            logout(msg); throw Error(msg);
        }
        const info={404:"العنصر غير موجود.",409:"تغيّرت البيانات. أغلق النافذة وحدّث الصفحة قبل المحاولة.",422:"راجع الحقول. تأكّد من السعر والكمية وصحة البيانات."};
        throw Error(info[r.status]||"تعذّر إتمام العملية. تأكّد من تشغيل السيرفر.");
    }
    return r.json();
}
function problem(error){
    const msg=error instanceof TypeError?"تعذّر الاتصال بالسيرفر. راجع الاتصال ثم حاول مجددًا.":error.message;
    if(!$("gate").hidden)$("loginError").textContent=msg;
    else if($("popup").open)$("dialogError").textContent=msg;
    else say(msg,true);
}
$("loginForm").onsubmit=async e=>{
    e.preventDefault();
    const form=e.currentTarget,submit=form.querySelector("button");
    submit.disabled=true;$("loginError").textContent="";
    try{
        const session=await api("/auth/login","POST",Object.fromEntries(new FormData(form)));
        token=session.access_token;
        const overview=await api("/admin/overview");
        $("who").textContent=overview.admin;
        $("gate").hidden=true;$("shell").hidden=false;
        expiry=setTimeout(()=>logout("انتهت الجلسة. سجّل الدخول من جديد."),session.expires_in*1000);
        await navigate("home","all",overview);
    }catch(error){token="";problem(error)}
    finally{form.elements.password.value="";submit.disabled=false}
};
$("logout").onclick=()=>logout();
$("refresh").onclick=()=>load();
$("close").onclick=()=>$("popup").close();
$("popup").onclose=()=>{$("detail").replaceChildren();$("dialogError").textContent=""};
window.addEventListener("pagehide",()=>logout());
function show(title,html){
    $("dialogtitle").textContent=title;
    $("detail").innerHTML=html; $("dialogError").textContent="";
    $("popup").showModal();
}
function navigate(page,status="all",initial=null){
    view=page;offset=0;query="";filter=status;items=[];
    $("title").textContent=pages[view];
    $("nav").innerHTML=Object.entries(pages).map(([k,v])=>button("nav",k,icon(k)+v,k===view?"chosen":"")).join("");
    $("content").innerHTML='<div class="empty">جاري التحميل…</div>';
    return load(initial);
}
function ordersTable(rows,compact=false){
    return table(compact?["الطلب","العميل","الإجمالي","الحالة"]:["الطلب","العميل","الوقت","القطع","الإجمالي","الحالة",""],rows.map(o=>`
        <tr><td>${button("order",o.id,"#"+o.id,"link")}</td>
        <td>${bidi(o.name)}${compact?"":`<span class="sub">${bidi(o.email)}</span>`}</td>
        ${compact?"":`<td>${when(o.created_at)}</td><td>${o.quantity}</td>`}
        <td>${money(o.total)}</td><td>${tag(o.status)}</td>${compact?"":`<td>${button("order",o.id,"التفاصيل")}</td>`}</tr>`));
}
function dashboard(data,orders){
    const stats=[["cash","المبيعات التجريبية",`${number.format(data.revenue)} <small>EGP</small>`,"إجمالي المدفوعات المسجّلة"],
        ["orders","الطلبات",data.orders,`جاهز للشحن: ${data.ready}`],
        ["products","المنتجات النشطة",data.products,`مخزون منخفض: ${data.low}`],
        ["customers","العملاء",data.customers,"إجمالي حسابات العملاء"]];
    const maxStock=Math.max(10,...data.stock_watch.map(p=>p.stock));
    return `<div class="stats">${stats.map(([i,t,v,n])=>`<div class="stat"><div class="between">${t}${icon(i)}</div><strong>${v}</strong><small>${n}</small></div>`).join("")}</div>
    <div class="grid"><div>
      <section class="card"><div class="between"><h2>أحدث الطلبات</h2>${button("nav","orders","عرض الكل "+icon("arrow"),"link")}</div>
        ${ordersTable(orders,true)}</section>
      <section class="card"><h2>حالة الطلبات</h2><div class="flow">${filters.orders.map(s=>`<div>${tag(s)}<b>${data.states[s]||0}</b></div>`).join("")}</div></section>
    </div>
    <div><section class="card"><div class="between"><h2>متابعة المخزون</h2>${button("nav","products","المنتجات","link")}</div>
      <small>أقل الكميات المتاحة · التنبيه عند ٥ قطع أو أقل</small>
      <div class="inventory">${data.stock_watch.map(p=>`<div><div class="between">${bidi(p.name)}<b>${p.stock}</b></div><progress aria-label="${esc(p.name)}" class="${p.stock<=5?"thin":""}" value="${p.stock}" max="${maxStock}"></progress></div>`).join("")||"<p>لا توجد منتجات نشطة</p>"}</div></section>
      <section class="card"><div class="between"><h2>جاهز للشحن</h2>${tag("paid")}</div><p>طلبات مدفوعة بانتظار الشحن: ${data.ready}</p>${button("ready",0,"مراجعة الطلبات "+icon("arrow"),"link")}</section></div></div>`;
}
function inventory(rows){
    return table(["المنتج","القسم","السعر","المخزون","الحالة",""],rows.map(p=>`
    <tr><td><div class="productCell">${p.image_url?`<img alt="" src="${esc(p.image_url)}">`:""}<div><b>${bidi(p.name)}</b><span class="sub">#${p.id}</span></div></div></td><td>${bidi(p.category)}</td>
    <td>${money(p.price)}</td><td>${p.stock}</td>
    <td>${tag(!p.is_active?"hidden":p.stock<=5?"low":"active")}</td>
    <td><div class="photoButtons">${button("photo",p.id,"الصورة")}${button("edit",p.id,"تعديل")}</div></td></tr>`))
}
function customers(rows){
    return table(["العميل","تاريخ التسجيل","الطلبات","المدفوع التجريبي","الحساب",""],rows.map(u=>`
    <tr><td>${bidi(u.name)}<span class="sub">${bidi(u.email)}</span></td><td>${when(u.created_at)}</td>
    <td>${u.orders}</td><td>${money(u.spent)}</td><td>${tag(u.is_active?"active":"inactive")}</td>
    <td>${button("access",u.id,u.is_active?"إيقاف":"تفعيل")}</td></tr>`))
}
async function load(initial=null){
    const seq=++generation;say();
    try{
        if(view==="home"){
            const [stats,orders]=await Promise.all([initial||api("/admin/overview"),api("/admin/orders?limit=5")]);
            if(seq===generation)$("content").innerHTML=dashboard(stats,orders.items);
        }else{
            const search=new URLSearchParams({q:query,status:filter,limit:pageSize,offset});
            const result=await api("/admin/"+view+"?"+search);
            if(seq!==generation)return;
            items=result.items;
            const placeholder={orders:"رقم الطلب أو اسم العميل أو البريد",products:"اسم المنتج أو القسم",customers:"الاسم أو البريد الإلكتروني"}[view];
            $("content").innerHTML=`<section class="card"><form id="searchForm" class="toolbar">
            <div class="find">${icon("search")}<input type="search" name="term" aria-label="بحث" maxlength="120" value="${esc(query)}" placeholder="${placeholder}"></div>
            <select name="state" aria-label="الحالة"><option value="all">كل الحالات</option>
              ${filters[view].map(s=>`<option value="${s}" ${s===filter?"selected":""}>${labels[s]}</option>`).join("")}</select>
            <button type="submit">بحث</button>${view==="products"?button("edit",0,"+ إضافة منتج","primary"):""}</form>
            ${view==="orders"?ordersTable(items):view==="products"?inventory(items):customers(items)}
            <div class="pager">${offset?button("prev",0,"السابق"):""}<small>صفحة ${offset/pageSize+1}</small>${result.more?button("next",0,"التالي"):""}</div></section>`;
            const f=$("searchForm");
            f.onsubmit=e=>{e.preventDefault();query=f.elements.term.value.trim();filter=f.elements.state.value;offset=0;load()};
            f.elements.state.onchange=()=>f.requestSubmit();
        }
    }catch(e){if(seq===generation)problem(e)}
}
async function order(id){
    const seq=generation;
    const {order:o,buyer:b,payment:p}=await api("/admin/orders/"+id);
    if(seq!==generation)return;
    const next={paid:"shipped",shipped:"delivered"}[o.status];
    show("طلب رقم "+id,`
      <div class="between"><div>${bidi(b.name)}<span class="sub">${bidi(b.email)}</span></div>${tag(o.status)}</div>
      <p>${when(o.created_at)}</p>
      ${o.items.map(i=>`<div class="line between"><div>${bidi(i.name)} <span class="sub">${i.quantity} × ${money(i.price)}</span></div><b>${money(i.subtotal)}</b></div>`).join("")}
      <div class="line between"><b>الإجمالي</b><b>${money(o.total)}</b></div>
      ${p?`<div class="line"><small>مرجع الدفع التجريبي</small><div>${bidi(p.reference)}</div></div>`:""}
      ${next?`<div class="foot">${button("stage",id,next==="shipped"?"تسجيل الشحن":"تأكيد التسليم","primary")}</div>`:""}`);
    if(next)$("detail").querySelector("button").dataset.state=next;
}
async function edit(id){
    const seq=generation;
    const p=id?items.find(x=>x.id===id):{name:"",price:"",stock:0,description:"",is_active:true};
    const cats=await api("/admin/categories");
    if(seq!==generation)return;
    show(id?"تعديل المنتج":"إضافة منتج",`
    <form id="productForm">
        <label>اسم المنتج<input name="product" dir="auto" maxlength="150" required value="${esc(p.name)}"></label>
        <label>القسم<select name="category" required>${cats.map(c=>`<option value="${c.id}" ${c.id===p.category_id?"selected":""}>${esc(c.name)}</option>`).join("")}</select></label>
        <div class="pair"><label>السعر بالجنيه<input type="number" dir="ltr" name="price" min="0.01" step="0.01" max="9999999999.99" required value="${esc(p.price)}"></label>
        <label>المخزون<input name="stock" type="number" dir="ltr" min="0" step="1" required value="${p.stock}"></label></div>
        <label>الوصف<textarea name="description" dir="auto" rows="3" maxlength="4000">${esc(p.description)}</textarea></label>
        <label class="check"><input type="checkbox" name="active" ${p.is_active?"checked":""}>إظهار المنتج في المتجر</label>
        <button class="primary" type="submit">حفظ المنتج</button>
    </form>`);
    $("productForm").onsubmit=e=>{
        e.preventDefault();
        const f=new FormData(e.currentTarget);
        const data={name:f.get("product").trim(),category_id:Number(f.get("category")),price:f.get("price"),stock:Number(f.get("stock")),description:f.get("description"),is_active:f.has("active")};
        if(id)data.expected_stock=p.stock;
        save("/admin/products"+(id?"/"+id:""),id?"PUT":"POST",data,"تم حفظ المنتج.",!id);
    }
}
function access(id){
    const u=items.find(x=>x.id===id);
    show(u.is_active?"إيقاف حساب العميل":"تفعيل حساب العميل",`
      <b>${bidi(u.name)}</b><p>${bidi(u.email)}</p>
      <div class="line">${u.is_active?"هيتوقف دخول العميل للمتجر، وهتفضل طلباته محفوظة.":"هيقدر العميل يسجّل الدخول من جديد."}</div>
      <div class="foot">${button("confirmAccess",id,u.is_active?"تأكيد الإيقاف":"تأكيد التفعيل",u.is_active?"warn":"primary")}</div>`);
}
async function save(path,method,data,msg,reset=false){
    if(pending)return;
    pending=true;$("dialogError").textContent="";
    try{
        await api(path,method,data);
        $("popup").close();
        if(reset) {filter="all";query="";offset=0}
        await load(); if(token&&$("notice").hidden)say(msg);
    }catch(e){problem(e)} finally{pending=false}
}
document.addEventListener("click",async e=>{
    const b=e.target.closest("button[data-do]");
    if(!b||pending)return;
    const id=Number(b.dataset.id);
    try{
        switch(b.dataset.do){
            case "nav":return navigate(b.dataset.id);
            case "ready":return navigate("orders","paid");
            case "order":return await order(id);
            case "photo":return photoEditor(id);
            case "edit":return await edit(id);
            case "access":return access(id);
            case "prev":offset=Math.max(0,offset-pageSize);return load();
            case "next":offset+=pageSize;return load();
            case "stage":return save("/admin/orders/"+id+"/status","PATCH",{status:b.dataset.state},"تم تحديث حالة الطلب.");
            case "confirmAccess":return save("/admin/customers/"+id+"/access","PATCH",{is_active:!items.find(x=>x.id===id).is_active},"تم تحديث حساب العميل.");
        }
    }catch(err){problem(err)}
});

// TechStore product photos v1
function photoEditor(id){
    const product=items.find(p=>p.id===id);
    if(!product)return;
    const original=product.image_url?`<img src="${esc(product.image_url)}" alt="${esc(product.name)}">`:"اختار صورة للمنتج";
    const endpoint="/admin/products/"+id+"/photo";
    show("صورة المنتج",`<form id="photoForm">
        <strong>${bidi(product.name)}</strong>
        <div class="photoPreview" id="photoPreview">${original}</div>
        <label>اختيار صورة<input id="imageFile" type="file" accept="image/png,image/jpeg,image/webp" required></label>
        <small>اختار JPG أو PNG أو WebP بحجم أقصاه ٨ ميجا. راجع المعاينة قبل الحفظ.</small>
        <button class="primary" type="submit" id="savePhoto" disabled>حفظ الصورة</button>
        ${product.photo_kind==="upload"?'<button type="button" id="restorePhoto">استرجاع الصورة الافتراضية</button>':""}
    </form>`);
    const form=$("photoForm"), picker=$("imageFile"), submit=$("savePhoto"), view=$("photoPreview");
    let version=0, frame=null;
    picker.onchange=async()=>{
        const file=picker.files[0], current=++version;
        submit.disabled=true;frame=null;view.innerHTML=original;
        $("dialogError").textContent="";
        if(!file)return;
        if(file.size>8*1024*1024||!["image/jpeg","image/png","image/webp"].includes(file.type)){
            $("dialogError").textContent="اختار صورة JPG أو PNG أو WebP أصغر من ٨ ميجا.";
            return;
        }
        let bitmap;
        try{
            bitmap=await createImageBitmap(file);
            if(!form.isConnected||current!==version)return;
            const factor=Math.min(1,960/Math.max(bitmap.width,bitmap.height));
            const canvas=document.createElement("canvas");
            canvas.width=Math.max(1,Math.round(bitmap.width*factor));
            canvas.height=Math.max(1,Math.round(bitmap.height*factor));
            const ctx=canvas.getContext("2d",{alpha:false});
            ctx.fillStyle="white";ctx.fillRect(0,0,canvas.width,canvas.height);
            ctx.imageSmoothingQuality="high";
            ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
            view.replaceChildren(canvas);
            frame=canvas;submit.disabled=false;
        }catch{
            if(form.isConnected&&current===version)$("dialogError").textContent="تعذّر فتح الصورة. اختار صورة سليمة.";
        }finally{bitmap?.close()}
    };
    form.onsubmit=async event=>{
        event.preventDefault();
        if(!frame||pending)return;
        const {width,height}=frame;
        const rgba=frame.getContext("2d").getImageData(0,0,width,height).data;
        const rgb=new Uint8Array(width*height*3);
        for(let i=0,j=0;i<rgba.length;i+=4){
            rgb[j++]=rgba[i];rgb[j++]=rgba[i+1];rgb[j++]=rgba[i+2];
        }
        submit.disabled=true;picker.disabled=true;
        try{
            await save(endpoint+"?width="+width+"&height="+height,"PUT",rgb,"تم حفظ صورة المنتج.");
        }finally{submit.disabled=false;picker.disabled=false}
    };
    const restore=$("restorePhoto");
    if(restore)restore.onclick=()=>{
        if(!pending&&confirm("استرجاع الصورة الافتراضية وحذف الصورة المرفوعة؟"))
            save(endpoint,"DELETE",null,"تم استرجاع الصورة الافتراضية.");
    };
}
