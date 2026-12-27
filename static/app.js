const $ = s => document.querySelector(s);
const fmt = n => Number(n || 0).toLocaleString('fa-IR');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let state = {products:[], invoices:[], customers:[], settings:{}, lines:[], saved:null};
let noticeTimer;
function notify(message, error=false){let n=$('#notice');n.textContent=message;n.className=error?'error':'';n.style.display='block';clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>n.style.display='none',4500)}
async function api(path, method='GET', payload){
  const res=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json'},body:payload===undefined?undefined:JSON.stringify(payload)});
  let data=await res.json();if(!res.ok)throw Error(data.error||'خطا در ارتباط');return data;
}
async function refresh(){
  let data = await api('/bootstrap');
  Object.assign(state, data);

  state.customers = await api('/customers');

  renderProducts();
  renderHistory();
  renderCustomers();
  renderCustomerOptions();
  renderSettings();
  renderSeller();
  renderLines();
  totals();
  updateOverview();
}
function updateOverview(){let invoices=$('#overview-invoices'),products=$('#overview-products'),vat=$('#overview-vat');if(invoices)invoices.textContent=fmt(state.invoices.length);if(products)products.textContent=fmt(state.products.length);if(vat)vat.textContent=Number(state.settings.vat_rate||0).toLocaleString('fa-IR')+'٪'}
function page(name){const titles={invoice:'صدور فاکتور',history:'فاکتورهای ثبت‌شده',products:'محصولات و خدمات',customers:'مدیریت مشتریان',settings:'تنظیمات'};document.querySelectorAll('.page').forEach(x=>x.hidden=x.id!==name+'-page');document.querySelectorAll('[data-page]').forEach(x=>{const active=x.dataset.page===name;x.classList.toggle('active',active);if(x.closest('.main-nav')){if(active)x.setAttribute('aria-current','page');else x.removeAttribute('aria-current')}});$('#page-title').textContent=titles[name]||'فاکتورنو';const crumb=$('#breadcrumb-current');if(crumb)crumb.textContent=name==='invoice'?'مدیریت فروش':titles[name];const current=$('#'+name+'-page');if(current){current.classList.remove('is-entering');void current.offsetWidth;current.classList.add('is-entering')}}
function renderSeller(){let s=state.saved||state.settings;$('#seller-preview').textContent=s.seller_phone||'';$('#seller-name').textContent=s.seller||'';$('#seller-phone').textContent=s.seller_phone||'';$('#vat-label').textContent='ارزش افزوده ('+Number(s.vat_rate||0).toLocaleString('fa-IR')+'٪)'}
function renderSettings(){let f=$('#settings-form');f.elements.seller.value=state.settings.seller;f.elements.seller_phone.value=state.settings.seller_phone;f.elements.vat_rate.value=state.settings.vat_rate}
function renderProducts(){
 let box=$('#product-list'), query=($('#product-search')?.value||'').trim().toLocaleLowerCase('fa');
 let products=state.products.filter(p=>String(p.name||'').toLocaleLowerCase('fa').includes(query));
 $('#product-count').textContent=fmt(products.length)+' محصول';
 box.innerHTML=products.length?products.map(p=>'<div class="item-card"><div><strong>'+esc(p.name)+'</strong><small>'+fmt(p.price)+' تومان</small></div><div class="item-actions"><button data-edit="'+p.id+'">ویرایش</button><button data-delete="'+p.id+'">حذف</button></div></div>').join(''):state.products.length?'<div class="empty">محصولی با این عبارت پیدا نشد.</div>':'<div class="empty">هنوز محصولی تعریف نشده است.</div>'
}
function renderHistory(){
 let box=$('#history-list'), query=($('#history-search')?.value||'').trim().toLocaleLowerCase('fa');
 let invoices=state.invoices.filter(i=>[i.number,i.customer,i.issue_date].some(v=>String(v??'').toLocaleLowerCase('fa').includes(query)));
 $('#history-count').textContent=fmt(invoices.length)+' فاکتور';
 box.innerHTML=invoices.length?invoices.map(i=>'<div class="history-card"><div><strong>'+esc(i.number)+' · '+esc(i.customer)+'</strong><small>'+esc(i.issue_date)+' · '+fmt(i.total)+' تومان</small></div><button data-open="'+i.id+'">مشاهده / PDF</button></div>').join(''):state.invoices.length?'<div class="empty">فاکتوری با این عبارت پیدا نشد.</div>':'<div class="empty">هنوز فاکتوری ثبت نشده است.</div>'
}
function renderCustomers(){
  let box = $('#customer-list');
  if(!box) return;

  let query = ($('#customer-search')?.value || '').trim().toLocaleLowerCase('fa');

  let customers = state.customers.filter(c =>
    [c.name, c.phone, c.email].some(v =>
      String(v || '').toLocaleLowerCase('fa').includes(query)
    )
  );

  $('#customer-count').textContent = fmt(customers.length) + ' مشتری';

  box.innerHTML = customers.length
    ? customers.map(c => `
      <div class="item-card">
        <div>
          <strong>${esc(c.name)}</strong>
          <small>${esc(c.phone || 'بدون شماره تماس')}</small>
          <small>${esc(c.email || '')}</small>
        </div>
        <div class="item-actions">
          <button data-customer-edit="${c.id}">ویرایش</button>
          <button data-customer-history="${c.id}">سوابق فاکتورها</button>
          <button data-customer-delete="${c.id}">غیرفعال‌سازی</button>
        </div>
      </div>
    `).join('')
    : state.customers.length
      ? '<div class="empty">مشتری‌ای با این عبارت پیدا نشد.</div>'
      : '<div class="empty">هنوز مشتری‌ای ثبت نشده است.</div>';
}
function renderCustomerOptions(){
  const select = $('#customer-select');
  if(!select) return;

  const selectedId = select.value;

  select.innerHTML = '<option value="">انتخاب مشتری...</option>' +
    state.customers.map(c =>
      `<option value="${c.id}">${esc(c.name)}${c.phone ? ' - ' + esc(c.phone) : ''}</option>`
    ).join('');

  select.value = selectedId;
}

