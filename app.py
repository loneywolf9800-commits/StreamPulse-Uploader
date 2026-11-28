import tkinter as tk
from ui_theme import *
from tkinter import ttk, filedialog, messagebox
import os, json, datetime, sys, subprocess, uuid
from pathlib import Path
D=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'StreamPulseUploader'; D.mkdir(exist_ok=True)
F=D/'queue.json'; P=('YouTube','TikTok')
VERSION=(Path(__file__).resolve().parent/'VERSION.txt').read_text(encoding='utf-8').strip()
class App(tk.Tk):
 def __init__(self):
  super().__init__(); self.title('StreamPulse Uploader '+VERSION+' • Studio'); self.geometry('1240x800'); self.minsize(960,680); self.configure(bg=BG); self.jobs=[]; self.proc=None
  if F.exists(): self.jobs=json.loads(F.read_text(encoding='utf-8'))
  changed=False
  for job in self.jobs:
   for p in P:
    if job.get(p)=='Ожидает передачи':job[p]='В очереди';changed=True
   if job.get('TikTok')=='Готово' and not job.get('TikTok_confirmed'):job['TikTok']='Проверить публикацию';changed=True
  if changed:self.save()
  from bridge import Bridge
  try:self.bridge=Bridge()
  except OSError:self.bridge=None
  setup(self)
  header=tk.Frame(self,bg=BG);header.pack(fill='x',padx=24,pady=(18,14))
  label(header,'STREAM / PULSE',bg=BG,fg='#a991ff',font=('Segoe UI',19,'bold')).pack(side='left')
  label(header,'  STUDIO   /   '+VERSION,bg=BG,fg=MUTED,font=('Segoe UI',10)).pack(side='left',padx=8)
  ttk.Button(header,text='✦  AI • Названия и теги',style='Accent.TButton',command=self.ai).pack(side='right')
  ttk.Button(header,text='↻  Обновить',command=self.request_update).pack(side='right',padx=8)
  main=tk.Frame(self,bg=BG);main.pack(fill='both',expand=True,padx=24)
  main.columnconfigure(1,weight=1);main.rowconfigure(0,weight=1)
  side=ttk.Frame(main,padding=14,width=210);side.grid(row=0,column=0,sticky='ns',padx=(0,12))
  def section(name):ttk.Label(side,text=name,style='Muted.TLabel',font=('Segoe UI',9,'bold')).pack(anchor='w',pady=(16,7))
  def btn(name,cmd,accent=False):ttk.Button(side,text=name,command=cmd,style='Accent.TButton' if accent else 'TButton').pack(fill='x',pady=3)
  ttk.Label(side,text='Рабочая область',style='Heading.TLabel').pack(anchor='w')
  section('МЕДИАТЕКА');btn('+  Добавить файлы',self.files,True);btn('+  Добавить папку',self.folder);btn('Удалить выбранные',self.remove);btn('Следующий по плану',self.next)
  section('АККАУНТЫ • CHROME');self.account_vars={}
  for platform in P:
   self.account_vars[platform]=tk.StringVar(value=platform+': не подключён');ttk.Label(side,textvariable=self.account_vars[platform],wraplength=180,style='Muted.TLabel').pack(anchor='w');btn('Подключить '+platform,lambda p=platform:self.connect_account(p))
  btn('Настроить расширение',self.pair)
  section('ПУБЛИКАЦИЯ');btn('Загрузить YouTube',lambda:self.upload('YouTube'));btn('Готово: YouTube',lambda:self.done('YouTube'));btn('Загрузить TikTok',lambda:self.upload('TikTok'));btn('Подтвердить TikTok',lambda:self.done('TikTok'));btn('Вернуть в очередь',self.reset_jobs)
  center=tk.Frame(main,bg=BG);center.grid(row=0,column=1,sticky='nsew');center.rowconfigure(1,weight=1);center.columnconfigure(0,weight=1)
  stats=tk.Frame(center,bg=BG);stats.grid(row=0,column=0,sticky='ew',pady=(0,12));self.metrics=[]
  for i,name in enumerate(('ВИДЕО В ОЧЕРЕДИ','ОЖИДАЮТ ЗАГРУЗКИ','ГОТОВЫЕ ПУБЛИКАЦИИ')):
   stats.columnconfigure(i,weight=1,uniform='stat');card=ttk.Frame(stats,padding=(12,9));card.grid(row=0,column=i,sticky='ew',padx=(0,8) if i<2 else 0);ttk.Label(card,text=name,style='Muted.TLabel',font=('Segoe UI',9)).pack(anchor='w');v=tk.StringVar(value='0');self.metrics.append(v);ttk.Label(card,textvariable=v,font=('Segoe UI',23,'bold')).pack(anchor='w')
  queuebox=ttk.Frame(center,padding=12);queuebox.grid(row=1,column=0,sticky='nsew');queuebox.columnconfigure(0,weight=1);queuebox.rowconfigure(1,weight=1)
  top=ttk.Frame(queuebox);top.grid(row=0,column=0,columnspan=2,sticky='ew',pady=(0,9));ttk.Label(top,text='Очередь видео',style='Heading.TLabel').pack(side='left');ttk.Button(top,text='Смотреть',command=self.preview).pack(side='right')
  self.tree=ttk.Treeview(queuebox,columns=('f','d','y','t'),show='headings',height=5,selectmode='extended');self.tree.grid(row=1,column=0,sticky='nsew');scroll=ttk.Scrollbar(queuebox,orient='vertical',command=self.tree.yview);scroll.grid(row=1,column=1,sticky='ns');self.tree.configure(yscrollcommand=scroll.set)
  for k,t,w in [('f','Видео',300),('d','План публикации',155),('y','YouTube Shorts',125),('t','TikTok',100)]:self.tree.heading(k,text=t,anchor='w');self.tree.column(k,width=w,minwidth=75,stretch=k=='f')
  self.tree.tag_configure('odd',background='#171c27');self.tree.bind('<<TreeviewSelect>>',self.select)
  panel=ttk.Frame(center,padding=14);panel.grid(row=2,column=0,sticky='ew',pady=(12,0));panel.columnconfigure(0,weight=1);panel.columnconfigure(1,weight=1)
  ttk.Label(panel,text='Редактор публикации',style='Heading.TLabel').grid(row=0,column=0,sticky='w',pady=(0,8));ttk.Button(panel,text='Копировать текст',command=self.copy).grid(row=0,column=1,sticky='e')
  self.titlev=tk.StringVar(value='Однажды в Зоне | STALKER RP');self.date=tk.StringVar(value=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'));self.interval=tk.StringVar(value='12')
  ttk.Label(panel,text='Название',style='Muted.TLabel').grid(row=1,column=0,columnspan=2,sticky='w');ttk.Entry(panel,textvariable=self.titlev).grid(row=2,column=0,columnspan=2,sticky='ew',pady=(3,7))
  ttk.Label(panel,text='Описание и хештеги',style='Muted.TLabel').grid(row=3,column=0,columnspan=2,sticky='w');self.desc=text(panel,3);self.desc.grid(row=4,column=0,columnspan=2,sticky='ew',pady=(3,8));self.desc.insert('1.0','#STALKERRP #СталкерРП #DayZ #ЯшкаСталкер #Shorts')
  timing=ttk.Frame(panel);timing.grid(row=5,column=0,columnspan=2,sticky='ew');timing.columnconfigure(0,weight=1);timing.columnconfigure(1,weight=1)
  for i,(name,var) in enumerate((('Начало • ГГГГ-ММ-ДД ЧЧ:ММ',self.date),('Интервал, часов',self.interval))):ttk.Label(timing,text=name,style='Muted.TLabel').grid(row=0,column=i,sticky='w');ttk.Entry(timing,textvariable=var).grid(row=1,column=i,sticky='ew',padx=(0,8) if i==0 else 0,pady=4)
  self.y=tk.BooleanVar(value=True);self.t=tk.BooleanVar(value=True);r=ttk.Frame(panel);r.grid(row=6,column=0,columnspan=2,sticky='ew',pady=(4,0));ttk.Checkbutton(r,text='YouTube Shorts',variable=self.y).pack(side='left');ttk.Checkbutton(r,text='TikTok',variable=self.t).pack(side='left');ttk.Button(r,text='Применить к выбранным',style='Accent.TButton',command=self.apply).pack(side='right')
  self.status=tk.StringVar(value='Публикацию подтверждайте на сайте. Расписание — локальная очередь.');label(self,'●  Локальная рабочая область',bg=BG,fg='#7dd9b1').pack(side='bottom',anchor='w',padx=24,pady=(0,8));tk.Label(self,textvariable=self.status,bg=BG,fg=MUTED,anchor='w',font=('Segoe UI',9),wraplength=900).pack(fill='x',padx=24,pady=(8,3));self.refresh();self.after(1000,self.poll_bridge)
 def request_update(self):
  if messagebox.askyesno('Обновление','Проверить обновление и перезапустить программу? Несохранённый текст в редакторе будет потерян.'):
   self.restart_requested=True;self.destroy()
 def pair(self):
  if not self.bridge:messagebox.showerror("Chrome","Порт 17643 занят. Закройте другие экземпляры программы.");return
  self.clipboard_clear();self.clipboard_append(self.bridge.token)
  messagebox.showinfo("Связь Chrome","Ключ скопирован. Откройте chrome://extensions, включите режим разработчика, загрузите папку chrome_extension из папки программы. В YouTube Studio или TikTok Studio откройте расширение, вставьте ключ и нажмите Подключить аккаунт.")
 def connect_account(self,p):
  if not self.bridge:messagebox.showerror("Chrome","Локальная связь недоступна: закройте другие копии StreamPulse.");return
  from browser import open_account
  self.clipboard_clear();self.clipboard_append(self.bridge.token)
  try:open_account(p)
  except OSError as e:messagebox.showerror("Chrome",str(e));return
  self.status.set("Ожидание подключения "+p+". Откройте расширение StreamPulse в Chrome, вставьте ключ (Ctrl+V), подтвердите аккаунт.")
 def poll_bridge(self):
  if self.bridge:
   for p,c in list(self.bridge.accounts.items()):
    self.account_vars[p].set(p+": "+(c.get("name") or c["id"])+( " (подтверждён вручную)" if c.get("manual") else " (связан)"))
   c=self.bridge.channel
   if c and getattr(self,"last_channel",None)!=c:
    self.last_channel=c.copy();self.status.set("YouTube подключён: "+(c.get("name") or c["id"]))
   if self.bridge.result:
    self.status.set(self.bridge.result);self.bridge.result=""
   while not self.bridge.events.empty():
    event=self.bridge.events.get_nowait()
    for job in self.jobs:
     if job['id']==event['job_id']:
      job[event['platform']]='Передано в Studio' if event['state']=='submitted' else 'В очереди';self.save();self.refresh();break
  self.after(1000,self.poll_bridge)
 def ai(self):
  from ai_ui import open_ai
  open_ai(self)
 def save(self):
  tmp=F.with_suffix('.tmp');tmp.write_text(json.dumps(self.jobs,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(F)
 def refresh(self):
  old=self.tree.selection();self.tree.delete(*self.tree.get_children())
  for n,j in enumerate(self.jobs):self.tree.insert('','end',iid=j['id'],values=(Path(j['file']).name,j['date'],j[P[0]],j[P[1]]),tags=('odd',) if n%2 else ())
  for v,n in zip(self.metrics,(len(self.jobs),sum(any(j[p] not in ('Готово','—') for p in P) for j in self.jobs),sum(j[p]=='Готово' for j in self.jobs for p in P))):v.set(str(n))
  for i in old:
   if self.tree.exists(i):self.tree.selection_add(i)
 def selected(self):return [j for j in self.jobs if j['id'] in self.tree.selection()]
 def one(self):
  a=self.selected()
  if len(a)==1:return a[0]
  messagebox.showinfo('Очередь','Выберите один ролик.')
 def select(self,e=None):
  a=self.selected()
  if len(a)==1:
   j=a[0];self.titlev.set(j['title']);self.date.set(j['date']);self.desc.delete('1.0','end');self.desc.insert('1.0',j['description']);self.y.set(j[P[0]]!='—');self.t.set(j[P[1]]!='—')
 def timing(self):
  try:
   d=datetime.datetime.strptime(self.date.get(),'%Y-%m-%d %H:%M');h=float(self.interval.get().replace(',','.'));assert 0<h<=8760;return d,datetime.timedelta(hours=h)
  except Exception:messagebox.showerror('Дата','Проверьте дату и интервал.')
 def files(self):self.add(filedialog.askopenfilenames(filetypes=[('Видео','*.mp4 *.mov *.webm *.mkv *.avi *.m4v')]))
 def folder(self):
  d=filedialog.askdirectory()
  if d:self.add(sorted(str(p) for p in Path(d).iterdir() if p.is_file() and p.suffix.lower() in {'.mp4','.mov','.webm','.mkv','.avi','.m4v'}))
 def fields(self,j,d):
  j.pop('tiktok_description',None);j.update(title=self.titlev.get(),description=self.desc.get('1.0','end-1c'),date=d.strftime('%Y-%m-%d %H:%M'))
  for p,v in zip(P,(self.y,self.t)):
   if j.get(p) not in ('Готово','Передано в Studio','Проверить публикацию','Ожидает передачи'):j[p]='В очереди' if v.get() else '—'
 def add(self,paths):
  if not paths:return
  t=self.timing()
  if not t:return
  d,step=t;seen={j['file'] for j in self.jobs}
  for p in paths:
   if p in seen:continue
   j=dict(id=uuid.uuid4().hex,file=p);self.fields(j,d);self.jobs.append(j);seen.add(p);d+=step
  self.save();self.refresh()
 def apply(self):
  t=self.timing()
  if not t:return
  d,step=t
  for j in self.selected():self.fields(j,d);d+=step
  self.save();self.refresh()
 def remove(self):
  a=self.selected()
  if a and messagebox.askyesno('Удаление','Убрать записи? Файлы останутся на диске.'):
   self.jobs=[j for j in self.jobs if j not in a];self.save();self.refresh()
 def next(self):
  now=datetime.datetime.now().strftime('%Y-%m-%d %H:%M');a=sorted((j for j in self.jobs if j['date']<=now and any(j[p]=='В очереди' for p in P)),key=lambda j:j['date'])
  if not a:messagebox.showinfo('План','Нет роликов с наступившим временем.');return
  self.tree.selection_set(a[0]['id']);self.tree.see(a[0]['id'])
 def preview(self):
  j=self.one()
  if j:
   try:os.startfile(j['file'])
   except OSError as e:messagebox.showerror('Видео',str(e))
 def copy(self):self.clipboard_clear();self.clipboard_append(self.titlev.get()+'\n'+self.desc.get('1.0','end-1c'));self.status.set('Текст скопирован.')
 def upload(self,p):
  j=self.one()
  if not j:return
  if j[p]=='—':return
  if not self.bridge or p not in self.bridge.accounts:
   messagebox.showinfo("Аккаунт","Сначала подключите "+p+" через расширение Chrome.");self.connect_account(p);return
  if j[p]=='Готово' and not messagebox.askyesno('Повтор','Загрузить повторно?'):return
  if not Path(j['file']).is_file():messagebox.showerror('Файл','Видео не найдено.');return
  if self.bridge and p in self.bridge.accounts:
   import mimetypes
   c=self.bridge.accounts[p]
   if not messagebox.askyesno('Канал', 'Подготовить ролик для '+(c.get('name') or c['id'])+'?'):return
   if self.bridge.job:messagebox.showinfo('Загрузка','Сначала завершите текущую передачу.');return
   self.bridge.job=dict(job_id=j['id'],transfer_id=uuid.uuid4().hex,platform=p,file=j['file'],name=Path(j['file']).name,title=j['title'],description=j['description'] if p=='YouTube' else j.get('tiktok_description',j['title']+'\n'+j['description']),channel=c['id'],date=j['date'],size=Path(j['file']).stat().st_size,mime=mimetypes.guess_type(j['file'])[0] or 'video/mp4')
   j[p]='Ожидает передачи';self.save();self.refresh();self.open(p);self.status.set('Откройте расширение StreamPulse в Studio и нажмите Передать видео и текст.');return
  self.open(p,j)
 def open(self,p,j=None):
  from browser import open_studio
  try:open_studio(p)
  except OSError as e:messagebox.showerror('Chrome',str(e));return
  self.status.set('Открыт обычный Chrome. Проверьте выбранный аккаунт на сайте.')
  if j:self.upload_helper(p,j)
  elif p=='YouTube' and self.bridge and not self.bridge.channel:self.pair()
 def upload_helper(self,p,j):
  w=tk.Toplevel(self);w.title('Подготовка загрузки • '+p);w.geometry('650x470');w.configure(bg=BG)
  panel=ttk.Frame(w,padding=18);panel.pack(fill='both',expand=True)
  ttk.Label(panel,text='Загрузка • '+p,style='Heading.TLabel').pack(anchor='w')
  ttk.Label(panel,text='Проверьте канал в Chrome. Откройте форму загрузки и вставьте путь к файлу. Затем скопируйте текст и подтвердите публикацию на сайте.',wraplength=590).pack(anchor='w',pady=12)
  def copy_value(value):
   self.clipboard_clear();self.clipboard_append(value);self.update_idletasks();notice.set('Скопировано. Вставьте в Chrome (Ctrl+V).')
  description=j['description'] if p=='YouTube' else j.get('tiktok_description',j['title']+'\n'+j['description'])
  for title,value in [('Путь к видео',j['file']),('Название',j['title']),('Описание и хештеги',description)]:
   row=ttk.Frame(panel);row.pack(fill='x',pady=5);ttk.Label(row,text=title).pack(side='left');ttk.Button(row,text='Копировать',command=lambda v=value:copy_value(v)).pack(side='right')
   ttk.Label(panel,text=value,wraplength=580).pack(anchor='w',pady=(0,5))
  def folder():
   try:subprocess.Popen(['explorer.exe','/select,',str(Path(j['file']).resolve())])
   except OSError as e:messagebox.showerror('Файл',str(e))
  ttk.Button(panel,text='Показать видео в папке',command=folder).pack(anchor='w',pady=7)
  notice=tk.StringVar(value='Видео не отправляется автоматически.');ttk.Label(panel,textvariable=notice,wraplength=580).pack(anchor='w',pady=6)
  ttk.Button(panel,text='Закрыть',command=w.destroy).pack(anchor='e')
 def reset_jobs(self):
  jobs=self.selected()
  if not jobs or not messagebox.askyesno('Очередь','Вернуть выбранные ролики в очередь? Убедитесь, что они не опубликованы на сайте.'):return
  if self.bridge and self.bridge.job and any(j['id']==self.bridge.job['job_id'] for j in jobs):self.bridge.job=None
  for j in jobs:
   for p in P:
    if j[p]!='—':j[p]='В очереди';j.pop(p+'_confirmed',None)
  self.save();self.refresh()
 def done(self,p):
  j=self.one()
  if not j or j[p]=='—':return
  if j[p] not in ('Передано в Studio','Проверить публикацию','Готово'):
   messagebox.showwarning('Публикация','Сначала передайте ролик в Studio.');return
  if messagebox.askyesno('Подтверждение','Вы лично убедились в списке публикаций сайта, что именно этот ролик опубликован или запланирован?'):
   j[p]='Готово';j[p+'_confirmed']=True;self.save();self.refresh()
if __name__=='__main__':
 app=App();app.mainloop();raise SystemExit(23 if getattr(app,'restart_requested',False) else 0)
