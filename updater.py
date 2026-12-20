from pathlib import Path
import os,sys,io,zipfile,hashlib,json,re,time,shutil,subprocess,threading,queue,urllib.request as web,concurrent.futures as cf,ctypes,traceback
assets=Path(__file__).resolve().parent
base=Path(os.environ['LOCALAPPDATA'])/'Kelltomal'/'VODKA-Mod-Updater'
base.mkdir(parents=True,exist_ok=True)
home=base
game=None
state=None
scan='--scan' in sys.argv
auto='--auto' in sys.argv and not scan
def setup():
 global game,state,home
 import tkinter as tk
 from tkinter import filedialog,messagebox
 settings=base/'folder.txt'
 root=tk.Tk()
 root.withdraw()
 folder=next((a for a in sys.argv[1:] if not a.startswith('--')),None)
 if not folder and settings.exists() and '--choose' not in sys.argv:
  folder=settings.read_text(encoding='utf8')
 if not folder or not (Path(folder)/'vodka-launcher.exe').is_file():
  folder=filedialog.askdirectory(title='Select the VODKA folder containing vodka-launcher.exe')
  if not folder:
   root.destroy()
   return False
  if not (Path(folder)/'vodka-launcher.exe').is_file():
   messagebox.showerror('VODKA','Missing vodka-launcher.exe')
   root.destroy()
   return False
 root.destroy()
 game=Path(folder).resolve()
 if not scan:put(settings,str(game).encode())
 home=base/sha(str(game).casefold().encode())[:20]
 home.mkdir(exist_ok=True)
 state=home/'installed.json'
 if (home/'pending').exists():
  require(not scan,'Recovery pending. Run in normal mode.')
  recover()
 db=json.loads(state.read_text()) if state.exists() else {}
 baseline=json.loads((assets/'baseline.json').read_text())
 for k,entry in baseline.items():
  if k not in db and all(dest(f).is_file() and sha(dest(f).read_bytes())==h for f,h in entry['hash'].items()):
   db[k]=entry
 put(state,json.dumps(db,indent=2).encode())
 return True
scripts='dynamic_weather_cycle speed_trap auto_pitstop_hud photo_mode_director leonida_tour'.split()
# Local cache identifier, upstream repository, asset pattern, display name
mods={
'vise':('letilav0/VISE','VISE-Runner-Bundle-{}-windows-x64','VISE и 5 скриптов'),
'garage':('korpsicle/real-garages-vi','real-garages-vi-{}','Real Garages VI'),
'triggers':('kGierek/enhanced-triggers','EnhancedTriggers-{}','Enhanced Triggers'),
'hud':('bwcon/vice-hud-meters','HudMeters-{}','HUD Meters'),
'phone':('dazacode/phone-kit','dazacode.phone-kit-{}','Phone Kit'),
'quit':('0xAuro/NativeQuit','NativeQuit-v{}','NativeQuit'),
'keys':('FiveNine/truekeys','truekeys-{}-windows','TrueKeys'),
'ach':('Sumo1433/SumoNoir-Achievements','SumoNoir-Achievements-{}','Achievements'),
'dispatch':('HUKZSH/Dispatch-Life','DispatchLife-{}','Dispatch Life'),
'audio':('Gooreek/VI-DualSense-Audio','VI-DualSenseAudio-v{}','DualSense Audio')}
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(cond,msg):
 if not cond:raise ValueError(msg)
def version(s):
 require(re.fullmatch(r'\d+\.\d+\.\d+',s),'Неизвестная версия '+s)
 return tuple(map(int,s.split('.')))