function addLine(productId=''){state.lines.push({product_id:productId,quantity:1,unit_price:state.products.find(p=>p.id===Number(productId))?.price??0});renderLines()}
function renderLines(){
 let readonly=!!state.saved, list=readonly?state.saved.lines:state.lines;
 $('#line-rows').innerHTML=list.map((l,index)=>{
  let options='<option value="">انتخاب محصول</option>'+state.products.map(p=>'<option value="'+p.id+'" '+(Number(l.product_id)===p.id?'selected':'')+'>'+esc(p.name)+'</option>').join('');
  return '<tr data-index="'+index+'" style="--row-index:'+index+'"><td>'+fmt(index+1)+'</td><td>'+(readonly?esc(l.product_name):'<select class="product-select">'+options+'</select>')+'</td><td>'+(readonly?fmt(l.quantity):'<input class="qty" type="number" min="1" max="100000" step="1" value="'+esc(l.quantity)+'">')+'</td><td>'+(readonly?fmt(l.unit_price):'<input class="price" type="number" min="0" step="1" value="'+esc(l.unit_price)+'">')+'</td><td class="line-total">'+fmt(Number(l.quantity)*Number(l.unit_price))+' تومان</td><td class="edit-only">'+(readonly?'':'<button class="icon-btn remove" title="حذف ردیف">×</button>')+'</td></tr>';
 }).join('');
 totals();
}
function totals(){let list=state.saved?state.saved.lines:state.lines;let subtotal=list.reduce((n,l)=>n+(Number(l.quantity)||0)*(Number(l.unit_price)||0),0);let rate=Number((state.saved||state.settings).vat_rate||0);let tax=Math.round(subtotal*rate/100);$('#subtotal').textContent=fmt(subtotal)+' تومان';$('#tax').textContent=fmt(tax)+' تومان';$('#total').textContent=fmt(subtotal+tax)+' تومان'}
function reset(){state.saved=null;state.lines=[];$('#customer').value='';$('#customer-select').value = '';$('#customer-phone').value='';$('#invoice-note').value='';$('#issue-date').value=new Date().toLocaleDateString('en-CA');$('#number-preview').textContent='پس از ثبت';document.querySelectorAll('#invoice-paper input,#invoice-paper textarea').forEach(x=>{x.readOnly=false;x.classList.remove('readonly')});document.querySelectorAll('.edit-only').forEach(x=>x.style.display='');document.querySelector('.saved-only').hidden=true;$('#add-line').disabled=false;renderSeller();addLine();page('invoice')}
function showInvoice(inv){const fromCustomerHistory = true; state.saved=inv;$('#back-customer-history').hidden = !state.customerHistory;$('#customer').value=inv.customer;$('#customer-phone').value=inv.customer_phone;$('#customer-select').value = inv.customer_id ? String(inv.customer_id) : '';$('#invoice-note').value=inv.note;$('#issue-date').value=inv.issue_date;$('#number-preview').textContent=inv.number;document.querySelectorAll('#invoice-paper input,#invoice-paper textarea').forEach(x=>{x.readOnly=true;x.classList.add('readonly')});document.querySelectorAll('.edit-only').forEach(x=>x.style.display='none');document.querySelector('.saved-only').hidden=false;renderSeller();renderLines();page('invoice')}
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>page(b.dataset.page));
$('#header-new-invoice').onclick = () => {
  state.customerHistory = false;
  $('#back-customer-history').hidden = true;
  reset();
};$('#product-search').addEventListener('input',renderProducts);
$('#customer-search').addEventListener('input', renderCustomers);
$('#history-search').addEventListener('input',renderHistory);
$('#line-rows').addEventListener('input',e=>{let tr=e.target.closest('tr');if(!tr)return;let line=state.lines[Number(tr.dataset.index)];if(e.target.classList.contains('qty'))line.quantity=e.target.value;if(e.target.classList.contains('price'))line.unit_price=e.target.value;tr.querySelector('.line-total').textContent=fmt(Number(line.quantity)*Number(line.unit_price))+' تومان';totals()});
$('#line-rows').addEventListener('change',e=>{if(!e.target.classList.contains('product-select'))return;let i=Number(e.target.closest('tr').dataset.index),p=state.products.find(p=>p.id===Number(e.target.value));state.lines[i]={product_id:p?.id||'',quantity:state.lines[i].quantity,unit_price:p?.price??0};renderLines()});
$('#line-rows').addEventListener('click',e=>{if(!e.target.classList.contains('remove'))return;state.lines.splice(Number(e.target.closest('tr').dataset.index),1);renderLines()});
$('#add-line').onclick=()=>addLine();
$('#reset-invoice').onclick=reset;$('#new-invoice').onclick=reset;
$('#print-invoice').onclick=()=>window.print();
$('#customer-select').addEventListener('change', e => {
  const customer = state.customers.find(
    c => c.id === Number(e.target.value)
  );

  if (!customer) return;

  $('#customer').value = customer.name || '';
  $('#customer-phone').value = customer.phone || '';
});
$('#save-invoice').onclick=async()=>{
 try{
  let lines=state.lines.map(l=>({product_id:Number(l.product_id),quantity:Number(l.quantity),unit_price:Number(l.unit_price)}));
  if(!$('#customer').value.trim())throw Error('نام خریدار را وارد کنید.');
  if(!lines.length||lines.some(l=>!l.product_id||!Number.isInteger(l.quantity)||l.quantity<1||l.quantity>100000||!Number.isSafeInteger(l.unit_price)||l.unit_price<0))throw Error('محصول، تعداد و قیمت همه ردیف‌ها را بررسی کنید.');
  let inv=await api('/invoices','POST',{
    issue_date:$('#issue-date').value,
    customer:$('#customer').value,
    customer_phone:$('#customer-phone').value,
    customer_id:$('#customer-select').value || null,
    note:$('#invoice-note').value,
    lines
  });  
  await refresh();showInvoice(inv);notify('فاکتور '+inv.number+' ثبت شد. اکنون می‌توانید PDF بگیرید.');
 }catch(e){notify(e.message,true)}
};
$('#product-form').onsubmit=async e=>{e.preventDefault();try{let f=e.currentTarget;await api('/products','POST',{name:f.elements.name.value,price:f.elements.price.value});f.reset();await refresh();notify('محصول ثبت شد.')}catch(e){notify(e.message,true)}};
$('#customer-form').onsubmit = async e => {
  e.preventDefault();

  try {
    let f = e.currentTarget;

    await api('/customers', 'POST', {
      name: f.elements.name.value,
      phone: f.elements.phone.value,
      email: f.elements.email.value,
      address: f.elements.address.value,
      notes: f.elements.notes.value
    });

    f.reset();
    await refresh();
    notify('مشتری با موفقیت ثبت شد.');
  } catch(err) {
    notify(err.message, true);
  }
};
$('#customer-list').onclick = async e => {
  let editButton = e.target.closest('button[data-customer-edit]');
  let deleteButton = e.target.closest('button[data-customer-delete]');
  let historyButton = e.target.closest('button[data-customer-history]');

  let id = Number(
    editButton?.dataset.customerEdit ||
    deleteButton?.dataset.customerDelete ||
    historyButton?.dataset.customerHistory
  );
  if(!id) return;

  let customer = state.customers.find(c => c.id === id);
  if(!customer) return;
  // نمایش سوابق فاکتورهای مشتری
  if(historyButton) {
    try {
      const data = await api('/customers/' + id);
      const invoices = data.invoices || [];

      const modal = $('#customer-history-modal');
      const content = $('#customer-history-content');

      content.innerHTML = `
        <p class="customer-history-name">
          ${esc(customer.name)}
        </p>

        ${
          invoices.length
            ? invoices.map(inv => `
              <button
                type="button"
                class="customer-invoice-row"
                data-customer-invoice="${inv.id}"
              >
                <span>
                  <strong>${esc(inv.number)}</strong>
                  <small>${esc(inv.issue_date)}</small>
                </span>
                <strong>${fmt(inv.total)} تومان</strong>
              </button>
            `).join('')
            : '<p>برای این مشتری هنوز فاکتوری ثبت نشده است.</p>'
        }
      `;

      modal.hidden = false;
    } catch(err) {
      notify(err.message, true);
    }
    return;
  }
  // ویرایش مشتری
  if(editButton) {
    let name = prompt('نام مشتری:', customer.name);
    if(name === null) return;

    let phone = prompt('شماره تماس:', customer.phone || '');
    if(phone === null) return;

    let email = prompt('ایمیل:', customer.email || '');
    if(email === null) return;

    let address = prompt('آدرس:', customer.address || '');
    if(address === null) return;

    let notes = prompt('توضیحات:', customer.notes || '');
    if(notes === null) return;

    try {
      await api('/customers/' + id, 'PUT', {
        name, phone, email, address, notes
      });
      await refresh();
      notify('اطلاعات مشتری ویرایش شد.');
    } catch(err) {
      notify(err.message, true);
    }
  }

  // غیرفعال‌سازی مشتری
  if(deleteButton) {
    if(!confirm('آیا از غیرفعال‌سازی این مشتری مطمئن هستید؟')) return;

    try {
      await api('/customers/' + id, 'DELETE');
      await refresh();
      notify('مشتری غیرفعال شد.');
    } catch(err) {
      notify(err.message, true);
    }
  }
};
$('#product-list').onclick=async e=>{let b=e.target.closest('button');if(!b)return;let id=Number(b.dataset.edit||b.dataset.delete),p=state.products.find(x=>x.id===id);if(b.dataset.edit){let name=prompt('نام محصول',p.name);if(name===null)return;let price=prompt('قیمت پیش‌فرض (تومان)',p.price);if(price===null)return;try{await api('/products/'+id,'PUT',{name,price});await refresh();notify('محصول ویرایش شد.')}catch(err){notify(err.message,true)}}else if(confirm('این محصول از فهرست انتخاب حذف شود؟ فاکتورهای قبلی باقی می‌مانند.')){try{await api('/products/'+id,'DELETE');await refresh();notify('محصول حذف شد.')}catch(err){notify(err.message,true)}}};
$('#settings-form').onsubmit=async e=>{e.preventDefault();let f=e.currentTarget;try{await api('/settings','POST',{seller:f.elements.seller.value,seller_phone:f.elements.seller_phone.value,vat_rate:f.elements.vat_rate.value});await refresh();notify('تنظیمات ذخیره شد.')}catch(err){notify(err.message,true)}};
$('#history-list').onclick=async e=>{let b=e.target.closest('button[data-open]');if(!b)return;try{showInvoice(await api('/invoices/'+b.dataset.open))}catch(err){notify(err.message,true)}};
$('#today').textContent=new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'long'}).format(new Date());
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'&&!state.saved&&!$('#invoice-page').hidden){e.preventDefault();$('#save-invoice').click()}});
refresh().then(reset).catch(e=>notify(e.message,true));
$('#customer-history-content').onclick = async e => {
  const button = e.target.closest('button[data-customer-invoice]');
  if(!button) return;

  try {
    const invoice = await api('/invoices/' + button.dataset.customerInvoice);

    state.customerHistory = true;

    $('#customer-history-modal').hidden = true;

    showInvoice(invoice);
  } catch(err) {
    notify(err.message, true);
  }
};

$('#close-customer-history').onclick = () => {
  $('#customer-history-modal').hidden = true;
};

$('#back-customer-history').onclick = () => {
  page('customers');
  $('#customer-history-modal').hidden = false;
};
$('#customer-history-modal').onclick = e => {
  if(e.target.id === 'customer-history-modal') {
    e.currentTarget.hidden = true;
  }
};