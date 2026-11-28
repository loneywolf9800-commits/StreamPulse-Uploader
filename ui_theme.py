import tkinter as tk
from tkinter import ttk
BG='#101218'; PANEL='#191d27'; FIELD='#11151e'; LINE='#2b3342'; TEXT='#eef1f8'; MUTED='#a0aabd'; ACCENT='#8062ed'
def setup(root):
 s=ttk.Style(root);s.theme_use('clam')
 s.configure('.',background=PANEL,foreground=TEXT,font=('Segoe UI',10),bordercolor=LINE,lightcolor=PANEL,darkcolor=PANEL,fieldbackground=FIELD,troughcolor=FIELD)
 s.configure('TFrame',background=PANEL);s.configure('TLabel',background=PANEL,foreground=TEXT)
 s.configure('Muted.TLabel',foreground=MUTED);s.configure('Heading.TLabel',font=('Segoe UI',15,'bold'));s.configure('TButton',background='#282e3d',foreground=TEXT,padding=(12,9),borderwidth=0,relief='flat',focuscolor='#282e3d')
 s.map('TButton',background=[('pressed','#414b61'),('active','#343e52')]);s.configure('Accent.TButton',background=ACCENT,foreground='white',focuscolor=ACCENT);s.map('Accent.TButton',background=[('pressed','#6046c5'),('active','#947bff')]);s.configure('Treeview',background=FIELD,fieldbackground=FIELD,foreground=TEXT,rowheight=36,borderwidth=0);s.map('Treeview',background=[('selected','#403571')],foreground=[('selected','white')]);s.configure('Treeview.Heading',background='#252b38',foreground=MUTED,relief='flat',padding=(8,10),font=('Segoe UI',9,'bold'));s.map('Treeview.Heading',background=[('active','#30394a')]);s.configure('TEntry',padding=8,insertcolor=TEXT);s.configure('TCombobox',padding=7,arrowcolor=TEXT);s.map('TCombobox',fieldbackground=[('readonly',FIELD)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',FIELD)],selectforeground=[('readonly',TEXT)]);s.configure('TCheckbutton',padding=5,indicatorbackground=FIELD);s.map('TCheckbutton',indicatorbackground=[('selected',ACCENT),('!selected',FIELD)]);s.configure('TScrollbar',background='#343d4e',arrowcolor=MUTED,borderwidth=0)
 root.option_add('*TCombobox*Listbox.background',FIELD);root.option_add('*TCombobox*Listbox.foreground',TEXT);root.option_add('*TCombobox*Listbox.selectBackground',ACCENT)
def text(parent,height=3):
 return tk.Text(parent,height=height,background=FIELD,foreground=TEXT,insertbackground=TEXT,selectbackground=ACCENT,relief='flat',highlightthickness=1,highlightbackground=LINE,highlightcolor=ACCENT,padx=10,pady=8,font=('Segoe UI',10),wrap='word',undo=True)
def label(parent,value,**kw):
 return tk.Label(parent,text=value,bg=kw.pop('bg',PANEL),fg=kw.pop('fg',TEXT),font=kw.pop('font',('Segoe UI',10)),**kw)