def package(k,v,raw):
 z=zipfile.ZipFile(io.BytesIO(raw))
 require(sum(x.file_size for x in z.infolist())<350000000,'Размер архива')
 files={}
 def add(dst,src):
  require(all(re.fullmatch(r'[\w .+@-]+',p) and p.rstrip('. ')==p for p in dst.split('/')),'Путь '+dst)
  require(dst not in files and z.namelist().count(src)==1,'Структура '+src)
  files[dst]=z.read(src)
 if k=='vise':
  base='VISE-Runner-Bundle-'+v+'-windows-x64/'
  for f in ['vise-bundle.json','xinput1_4.dll','ViceHook.dll','vise_core.dll','profiles/1.0.2.1.json','profiles/natives.1.0.2.1.json']+['plugins/vise-'+x+'.asi' for x in ('luau','menu','mnk','textures','vfs')]:add(f,base+f)
  meta=json.loads(files['vise-bundle.json'])
  require(meta['version']==v and meta['target_build']=='1.0.2.1' and meta['abi']=='1.1','Изменился ABI или сборка VISE')
  for src in z.namelist():
   f=src.removeprefix(base)
   if f.startswith(('scripts/lib/','scripts/examples/')) and f.endswith(('.luau','.png')):add(f,src)
  for n in scripts:
   f='scripts/'+n+'.luau'
   data=files['scripts/examples/'+n+'.luau'].decode()
   if n=='leonida_tour':
    a='vise.input.just_pressed("APOSTROPHE")'
    require(data.count(a)==1,'Изменились клавиши тура')
    data=data.replace(a,'vise.input.is_down("ALT") and vise.input.just_pressed("Y")').replace("' (APOSTROPHE)",'Alt+Y').replace("' Warp","Alt+Y Warp").replace("Warp Current (')","Warp Current (Alt+Y)")
   if n=='speed_trap':
    a='vise.input.just_pressed("F10")'
    require(data.count(a)==1,'Изменились клавиши трекера')
    data=data.replace(a,'vise.input.is_down("ALT") and vise.input.just_pressed("D")').replace('F10','Alt+D')
   files[f]=data.encode()
 elif k=='garage':
  for f in z.namelist():
   if re.fullmatch(r'scripts/(lib/)?real_garages\w*\.luau|scripts/phone_kit/apps/sunshine/[\w.-]+\.(json|png|html|css|js)',f):add(f,f)
  require('scripts/real_garages.luau' in files and 'scripts/phone_kit/apps/sunshine/app.json' in files,'Структура Real Garages')
 elif k=='phone':
  for src in z.namelist():
   f=src.removeprefix('dazacode.phone-kit/')
   if f in ('plugins/phone-kit.asi','plugins/PhoneKit/phone-kit-host.exe','scripts/phone_kit_runtime.luau') or (f.startswith('scripts/phone_kit/sdk/') and f.endswith(('.css','.js'))):add(f,src)
  require(len(files)>=7 and 'plugins/phone-kit.asi' in files,'Структура Phone Kit')
 elif k=='dispatch':add('hid.dll','hid.dll')
 elif k=='keys':
  for ext,d in [('exe','plugins'),('dll','mods')]:add(d+'/truekeys.'+ext,'truekeys-'+v+'/truekeys.'+ext)
 elif k in ('triggers','hud','quit'):
  f={'triggers':'EnhancedTriggers.asi','hud':'HudMeters.asi','quit':'NativeQuit.asi'}[k]
  add('plugins/'+f,f)
 else:
  for f in (['mods/Achievements.dll'] if k=='ach' else ['mods/VI-DualSenseAudio.dll','plugins/VI-DualSenseOverlay.asi']):add(f,f)
 return files
def closed():
 procs=subprocess.check_output(['tasklist.exe','/FO','CSV','/NH'],creationflags=subprocess.CREATE_NO_WINDOW).lower()
 require(not any(b'"'+p+b'.exe"' in procs for p in (b'vodka',b'game_scarlett_master',b'phone-kit-host',b'truekeys')),'Закройте игру и её вспомогательные процессы')
def dest(f):
 p=game/f
 require(p.resolve().is_relative_to(game.resolve()) and not p.is_symlink(),'Перенаправление '+f)
 return p
