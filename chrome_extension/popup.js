const $=id=>document.getElementById(id); const base='http://127.0.0.1:17643';
chrome.storage.local.get('key').then(x=>$('key').value=x.key||'');
async function api(path,data){const key=$('key').value.trim();await chrome.storage.local.set({key});const r=await fetch(base+path,{headers:{'X-Pulse-Key':key},...(data?{method:'POST',body:JSON.stringify(data)}:{})});if(!r.ok)throw Error('Связь с программой: '+r.status);return r;}
async function tab(){const [t]=await chrome.tabs.query({active:true,currentWindow:true});if(!t?.url?.startsWith('https://studio.youtube.com/'))throw Error('Откройте YouTube Studio');return t;}
async function channel(t){const [{result}]=await chrome.scripting.executeScript({target:{tabId:t.id},func:()=>({id:location.pathname.match(/\/channel\/(UC[\w-]+)/)?.[1]||'',name:document.querySelector('#channel-name')?.innerText?.trim()||''})});if(!result.id)throw Error('Не найден ID канала. Откройте главную страницу Studio');return result;}
async function run(f){try{$('status').textContent='Работаю…';await f()}catch(e){$('status').textContent=e.message;}}
$('connect').onclick=()=>run(async()=>{const [t]=await chrome.tabs.query({active:true,currentWindow:true});const u=new URL(t.url);let c;if(u.origin==='https://studio.youtube.com'){c=await channel(t);c.platform='YouTube';if(!c.name)c.name=$('account').value.trim();}else if(u.origin==='https://www.tiktok.com' && u.pathname.startsWith('/tiktokstudio')){const name=$('account').value.trim();if(!name)throw Error('Введите имя или @ник аккаунта, который видите в TikTok Studio.');c={platform:'TikTok',id:name,name,manual:true};}else throw Error('Откройте Studio и войдите в нужный аккаунт.');await api('/channel',c);$('status').textContent='Связано: '+(c.name||c.id)+(c.manual?' (подтверждено вручную)':'');});
$('send').onclick=()=>run(async()=>{
 const [t]=await chrome.tabs.query({active:true,currentWindow:true});
 const j=await (await api('/job')).json();
 if(!j)throw Error('Выберите ролик в StreamPulse и нажмите Загрузить');
 const u=new URL(t.url);
 if(j.platform==='YouTube'){if(u.origin!=='https://studio.youtube.com')throw Error('Откройте YouTube Studio');const c=await channel(t);if(c.id!==j.channel)throw Error('Выбран другой канал!');}
 else {if(u.origin!=='https://www.tiktok.com'||!u.pathname.startsWith('/tiktokstudio/upload'))throw Error('Откройте страницу загрузки TikTok Studio');if($('account').value.trim()!==j.channel)throw Error('Введите подтверждённый ник аккаунта TikTok');}
 const [{result:ready}]=await chrome.scripting.executeScript({target:{tabId:t.id},func:()=>Array.from(document.querySelectorAll('input[type=file]')).some(e=>!e.accept||/video|mp4|mov/i.test(e.accept))});
 if(!ready)throw Error('Откройте пустую форму загрузки видео. Если есть черновик, сначала завершите его.');
 if(j.size>100*1024*1024)throw Error('Видео больше 100 МБ: ограничение текущей версии.');
 if(!confirm('Передать '+j.name+' в '+j.platform+' ('+j.channel+')? Проверьте аккаунт и отсутствие незавершённого черновика.'))return;
 const blob=await (await api('/video')).blob();
 if(blob.size!==j.size)throw Error('Размер файла не совпадает');
 const encoded=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(blob)});
 const [{result}]=await chrome.scripting.executeScript({target:{tabId:t.id},func:async(bytes,j)=>{
  const input=Array.from(document.querySelectorAll('input[type=file]')).find(e=>!e.accept||/video|mp4|mov/i.test(e.accept));
  if(!input||input.files.length)return {state:'error',message:'Форма отсутствует или уже содержит файл'};
  const dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(atob(bytes),c=>c.charCodeAt(0))],j.name,{type:j.mime}));
  input.files=dt.files;input.dispatchEvent(new Event('input',{bubbles:true}));input.dispatchEvent(new Event('change',{bubbles:true}));
  function fill(el,val){el.focus();if(el instanceof HTMLTextAreaElement){Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,val);el.dispatchEvent(new Event('input',{bubbles:true}));}else{const range=document.createRange();range.selectNodeContents(el);const sel=getSelection();sel.removeAllRanges();sel.addRange(range);if(!document.execCommand('insertText',false,val)){el.textContent=val;el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:val}));}}}
  for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,500));
   if(j.platform==='YouTube'){const fields=document.querySelectorAll('ytcp-social-suggestions-textbox #textbox');if(fields.length>=2){fill(fields[0],j.title);fill(fields[1],j.description);return {state:'submitted',message:'Файл передан в YouTube Studio. Проверьте текст, загрузку и публикацию.'};}}
   else {const candidates=Array.from(document.querySelectorAll('[contenteditable=true], textarea')).filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0);const editor=candidates.find(e=>e.matches('.public-DraftEditor-content,[data-testid*="caption"],[data-e2e*="caption"],[aria-label*="description" i],[aria-label*="описание" i],[placeholder*="description" i],[placeholder*="описание" i]'))||(candidates.length===1?candidates[0]:null);if(editor){fill(editor,j.description);return {state:'submitted',message:'Файл передан в TikTok Studio. Проверьте описание и загрузку. Время из очереди: '+j.date+'. Подтвердите публикацию на сайте.'};}}
  }
  return {state:'submitted',message:'Файл передан форме, но редактор не найден. Проверьте загрузку и заполните текст вручную.'};
 },args:[encoded,j]});
 await api('/result',{...result,transfer_id:j.transfer_id});$('status').textContent=result.message;
});
