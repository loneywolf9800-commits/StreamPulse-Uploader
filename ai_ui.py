import tkinter as tk
from tkinter import ttk,messagebox
import threading,queue,json
from ai import generate,MODEL
from ui_theme import BG, text

def open_ai(app):
    if getattr(app,'ai_window',None) and app.ai_window.winfo_exists():app.ai_window.lift();return
    win=tk.Toplevel(app);app.ai_window=win;win.title('StreamPulse AI');win.geometry('940x780');win.minsize(820,720);win.configure(bg=BG)
    from pathlib import Path
    from app import D
    cfg=D/'ai_settings.json';settings={}
    try:settings=json.loads(cfg.read_text(encoding='utf-8'))
    except (OSError,ValueError):pass
    frame=ttk.Frame(win,padding=14);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Локальный AI • названия и хештеги',font=('Segoe UI',17,'bold')).pack(anchor='w')
    ttk.Label(frame,text='Профиль стримера: игры, постоянные теги, промокоды и ссылки').pack(anchor='w',pady=5)
    context=text(frame,3);context.pack(fill='x');context.insert('1.0',settings.get('context','Яшка Сталкер | STALKER RP / DayZ | #ЯшкаСталкер #STALKERRP'))
    row=ttk.Frame(frame);row.pack(fill='x',pady=8)
    style=tk.StringVar(value=settings.get('style','Универсальный'));ttk.Combobox(row,textvariable=style,values=['Универсальный','Юмор','Атмосферный RP','Экшен'],state='readonly',width=18).pack(side='left')
    speech=tk.BooleanVar(value=settings.get('speech',False));ttk.Checkbutton(row,text='Анализ речи (Whisper)',variable=speech).pack(side='left',padx=10)
    status=tk.StringVar(value='Выберите ролики в главном окне.');ttk.Label(frame,textvariable=status,wraplength=780).pack(anchor='w')
    results={};events=queue.Queue();busy=False;current=None
    listing=ttk.Combobox(frame,state='readonly');listing.pack(fill='x',pady=6)
    title=tk.StringVar();titles=ttk.Combobox(frame,textvariable=title);titles.pack(fill='x',pady=4)
    boxes={}
    for key,label,height in [('description','Описание',3),('youtube_tags','YouTube Shorts',2),('tiktok_tags','TikTok',2)]:
        ttk.Label(frame,text=label).pack(anchor='w');box=text(frame,height);box.pack(fill='x');boxes[key]=box
    def load(*_):
        nonlocal current
        idx=listing.current();keys=list(results)
        if idx<0 or idx>=len(keys):return
        current=keys[idx];r=results[current];titles.configure(values=r['titles']);title.set(r['titles'][0])
        for k,b in boxes.items():b.delete('1.0','end');b.insert('1.0',r[k])
    listing.bind('<<ComboboxSelected>>',load)
    def commit(ids):
        for j in app.jobs:
            if j['id'] not in ids:continue
            r=results[j['id']];t=title.get() if j['id']==current else r['titles'][0];d={k:b.get('1.0','end-1c') for k,b in boxes.items()} if j['id']==current else r
            j.update(title=t[:100],description=(d['description']+'\n'+d['youtube_tags']).strip(),tiktok_description=(t+'\n'+d['description']+'\n'+d['tiktok_tags']).strip())
        app.save();app.refresh();app.select();status.set('Результаты сохранены в очереди. Проверьте перед публикацией.')
    def run(all_jobs=False):
        nonlocal busy,current
        if busy:return
        jobs=[dict(j) for j in (app.jobs if all_jobs else app.selected()) if not all(j[p] in ('Готово','—') for p in ('YouTube','TikTok'))]
        if not jobs:messagebox.showinfo('AI','Нет выбранных роликов для обработки.',parent=win);return
        c=context.get('1.0','end-1c');s=style.get();sp=speech.get();cfg.write_text(json.dumps(dict(context=c,style=s,speech=sp),ensure_ascii=False),encoding='utf-8');busy=True;results.clear();current=None;listing.set('');status.set('Обработка…')
        def worker():
            for i,j in enumerate(jobs,1):
                try:r=generate(j['file'],c,s,sp,progress=lambda msg:events.put(('status',f'{i}/{len(jobs)} • {msg}')));events.put(('result',j,r))
                except Exception as e:events.put(('error',str(e)));break
            events.put(('done',))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal busy
        try:
            while True:
                e=events.get_nowait()
                if e[0]=='status':status.set(e[1])
                elif e[0]=='result':
                    j,r=e[1:];r['_file']=Path(j['file']).name;results[j['id']]=r;listing.configure(values=[v['_file'] for v in results.values()]);listing.current(len(results)-1);load()
                elif e[0]=='error':messagebox.showerror('AI',e[1],parent=win)
                elif e[0]=='done':busy=False;status.set(f'Подготовлено: {len(results)}. Проверьте и примените результаты.')
        except queue.Empty:pass
        if win.winfo_exists():win.after(150,poll)
    row=ttk.Frame(frame);row.pack(fill='x',pady=8)
    for caption,cmd in [('AI для выбранных',lambda:run()),('AI для всей очереди',lambda:run(True)),('Применить этот',lambda:commit([current]) if current in results else None),('Применить все',lambda:commit(list(results)) if results and messagebox.askyesno('AI','Сохранить все подготовленные результаты?',parent=win) else None)]:ttk.Button(row,text=caption,command=cmd,style='Accent.TButton' if caption.startswith('AI для') else 'TButton').pack(side='left',padx=3)
    def close():
        if busy:messagebox.showinfo('AI','Дождитесь завершения текущей обработки.',parent=win)
        else:win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);poll()