def put(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 t=p.with_name(p.name+'.update-'+str(os.getpid()))
 try:
  with t.open('xb') as out:out.write(data)
  os.replace(t,p)
 finally:t.unlink(missing_ok=True)
def recover():
 marker=home/'pending'
 if not marker.exists():return
 closed()
 b=home/'backups'/marker.read_text()
 for f in json.loads((b/'files.json').read_text()):
  p=dest(f)
  if (b/f).exists():put(p,(b/f).read_bytes())
  else:p.unlink(missing_ok=True)
 if (b/'installed.json').exists():put(state,(b/'installed.json').read_bytes())
 else:state.unlink(missing_ok=True)
 marker.unlink()
def apply(batch):
 closed()
 old=json.loads(state.read_text()) if state.exists() else {}
 changes={}
 for k,(v,files) in batch.items():
  if k in old:
   for f,h in old[k]['hash'].items():
    require(dest(f).exists() and sha(dest(f).read_bytes())==h,'Внешнее изменение '+f)
  for f,data in files.items():
   p=dest(f)
   if p.exists() and p.read_bytes()==data:continue
   if k in old:require(not p.exists() or f in old[k]['hash'],'Новый конфликт '+f)
   changes[f]=data
  old[k]={'version':v,'hash':{f:sha(d) for f,d in files.items()}}
 b=home/'backups'/time.strftime('%Y%m%d-%H%M%S')
 b.mkdir(parents=True)
 for f in changes:
  if dest(f).exists():
   (b/f).parent.mkdir(parents=True,exist_ok=True)
   shutil.copy2(dest(f),b/f)
 if state.exists():shutil.copy2(state,b)
 (b/'files.json').write_text(json.dumps(list(changes)))
 marker=home/'pending'
 put(marker,b.name.encode())
 try:
  closed()
  for f,data in changes.items():put(dest(f),data)
  for f,data in changes.items():require(dest(f).read_bytes()==data,'Ошибка записи '+f)
  put(state,json.dumps(old,indent=2).encode())
  marker.unlink()
 except BaseException:
  recover()
  raise
 return len(changes)

def fetch(url,limit,timeout):
 with web.urlopen(web.Request(url,headers={'User-Agent':'VODKA-ModUpdater/1.0'}),timeout=timeout) as r:
  data=r.read(limit+1)
  require(len(data)<=limit and r.url.startswith('https://'),'Ошибка загрузки')
  return data
def release(k,current):
 repo,pattern,name=mods[k]
 base='https://github.com/'+repo+'/releases/'
 with web.urlopen(base+'latest',timeout=7) as r:
  require(r.url.startswith(base+'tag/'),'Неизвестный источник')
  tag=r.url.split('/')[-1]
 if k!='audio' or tag!='Release':
  v=tag.removeprefix('v')
  if version(v)<=version(current):return current,None
 html=fetch(base+'expanded_assets/'+tag,4000000,8).decode()
 if k=='audio' and tag=='Release':
  v=re.search(r'/VI-DualSenseAudio-v(\d+\.\d+\.\d+)\.zip"',html)[1]
  if version(v)<=version(current):return current,None
 name=pattern.format(v)+'.zip'
 path='download/'+tag+'/'+name
 block=html.split('/'+repo+'/releases/'+path+'"',1)[1].split('</li>',1)[0]
 digest=re.search(r'sha256:([a-f0-9]{64})',block)[1]
 data=fetch(base+path,140000000,35)
 require(sha(data)==digest,'SHA-256 не совпал')
 return v,package(k,v,data)
def log(s):
 with (home/'history.log').open('a',encoding='utf8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S ')+s+'\n')
events=queue.Queue()
# PortWatch is metadata only. It cannot change package destinations or update sources.
def pw_index(raw):
 items=json.loads(raw)['mods']
 require(isinstance(items,list) and 0<len(items)<50000,'PortWatch: ответ')
 repos={}
 names={}
 for m in items:
  if m.get('hidden') or m.get('forge','github')!='github':continue
  repo=m.get('repo','')
  if not re.fullmatch(r'[\w.-]+/[\w.-]+',repo,re.ASCII):continue
  key=repo.casefold()
  repos[key]=repo
  for label in [m.get('name',''),m.get('id',''),repo.split('/')[-1]]:
   token=re.sub('[^a-z0-9]','',label.casefold())
   if len(token)>=6:names.setdefault(token,set()).add(key)
 require(bool(repos),'Нет данных PortWatch')
 return repos,names
