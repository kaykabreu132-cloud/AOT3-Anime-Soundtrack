from install import *
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import threading,queue
def go():
 root=tk.Tk();root.title('A.O.T. 3   •   Trilha do anime');root.configure(bg='#101917')
 root.resizable(True,False)
 bg='#101917';gold='#eed39c';fg='#f3f5ed';muted='#b9cbc5'
 def label(text,size=10,color=fg,**opts):
  t=tk.Label(root,text=text,font=('Segoe UI',size),bg=bg,fg=color,anchor='w',**opts)
  t.pack(fill='x',padx=26,pady=3);return t
 label('STEAM    /    26917873                                 BETA  •  REVISÃO 30    •    WINDOWS',9,gold)
 label('Trilha do anime',22)
 label('Extraia o ZIP inteiro e mantenha a pasta Musicas junto do instalador.',10,muted)
 buttons=[];busy=False;q=queue.Queue()
 def pathbox(title,default):
  label(title,10,gold)
  row=tk.Frame(root,bg=bg);row.pack(fill='x',padx=26,pady=(0,8))
  v=tk.StringVar(value=default)
  entry=ttk.Entry(row,textvariable=v,width=61,font=('Segoe UI',10))
  entry.pack(side='left',fill='x',expand=True,ipady=4)
  def browse():
   a=filedialog.askdirectory(title=title,initialdir=v.get() or None)
   if a:v.set(a)
  b=ttk.Button(row,text='Procurar…',command=browse);b.pack(side='left',padx=(8,0),ipady=3);buttons.extend([b,entry])
  return v
 game=pathbox('Pasta do jogo',locate())

 bar=ttk.Progressbar(root,maximum=100);bar.pack(fill='x',padx=26,pady=(12,4))
 status=label('Feche o jogo antes de instalar ou restaurar.',10,muted,wraplength=580,height=2,justify='left')
 row=tk.Frame(root,bg=bg);row.pack(fill='x',padx=26,pady=(4,12))
 def ask(s):
  done=threading.Event();reply=[];q.put(('ask',(s,done,reply)));done.wait();return reply[0]
 def start(mode):
  nonlocal busy
  if busy:return
  g=game.get().strip().strip('"');f=str(ROOT/'Musicas')
  if not g:messagebox.showinfo('Pasta do jogo','Escolha a pasta que contém AOT3.exe.');return
  busy=True;bar['value']=0
  for b in buttons:b.configure(state='disabled')
  def work():
   try:q.put(('ok',run(g,mode,f,lambda x:q.put(('log',x)),lambda x:q.put(('bar',x)),ask)))
   except Exception as e:q.put(('error',str(e) or 'Falha na conferência.'))
  threading.Thread(target=work).start()
 def pump():
  nonlocal busy
  while not q.empty():
   k,v=q.get()
   if k=='bar':bar['value']=v
   elif k=='log':status.config(text=v)
   elif k=='ask':
    s,done,reply=v;reply.append(messagebox.askyesno('Confirmar',s));done.set()
   else:
    busy=False
    for b in buttons:b.configure(state='normal')
    status.config(text=v)
    (messagebox.showerror if k=='error' else messagebox.showinfo)('Trilha do anime',v)
  root.after(90,pump)
 for name,mode in [('Instalar','install'),('Conferir','check'),('Restaurar','restore')]:
  b=tk.Button(row,text=name,relief='flat',bg=gold if mode=='install' else '#2f4541',fg=bg if mode=='install' else fg,font=('Segoe UI',11,'bold'),command=lambda m=mode:start(m))
  b.pack(side='left',expand=True,fill='both',padx=3,ipady=5);buttons.append(b)
 root.protocol('WM_DELETE_WINDOW',lambda:messagebox.showinfo('Aguarde','Espere a operação terminar.') if busy else root.destroy())
 pump()
 if sys.argv[1:]==['--ui-test']:root.after(800,root.destroy)
 root.mainloop()
if __name__=='__main__':
 mutex=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\AOT3OstBetaR30')
 if ctypes.windll.kernel32.GetLastError()==183:sys.exit(1)
 if len(sys.argv)==5 and sys.argv[1]=='--sandbox':
  p=Path(sys.argv[2]).resolve()
  check((p/'AOT3.exe').stat().st_size==0 and (p/'teste.local').exists(),'Apenas cópia de teste.')
  with (p/'teste.log').open('a',encoding='utf8') as f:
   def log(s):print(s,file=f,flush=True)
   try:log(run(p,sys.argv[3],sys.argv[4],log))
   except Exception as e:log(repr(e));sys.exit(2)
 else:go()