def pw_data():
 path=home/'portwatch.json'
 cache=None
 try:
  cache=pw_index(path.read_bytes())
  if 0<=time.time()-path.stat().st_mtime<21600:return *cache,'кэш'
 except Exception:pass
 try:
  data=fetch('https://portwatch-vi.xyz/data/mods.json',12000000,4)
  result=pw_index(data)
  put(path,data)
  return *result,'онлайн'
 except Exception as e:
  log('PortWatch: '+repr(e))
  if cache:return *cache,'офлайн, кэш'
  return {},{},'недоступен'
def detect():
 db=json.loads(state.read_text())
 repos,names,mode=pw_data()
 known=set()
 tokens=set()
 matches={}
 lines=[time.strftime('%d.%m.%Y %H:%M')+'    PortWatch — '+mode,'']
 count=0
 for k,(repo,_,name) in mods.items():
  if k not in db:
   matches[k]='—'
   continue
  hashes=db[k]['hash']
  known.update(p.casefold() for p in hashes)
  tokens.update(Path(p).stem.casefold() for p in hashes)
  bad=[]
  for f,h in hashes.items():
   try:
    p=dest(f)
    if not p.is_file() or sha(p.read_bytes())!=h:bad.append(f)
   except Exception:bad.append(f)
  if bad:
   matches[k]='Не совпало'
   lines.extend([name+' — проверьте файлы',*bad,''])
   continue
  count+=1
  source='PortWatch' if repo.casefold() in repos else 'GitHub'
  matches[k]=source
  lines.extend([name+'   '+db[k]['version']+'   ·   '+source,'https://github.com/'+repo,'SHA-256 совпал с локальной записью для файлов: '+str(len(hashes)),', '.join(f for f in hashes if f.endswith(('.asi','.dll')) or (f.count('/')==1 and f.endswith('.luau'))),''])
 extras=[]
 for folder in ('','mods','plugins','scripts'):
  base=game/folder
  if not base.is_dir() or not base.resolve().is_relative_to(game.resolve()):continue
  paths=list(base.iterdir())
  if folder:
   for sub in list(paths):
    if sub.is_dir() and not sub.is_symlink() and not sub.is_junction() and sub.name.casefold() not in ('examples','lib','phone_kit','stream','textures','locales','phonekit','truekeys-0.6.2','truekeys-data') and not sub.name.startswith('.'):
     paths.extend(sub.glob('*.asi'))
     paths.extend(sub.glob('*.luau'))
     paths.extend(sub.glob('*.dll'))
  for p in paths:
   rel=p.relative_to(game).as_posix()
   if rel.casefold() in known or p.suffix.lower() not in ('.asi','.luau','.lua','.dll','.js') or not p.is_file() or p.is_symlink():continue
   if not folder and p.name.casefold()=='sdl3.dll':continue
   if p.stem.casefold() in tokens and rel.casefold()=='mods/real_garages.luau':continue
   token=re.sub('[^a-z0-9]','',p.stem.casefold())
   candidates=names.get(token,set())
   links=set()
   try:
    with p.open('rb') as stream:buf=stream.read(1048576)
    for r in re.findall(rb'https://github\.com/([\w.-]+/[\w.-]+)',buf,re.I):
     key=r.decode('ascii').lower().removesuffix('.git')
     if key in repos:links.add(key)
   except OSError:pass
   if len(links)==1 and (not candidates or links & candidates):
    reason='ссылка в файле'
    candidates=links
   else:reason='имя файла'
   if len(candidates)==1:
    extras.append(rel+'  —  https://github.com/'+repos[next(iter(candidates))]+'  ('+reason+')')
   else:extras.append(rel+'  —  нет однозначного совпадения')
 if extras:lines.extend(['Дополнительные файлы. Совпадения предварительные, без автообновления.',*extras])
 put(home/'detected.txt',('\n'.join(lines)+'\n').encode('utf-8-sig'))
 log(f'Распознано: {count}, PortWatch: {list(matches.values()).count("PortWatch")} ({mode}), дополнительных файлов: {len(extras)}')
 events.put(('detect',(matches,count,len(extras))))
def safe_detect():
 try:detect()
 except Exception as e:
  log('Распознавание: '+repr(e))
  events.put(('detect',({},0,0)))


def check():
 try:
  recover()
  db=json.loads(state.read_text())
  batch={}
  with cf.ThreadPoolExecutor(11) as pool:
   pool.submit(safe_detect)
   for k in mods:
    if k not in db:events.put((k,'Нет совпадения'))
   jobs={pool.submit(release,k,db[k]['version']):k for k in mods if k in db}
   for job in cf.as_completed(jobs):
    k=jobs[job]
    try:
     v,files=job.result()
     for f,h in db[k]['hash'].items():
      require(dest(f).is_file() and sha(dest(f).read_bytes())==h,'Файл изменён или отключён: '+f)
     if files:
      batch[k]=(v,files)
      events.put((k,('Загружено ' if auto else 'Доступно ')+v))
     else:events.put((k,'Актуально'))
     log(k+' '+v)
    except Exception as e:
     log(k+' '+repr(e))
     events.put((k,'Проверка не удалась'))
  if batch and auto:
   apply(batch)
   safe_detect()
   for k,(v,_) in batch.items():
    log('Установлено '+k+' '+v)
    events.put((k,'Обновлено до '+v))
 except Exception as e:
  log(traceback.format_exc())
  events.put(('error',str(e)))
 finally:events.put(('end',None))
def launch():
 require(not (home/'pending').exists(),'Требуется восстановление файлов')
 os.startfile(str(game/'vodka-launcher.exe'),cwd=str(game))
def gui():
 import tkinter as tk
 from tkinter import messagebox
 from PIL import Image,ImageTk,ImageOps
 ctypes.windll.user32.SetProcessDPIAware()
 root=tk.Tk()
 root.withdraw()
 root.title('VODKA   /   Обновление модов')
 root.resizable(False,False)
 bg='#100e19'
 muted='#bab4cb'
 pink='#ff85ba'
 mint='#69efd1'
 white='#fff5f3'
 root.configure(bg=bg)
 scale=min(max(root.winfo_fpixels('1i')/96,1),(root.winfo_screenheight()-100)/654,(root.winfo_screenwidth()-44)/670)
 def u(x):return round(x*scale)
 def font(size,bold=False):return ('Segoe UI',-u(size),'bold' if bold else 'normal')
 W=660
 c=tk.Canvas(root,width=u(W),height=u(654),bg=bg,highlightthickness=0,bd=0)
 c.pack()
 def text(x,y,s,size=15,color=white,bold=False,anchor='w'):
  return c.create_text(u(x),u(y),text=s,font=font(size,bold),fill=color,anchor=anchor)
 def rect(x,y,w,h,color):return c.create_rectangle(u(x),u(y),u(x+w),u(y+h),width=0,fill=color)
 art=ImageTk.PhotoImage(ImageOps.fit(Image.open(assets/'miami.png'),(u(W),u(164)),centering=(.5,.58)))
 c.create_image(0,0,anchor='nw',image=art)
 c.create_text(u(26),u(64),anchor='w',text='VODKA',font=('Segoe UI Black',-u(58),'italic'),fill=white)
 text(31,113,'М О Д Ы   /   G T A   V I',14,pink,True)
 headline=text(30,196,'Проверка обновлений',21,white,True)
 count=text(630,196,'0 / 10',16,pink,True,'e')
 rect(30,222,600,4,'#35273f')
 bar=rect(30,222,0,4,pink)
 text(30,251,'Мод',14,muted)
 text(334,251,'Источник',14,muted)
 text(237,251,'Версия',14,muted)
 text(630,251,'Статус',14,muted,False,'e')
 db=json.loads(state.read_text())
 rows={}
 sources={}
 for i,(k,(_,_,name)) in enumerate(mods.items()):
  y=284+i*31
  rect(30,y-16,600,1,'#282332')
  text(30,y,name,15,white,True)
  sources[k]=text(334,y,'…',14,muted)
  text(237,y,db.get(k,{}).get('version','—'),15,'#d7d0e6')
  rows[k]=text(630,y,'Проверяю…',14,muted,False,'e')
 rect(0,588,W,66,'#1e192b')
 note=text(30,621,'Только проверка' if scan else 'VODKA запустится автоматически',14,'#ddd6e9')
 btn=tk.Button(root,text='Журнал обновлений',command=lambda:os.startfile(str(home/'history.log')),font=font(14,True),fg='#281126',bg=pink,activebackground='#ffb4cf',activeforeground='#281126',relief='flat',bd=0,cursor='hand2',highlightthickness=1,highlightcolor=white,highlightbackground='#1e192b')
 btn.bind('<Enter>',lambda e:btn.configure(bg='#ffacd2'))
 btn.bind('<Leave>',lambda e:btn.configure(bg=pink))
 btn.bind('<Return>',lambda e:btn.invoke())
 c.create_window(u(630),u(621),window=btn,anchor='e',width=u(178),height=u(36))
 report=tk.Button(root,text='Файлы',command=lambda:os.startfile(str(home/'detected.txt')),font=font(14,True),fg=white,bg='#39314c',activebackground='#54456a',activeforeground=white,relief='flat',bd=0,cursor='hand2',highlightthickness=1,highlightcolor=white,highlightbackground='#1e192b',state='disabled')
 report.bind('<Return>',lambda e:report.invoke())
 report.bind('<Enter>',lambda e:report.configure(bg='#514366'))
 report.bind('<Leave>',lambda e:report.configure(bg='#39314c'))
 c.create_window(u(440),u(621),window=report,anchor='e',width=u(144),height=u(36))
 root.protocol('WM_DELETE_WINDOW',root.iconify if not scan else root.destroy)
 root.geometry('+%d+%d'%((root.winfo_screenwidth()-u(W))//2,max(32,(root.winfo_screenheight()-u(654))//2-8)))
 root.update_idletasks()
 try:
  hwnd=ctypes.windll.user32.GetParent(root.winfo_id())
  ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,20,ctypes.byref(ctypes.c_int(1)),4)
 except Exception:pass
 root.deiconify()
 seen=set()
 errors=[]
 updated=[]
 def finish():
  if not scan:
   try:launch()
   except Exception as e:messagebox.showerror('VODKA',str(e))
  root.destroy()
 def poll():
  while not events.empty():
   k,s=events.get()
   if k=='detect':
    found,total,extra=s
    for key,item in sources.items():
     val=found.get(key,'—')
     c.itemconfigure(item,text=val,fill=('#ffbd83' if val=='Не совпало' else muted))
    if found:
     report.configure(text='Файлы модов' if not extra else f'Файлы (+{extra})',state='normal')
    continue
   if k=='end':
    title='Обновлено модов: '+str(len(updated)) if updated else 'Проверка завершена'
    if errors:title='Проверка с пропусками'
    c.itemconfigure(headline,text=title)
    c.itemconfigure(bar,fill='#ffbd83' if errors else mint)
    if errors:c.itemconfigure(note,text='Подробности в журнале',fill='#ffbd83')
    else:c.itemconfigure(note,text='Запускаю VODKA…' if not scan else 'Проверка без запуска игры')
    if scan:
     root.update()
     root.protocol('WM_DELETE_WINDOW',root.destroy)
     return
    root.after(3500 if errors or updated else 1300,finish)
    return
   if k=='error':
    errors.append(s)
    for row in rows.values():
     if c.itemcget(row,'text').startswith('Загружено'):c.itemconfigure(row,text='Пропущено',fill='#ffbd83')
    continue
   if s.startswith('Обновлено'):updated.append(k)
   failed=s.startswith('Проверка')
   if failed:errors.append(k)
   c.itemconfigure(rows[k],text=s,fill='#ffbd83' if failed else mint)
   seen.add(k)
   c.itemconfigure(count,text=f'{len(seen)} / {len(mods)}')
   c.coords(bar,u(30),u(222),u(30+600*len(seen)/len(mods)),u(226))
  root.after(80,poll)
 log('Проверка')
 threading.Thread(target=check,daemon=True).start()
 root.after(80,poll)
 root.mainloop()

if __name__=='__main__':
 mutex=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\KelltomalVodkaModUpdater')
 if ctypes.windll.kernel32.GetLastError()!=183:
  try:
   if setup():
    if '--report' in sys.argv and scan:detect()
    else:gui()
  except Exception as exc:
   log(traceback.format_exc())
   if '--report' not in sys.argv:
    from tkinter import messagebox
    messagebox.showerror('VODKA Mod Updater',str(exc))
   sys.exit(1)
