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
  if k not in db and all(f in prefs() or fingerprint(f)==h for f,h in entry['hash'].items()) and any(f not in prefs() and fingerprint(f)==h for f,h in entry['hash'].items()):
   db[k]=entry
 put(state,json.dumps(db,indent=2).encode())
 return True
scripts='dynamic_weather_cycle speed_trap auto_pitstop_hud photo_mode_director leonida_tour'.split()
# Local cache identifier, upstream repository, asset pattern, display name
mods={
'vise':('letilav0/VISE','VISE-Runner-Bundle-{}-windows-x64','VISE + 5 scripts'),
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
 require(re.fullmatch(r'\d+\.\d+\.\d+',s),'Unknown version '+s)
 return tuple(map(int,s.split('.')))
def package(k,v,raw):
 z=zipfile.ZipFile(io.BytesIO(raw))
 require(sum(x.file_size for x in z.infolist())<350000000,'Archive size')
 files={}
 def add(dst,src):
  require(all(re.fullmatch(r'[\w .+@-]+',p) and p.rstrip('. ')==p for p in dst.split('/')),'Path '+dst)
  require(dst not in files and z.namelist().count(src)==1,'Layout '+src)
  files[dst]=z.read(src)
 if k=='vise':
  base='VISE-Runner-Bundle-'+v+'-windows-x64/'
  for f in ['vise-bundle.json','xinput1_4.dll','ViceHook.dll','vise_core.dll','profiles/1.0.2.1.json','profiles/natives.1.0.2.1.json']+['plugins/vise-'+x+'.asi' for x in ('luau','menu','mnk','textures','vfs')]:add(f,base+f)
  meta=json.loads(files['vise-bundle.json'])
  require(meta['version']==v and meta['target_build']=='1.0.2.1' and meta['abi']=='1.1','Unsupported VISE build or ABI')
  for src in z.namelist():
   f=src.removeprefix(base)
   if f.startswith(('scripts/lib/','scripts/examples/')) and f.endswith(('.luau','.png')):add(f,src)
  for n in scripts:
   f='scripts/'+n+'.luau'
   data=files['scripts/examples/'+n+'.luau'].decode()
   if n=='leonida_tour':
    a='vise.input.just_pressed("APOSTROPHE")'
    require(data.count(a)==1,'Tour key mapping changed')
    data=data.replace(a,'vise.input.is_down("ALT") and vise.input.just_pressed("Y")').replace("' (APOSTROPHE)",'Alt+Y').replace("' Warp","Alt+Y Warp").replace("Warp Current (')","Warp Current (Alt+Y)")
   if n=='speed_trap':
    a='vise.input.just_pressed("F10")'
    require(data.count(a)==1,'Tracker key mapping changed')
    data=data.replace(a,'vise.input.is_down("ALT") and vise.input.just_pressed("D")').replace('F10','Alt+D')
   files[f]=data.encode()
 elif k=='garage':
  for f in z.namelist():
   if re.fullmatch(r'scripts/(lib/)?real_garages\w*\.luau|scripts/phone_kit/apps/sunshine/[\w.-]+\.(json|png|html|css|js)',f):add(f,f)
  require('scripts/real_garages.luau' in files and 'scripts/phone_kit/apps/sunshine/app.json' in files,'Layout Real Garages')
 elif k=='phone':
  for src in z.namelist():
   f=src.removeprefix('dazacode.phone-kit/')
   if f in ('plugins/phone-kit.asi','plugins/PhoneKit/phone-kit-host.exe','scripts/phone_kit_runtime.luau') or (f.startswith('scripts/phone_kit/sdk/') and f.endswith(('.css','.js'))):add(f,src)
  require(len(files)>=7 and 'plugins/phone-kit.asi' in files,'Layout Phone Kit')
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
 require(not any(b'"'+p+b'.exe"' in procs for p in (b'vodka',b'game_scarlett_master',b'phone-kit-host',b'truekeys')),'Close the game and helper processes first')
def dest(f):
 p=game/f
 require(p.resolve().is_relative_to(game.resolve()) and not p.is_symlink(),'Redirected path '+f)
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
 protected=prefs()
 for k,(v,files) in batch.items():
  require(k not in protected,'Local package')
  for f in files:
   require(f not in protected or f in old[k]['hash'],'Protected file '+f)
  if k in old:
   for f,h in old[k]['hash'].items():
    if f in protected:continue
    require(dest(f).exists() and sha(dest(f).read_bytes())==h,'External change '+f)
  for f,data in files.items():
   if f in protected:continue
   p=dest(f)
   if p.exists() and p.read_bytes()==data:continue
   if k in old:require(not p.exists() or f in old[k]['hash'],'New conflict '+f)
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
  for f,data in changes.items():require(dest(f).read_bytes()==data,'Write error '+f)
  put(state,json.dumps(old,indent=2).encode())
  marker.unlink()
 except BaseException:
  recover()
  raise
 return len(changes)

def fetch(url,limit,timeout):
 with web.urlopen(web.Request(url,headers={'User-Agent':'VODKA-ModUpdater/1.0'}),timeout=timeout) as r:
  data=r.read(limit+1)
  require(len(data)<=limit and r.url.startswith('https://'),'Download failed')
  return data
def release(k,current):
 repo,pattern,name=mods[k]
 base='https://github.com/'+repo+'/releases/'
 with web.urlopen(base+'latest',timeout=7) as r:
  require(r.url.startswith(base+'tag/'),'Unexpected source')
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
 require(sha(data)==digest,'SHA-256 mismatch')
 return v,package(k,v,data)
def log(s):
 with (home/'history.log').open('a',encoding='utf8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S ')+s+'\n')
events=queue.Queue()
# PortWatch is metadata only. It cannot change package destinations or update sources.
def pw_index(raw):
 items=json.loads(raw)['mods']
 require(isinstance(items,list) and 0<len(items)<50000,'PortWatch: response')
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
 require(bool(repos),'No data for PortWatch')
 return repos,names
def pw_data():
 path=home/'portwatch.json'
 cache=None
 try:
  cache=pw_index(path.read_bytes())
  if 0<=time.time()-path.stat().st_mtime<21600:return *cache,'cache'
 except Exception:pass
 try:
  data=fetch('https://portwatch-vi.xyz/data/mods.json',12000000,4)
  result=pw_index(data)
  put(path,data)
  return *result,'online'
 except Exception as e:
  log('PortWatch: '+repr(e))
  if cache:return *cache,'offline cache'
  return {},{},'unavailable'
def prefs():
 p=home/'sources.json'
 return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
def save_pref(key,value):
 db=prefs()
 if value:db[key]=value
 else:db.pop(key,None)
 put(home/'sources.json',json.dumps(db,indent=2).encode())
def repo_name(url):
 m=re.fullmatch(r'(?:https://github\.com/)?([A-Za-z0-9][\w-]{0,38}/[A-Za-z0-9_.-]{1,100})/?',url.strip(),re.ASCII|re.I)
 require(m and m[1].split('/')[1] not in ('.','..'),'Enter a public https://github.com/owner/repository URL.')
 result=m[1].removesuffix('.git')
 require(result.split('/')[1] not in ('','.','..'),'Invalid repository')
 return result
def fingerprint(f):
 try:
  p=dest(f)
  if not p.exists():return 'missing'
  if not p.is_file():return 'unreadable'
  return sha(p.read_bytes())
 except (OSError,ValueError):return 'unreadable'
def status(f,h):
 now=fingerprint(f)
 if now==h:return ''
 if now=='missing':
  if any((game/(f+x)).exists() for x in ('.off','.disabled')):return 'Disabled'
  return 'Missing'
 return 'Unreadable' if now=='unreadable' else 'Modified'
def is_local(key):
 return prefs().get(key,{}).get('mode') in ('local','disabled')
def scan_items():
 db=json.loads(state.read_text())
 cfg=prefs()
 baseline=json.loads((assets/'baseline.json').read_text())
 result={}
 for k in mods:
  entry=db.get(k,baseline[k])
  hashes=entry['hash']
  if k not in db and not any((game/f).is_file() for f in hashes if f.endswith(('.dll','.asi','real_garages.luau'))):continue
  if k not in db and not any(fingerprint(f)==h for f,h in hashes.items() if f.endswith(('.dll','.asi','real_garages.luau'))):
   if k=='dispatch' or not any((game/f).is_file() for f in hashes if f.endswith(('.asi','real_garages.luau','vise_core.dll','truekeys.dll','Achievements.dll'))):continue
   result[k]=('Local development' if k in cfg else 'Unknown version',{f:'Unverified' for f in hashes if (game/f).exists()},entry)
   continue
  bad={f:err for f,h in hashes.items() if f not in cfg and (err:=status(f,h))}
  result[k]=('Local development' if k in cfg else ('Review' if bad else 'Verified'),bad,entry)
 return result
def extras():
 known={f.casefold() for _,_,entry in scan_items().values() for f in entry['hash']}
 paths=set()
 for folder in ('','mods','plugins','scripts'):
  basepath=game/folder
  if not basepath.is_dir() or not basepath.resolve().is_relative_to(game.resolve()):continue
  for p in basepath.iterdir():
   if p.is_symlink() or p.is_junction():continue
   if p.is_dir() and folder and not p.name.startswith('.') and p.name.casefold() not in ('examples','lib','phone_kit','stream','textures','locales','phonekit','truekeys-0.6.2','truekeys-data'):
    children=p.iterdir()
   else:children=[p]
   for item in children:
    if not item.is_file() or item.is_symlink() or item.suffix.lower() not in ('.asi','.luau','.lua','.dll','.js'):continue
    f=item.relative_to(game).as_posix()
    if f.casefold() in known or f.casefold() in ('sdl3.dll','mods/real_garages.luau'):continue
    paths.add(f)
 return sorted(paths|{f for f in prefs() if f not in mods and f.casefold() not in known})
def fixed_package(k,v):
 repo,pattern,_=mods[k]
 version(v)
 name=pattern.format(v)+'.zip'
 for tag in (['Release'] if k=='audio' else ['v'+v,v]):
  try:
   root='https://github.com/'+repo+'/releases/'
   html=fetch(root+'expanded_assets/'+tag,4000000,10).decode()
   path='download/'+tag+'/'+name
   block=html.split('/'+repo+'/releases/'+path+'"',1)[1].split('</li>',1)[0]
   digest=re.search(r'sha256:([a-f0-9]{64})',block)[1]
   raw=fetch(root+path,140000000,40)
   require(sha(raw)==digest,'Archive checksum mismatch')
   return package(k,v,raw)
  except (IndexError,web.HTTPError):continue
 raise ValueError('Exact release not found. Files left untouched.')
def linked_asset(f,repo):
 repo=repo_name(repo)
 url='https://github.com/'+repo+'/releases/'
 with web.urlopen(url+'latest',timeout=9) as r:
  require(r.url.lower().startswith(url.lower()+'tag/'),'Unexpected repository redirect')
  tag=r.url.split('/')[-1]
 require(re.fullmatch(r'[\w.+-]+',tag,re.ASCII),'Unsupported release tag')
 page=fetch(url+'expanded_assets/'+tag,4000000,10).decode()
 prefix='/'+repo+'/releases/download/'+tag+'/'
 items=re.findall(re.escape(prefix)+r'([\w.+-]+)"[^<]*.*?sha256:([0-9a-f]{64})',page,re.I|re.S)
 exact=[a for a in items if a[0].casefold()==Path(f).name.casefold()]
 choices=exact or [a for a in items if a[0].lower().endswith('.zip') and not any(x in a[0].lower() for x in ('source','symbols','debug'))]
 require(len(choices)==1,'No unique matching release asset. Use a same-name file or a single ZIP.')
 name,digest=choices[0]
 raw=fetch(url+'download/'+tag+'/'+name,80000000,35)
 require(sha(raw)==digest,'Release checksum mismatch')
 if not exact:
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   hits=[m for m in z.infolist() if Path(m.filename).name.casefold()==Path(f).name.casefold() and not m.is_dir()]
   require(len(hits)==1 and hits[0].file_size<=50000000,'The ZIP must contain exactly one matching filename.')
   raw=z.read(hits[0])
 require(raw,'Empty asset')
 return tag,raw
def replace_files(changes,original,entry=None):
 closed()
 require(not (home/'pending').exists(),'Recovery pending')
 require(changes and all(fingerprint(f)==original[f] and original[f]!='unreadable' for f in changes),'Files changed during review. Scan again.')
 b=home/'backups'/(time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(4).hex())
 b.mkdir(parents=True)
 for f in changes:
  if dest(f).exists():
   (b/f).parent.mkdir(parents=True,exist_ok=True)
   shutil.copy2(dest(f),b/f)
   require(sha((b/f).read_bytes())==original[f],'Backup mismatch')
 shutil.copy2(state,b)
 (b/'files.json').write_text(json.dumps(list(changes)))
 closed()
 require(all(fingerprint(f)==original[f] for f in changes),'Files changed. Scan again.')
 marker=home/'pending'
 put(marker,b.name.encode())
 try:
  for f,data in changes.items():
   put(dest(f),data)
   require(fingerprint(f)==sha(data),'Write failed: '+f)
  if entry:
   db=json.loads(state.read_text())
   db[entry[0]]=entry[1]
   put(state,json.dumps(db,indent=2).encode())
  marker.unlink()
 except BaseException:
  recover()
  raise
 log('Restored: '+', '.join(changes)+' | Backup '+b.name)
 return b
def repair(k,selected,original):
 require(not is_local(k),'Switch this package to GitHub updates first.')
 kind,bad,entry=scan_items()[k]
 require(kind=='Review' and selected and all(bad.get(f) in ('Modified','Missing') for f in selected),'Selection changed or disabled. Scan again.')
 closed()
 files=fixed_package(k,entry['version'])
 require(all(f in files and sha(files[f])==entry['hash'][f] for f in selected),'Exact files unavailable. Custom files cannot be restored from this release.')
 return replace_files({f:files[f] for f in selected},original,(k,entry))
def detect():
 repos,names,mode=pw_data()
 current=scan_items()
 cfg=prefs()
 lines=[time.strftime('%Y-%m-%d %H:%M')+'    PortWatch — '+mode,'']
 matches={}
 count=0
 for k,(kind,bad,entry) in current.items():
  repo=mods[k][0]
  source='PortWatch' if repo.lower() in repos else 'GitHub'
  if kind=='Local development':source='Local'
  elif kind=='Unknown version':source='Unverified'
  elif kind=='Verified':count+=1
  matches[k]=source
  lines.extend([mods[k][2]+' — '+kind,'https://github.com/'+repo])
  for f,want in entry['hash'].items():
   if f in cfg:lines.append('Excluded: '+f)
   elif f in bad:lines.extend([bad[f]+': '+f,'Expected SHA-256: '+want,'Found: '+fingerprint(f)])
  lines.append('')
 others=extras()
 for f in others:
  pref=cfg.get(f,{})
  if pref:lines.append(f+' — '+pref.get('repo',pref['mode']));continue
  token=re.sub('[^a-z0-9]','',Path(f).stem.casefold())
  candidates=names.get(token,set())
  try:
   with dest(f).open('rb') as stream:buf=stream.read(1048576)
   links={r.decode('ascii').lower().removesuffix('.git') for r in re.findall(rb'https://github\.com/([\w.-]+/[\w.-]+)',buf,re.I)}&set(repos)
   if len(links)==1 and (not candidates or links&candidates):candidates=links
  except Exception:pass
  lines.append(f+' — '+('Possible match: https://github.com/'+repos[next(iter(candidates))] if len(candidates)==1 else 'Unlinked'))
 put(home/'detected.txt',('\n'.join(lines)+'\n').encode('utf-8-sig'))
 log(f'Verified: {count} | PortWatch: {mode} | Additional files: {len(others)}')
 events.put(('detect',(matches,count,len(others))))
def safe_detect():
 try:detect()
 except Exception:log(traceback.format_exc())
linked={}
def linked_check(f,cfg):
 try:
  if fingerprint(f)=='unreadable':return
  tag,raw=linked_asset(f,cfg['repo'])
  if sha(raw)!=fingerprint(f):linked[f]=tag
 except Exception as e:log(f+' — '+str(e))
def check():
 try:
  recover()
  db=json.loads(state.read_text())
  batch={}
  current=scan_items()
  with cf.ThreadPoolExecutor(11) as pool:
   pool.submit(safe_detect)
   for f,cfg in prefs().items():
    if f not in mods and cfg['mode']=='github':pool.submit(linked_check,f,cfg)
   jobs={}
   for k in mods:
    if k not in current:events.put((k,'Not detected'));continue
    kind,bad,entry=current[k]
    if kind!='Verified' or k not in db:
     events.put((k,kind));continue
    jobs[pool.submit(release,k,entry['version'])]=k
   for job in cf.as_completed(jobs):
    k=jobs[job]
    try:
     v,files=job.result()
     if files:
      batch[k]=(v,files)
      events.put((k,('Downloaded ' if auto else 'Available ')+v))
     else:events.put((k,'Up to date'))
     log(k+' '+v)
    except Exception as e:
     log(k+' '+repr(e))
     events.put((k,'Check failed'))
  if batch and auto:
   apply(batch)
   safe_detect()
   for k,(v,_) in batch.items():events.put((k,'Updated to '+v))
 except Exception as e:
  log(traceback.format_exc())
  events.put(('error',str(e)))
 finally:events.put(('end',None))


def manage(root,refresh):
 import tkinter as tk
 from tkinter import messagebox,simpledialog
 w=tk.Toplevel(root)
 w.title('VODKA • Mod files')
 bg='#14111e';fg='#fff6fd';pink='#ff91bf';pale='#cbc3db'
 w.configure(bg=bg,padx=18,pady=14)
 w.transient(root)
 w.grab_set()
 w.resizable(True,True)
 def label(txt,size=10,color=fg):
  x=tk.Label(w,text=txt,bg=bg,fg=color,font=('Segoe UI',size),justify='left',anchor='w')
  x.pack(fill='x',pady=3)
  return x
 label('Mod files and update sources',15)
 label('Choose a package or file. Local development keeps your changes out of updates.',10,pale)
 def listing(height):
  row=tk.Frame(w,bg=bg)
  row.pack(fill='both',expand=True,pady=5)
  bar=tk.Scrollbar(row)
  box=tk.Listbox(row,width=78,height=height,bg='#211c30',fg=fg,font=('Segoe UI',10),highlightthickness=0,bd=0,selectbackground='#754261',selectforeground='white',activestyle='none',exportselection=False,yscrollcommand=bar.set)
  bar.configure(command=box.yview)
  bar.pack(side='right',fill='y');box.pack(fill='both',expand=True)
  return box
 items=listing(6)
 info=label('',10,pink)
 info.configure(wraplength=615)
 detail=listing(5)
 detail.configure(selectmode='extended')
 tip=label('',10,pale);tip.configure(wraplength=610)
 actions=tk.Frame(w,bg=bg);actions.pack(fill='x',pady=8)
 keys=[];paths=[];current={};cfg={}
 def key():return keys[items.curselection()[0]] if items.curselection() else None
 def button(txt,fn,accent=False):
  b=tk.Button(actions,text=txt,command=fn,relief='flat',font=('Segoe UI',10,'bold'),padx=9,pady=6,bg=pink if accent else '#403551',fg=bg if accent else fg,activebackground='#ffd3e6',cursor='hand2')
  b.pack(side='left',padx=3)
  return b
 def show(*_):
  k=key()
  if not k:return
  detail.delete(0,'end');paths.clear()
  local=is_local(k)
  builtin=k in mods
  if builtin:
   kind,bad,entry=current[k]
   info.configure(text=mods[k][2]+'   /   '+('Local development' if local else 'github.com/'+mods[k][0]))
   for f,why in bad.items():
    detail.insert('end',why+'    '+f);paths.append(f)
   for f in entry['hash']:
    if f in cfg:detail.insert('end','Excluded    '+f);paths.append(f)
   if not paths:detail.insert('end','No verified baseline for this version.' if kind=='Unknown version' else 'No file differences detected.')
   fix.configure(text='Repair selected',state='disabled' if local or not any(x in ('Missing','Modified') for x in bad.values()) else 'normal')
   omit.configure(state='normal' if paths and not local else 'disabled')
   tip.configure(text='Select missing or modified files to restore. Exclude intentional changes, or select an excluded file to include it again.')
   if kind=='Unknown version':tip.configure(text='File versions could not be verified. Compare with the official release or mark this package as local. No automatic repair.')
  else:
   pref=cfg.get(k,{})
   info.configure(text=k)
   detail.insert('end',('Local development' if local else pref.get('repo','No repository linked')))
   if k in linked:detail.insert('end','Different release available: '+linked[k])
   fix.configure(text='Check release',state='normal' if pref.get('repo') and not local else 'disabled')
   omit.configure(state='disabled')
   tip.configure(text='Use a public GitHub release with the same filename or a single ZIP. You approve each replacement.')
  localbtn.configure(state='disabled' if local else 'normal')
  remote.configure(state='disabled' if builtin and not local else 'normal')
 def reload_list(chosen=None):
  current.clear();current.update(scan_items());cfg.clear();cfg.update(prefs())
  items.delete(0,'end');keys.clear()
  names=sorted(current,key=lambda k:current[k][0]!='Review')+extras()
  for k in names:
   if k in mods:name=mods[k][2];kind=current[k][0]
   else:name=k;kind='Local development' if is_local(k) else ('Update available' if k in linked else 'GitHub' if k in cfg else 'Unlinked')
   keys.append(k);items.insert('end',name+'    /    '+kind)
  if keys:
   pos=keys.index(chosen) if chosen in keys else 0
   items.selection_set(pos);items.see(pos);show()
  else:info.configure(text='No mod files found.')
 def choose_local():
  k=key()
  if k:
   save_pref(k,dict(cfg.get(k,{}),mode='local'));linked.pop(k,None);reload_list(k)
 def github():
  k=key()
  if not k:return
  if k in mods:
   if messagebox.askyesno('GitHub updates','Resume checks from github.com/'+mods[k][0]+'?\nChanged files will still require review.',parent=w):
    save_pref(k,None);reload_list(k)
   return
  old=cfg.get(k,{}).get('repo','')
  url=simpledialog.askstring('GitHub updates','Public repository URL for '+k,initialvalue='https://github.com/'+old,parent=w)
  if not url:return
  try:
   repo=repo_name(url)
   save_pref(k,{'mode':'github','repo':repo})
   linked.pop(k,None);reload_list(k)
   tip.configure(text='Saved. Click Check release to compare now. Future checks run at startup.')
  except Exception as e:messagebox.showerror('GitHub',str(e),parent=w)
 def toggle():
  k=key()
  if k not in mods:return
  selected=[paths[i] for i in detail.curselection() if i<len(paths)]
  if not selected:tip.configure(text='Select one or more files first.');return
  for f in selected:save_pref(f,None if f in cfg else {'mode':'disabled' if not dest(f).exists() else 'local'})
  reload_list(k)
 def action():
  k=key()
  if not k or is_local(k):return
  try:
   if k in mods:
    fs=[paths[i] for i in detail.curselection() if i<len(paths)]
    if not fs:tip.configure(text='Select one or more missing or modified files first.');return
    if not all(current[k][1].get(f) in ('Missing','Modified') for f in fs):raise ValueError('Only missing or modified files can be restored.')
    original={f:fingerprint(f) for f in fs}
    question='Restore from '+mods[k][0]+' '+current[k][2]['version']+'?\n\n'+'\n'.join(fs[:8])+('\n…' if len(fs)>8 else '')+'\n\nFiles selected: '+str(len(fs))+'. Modified files will be backed up.'
    if not messagebox.askyesno('Confirm repair',question,parent=w,default='no'):return
    def job():return repair(k,fs,original)
   else:
    repo=cfg[k]['repo'];original={k:fingerprint(k)}
    def job():return linked_asset(k,repo)
   q=queue.Queue()
   def run():
    try:q.put(job())
    except Exception as e:q.put(e)
   def wait():
    if q.empty():w.after(120,wait);return
    for b in actions.winfo_children():b.configure(state='normal')
    items.configure(state='normal');w.protocol('WM_DELETE_WINDOW',leave)
    res=q.get()
    try:
     if isinstance(res,Exception):raise res
     if k not in mods:
      tag,data=res
      if sha(data)==original[k]:
       linked.pop(k,None);reload_list(k);tip.configure(text='Matches '+repo+' '+tag);return
      if not messagebox.askyesno('Confirm replacement','Replace '+k+' from github.com/'+repo+' ('+tag+')?\n\nThis will run third-party code on the next game launch. Your file will be backed up.\n\nSHA-256: '+sha(data),parent=w,default='no'):reload_list(k);return
      require(prefs().get(k)=={'mode':'github','repo':repo},'Source changed.')
      res=replace_files({k:data},original);linked.pop(k,None)
     reload_list(k);tip.configure(text='Done. Backup: '+str(res))
    except Exception as e:
     log(str(e));reload_list(k);messagebox.showerror('Files unchanged or recovery required',str(e),parent=w)
   for b in actions.winfo_children():b.configure(state='disabled')
   items.configure(state='disabled');w.protocol('WM_DELETE_WINDOW',lambda:None)
   tip.configure(text='Checking release files…')
   threading.Thread(target=run,daemon=True).start();w.after(120,wait)
  except Exception as e:messagebox.showerror('Review files',str(e),parent=w)
 def leave():
  w.destroy();refresh()
 localbtn=button('Local development',choose_local)
 remote=button('GitHub updates',github)
 omit=button('Exclude / include',toggle)
 fix=button('Repair selected',action,True)
 button('Done',leave)
 tk.Button(w,text='Open file report',command=lambda:os.startfile(str(home/'detected.txt')),bg=bg,fg=pale,relief='flat',cursor='hand2').pack(anchor='w')
 items.bind('<<ListboxSelect>>',show)
 w.protocol('WM_DELETE_WINDOW',leave)
 reload_list()
 w.update_idletasks()
 w.geometry('+%d+%d'%(max(0,(w.winfo_screenwidth()-w.winfo_width())//2),max(0,(w.winfo_screenheight()-w.winfo_height())//2)))
 w.focus_force()

def launch():
 require(not (home/'pending').exists(),'Recovery required')
 os.startfile(str(game/'vodka-launcher.exe'),cwd=str(game))
def gui():
 import tkinter as tk
 from tkinter import messagebox
 from PIL import Image,ImageTk,ImageOps
 ctypes.windll.user32.SetProcessDPIAware()
 root=tk.Tk()
 root.withdraw()
 root.title('VODKA   /   Mod updates')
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
 text(31,113,'M O D S   /   G T A   V I',14,pink,True)
 headline=text(30,196,'Checking for updates',21,white,True)
 count=text(630,196,'0 / 10',16,pink,True,'e')
 rect(30,222,600,4,'#35273f')
 bar=rect(30,222,0,4,pink)
 text(30,251,'Mod',14,muted)
 text(334,251,'Source',14,muted)
 text(237,251,'Version',14,muted)
 text(630,251,'Status',14,muted,False,'e')
 db=json.loads(state.read_text())
 rows={}
 sources={}
 for i,(k,(_,_,name)) in enumerate(mods.items()):
  y=284+i*31
  rect(30,y-16,600,1,'#282332')
  text(30,y,name,15,white,True)
  sources[k]=text(334,y,'…',14,muted)
  text(237,y,db.get(k,{}).get('version','—'),15,'#d7d0e6')
  rows[k]=text(630,y,'Checking…',14,muted,False,'e')
 rect(0,588,W,66,'#1e192b')
 note=text(30,621,'Check only' if scan else 'VODKA will start automatically',14,'#ddd6e9')
 btn=tk.Button(root,text='Update history',command=lambda:os.startfile(str(home/'history.log')),font=font(14,True),fg='#281126',bg=pink,activebackground='#ffb4cf',activeforeground='#281126',relief='flat',bd=0,cursor='hand2',highlightthickness=1,highlightcolor=white,highlightbackground='#1e192b')
 btn.bind('<Enter>',lambda e:btn.configure(bg='#ffacd2'))
 btn.bind('<Leave>',lambda e:btn.configure(bg=pink))
 btn.bind('<Return>',lambda e:btn.invoke())
 c.create_window(u(630),u(621),window=btn,anchor='e',width=u(178),height=u(36))
 report=tk.Button(root,text='Mod files',command=lambda:open_review(),font=font(14,True),fg=white,bg='#39314c',activebackground='#54456a',activeforeground=white,relief='flat',bd=0,cursor='hand2',highlightthickness=1,highlightcolor=white,highlightbackground='#1e192b',state='disabled')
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
 timer=None
 proceed=tk.Button(root,text='Close' if scan else 'Launch VODKA',command=finish,font=font(14,True),bg=mint,fg=bg,relief='flat',cursor='hand2')
 def hold():
  nonlocal timer
  if timer is not None:root.after_cancel(timer);timer=None
  c.itemconfigure(note,text='')
  if not proceed.winfo_manager():c.create_window(u(30),u(621),window=proceed,anchor='w',width=u(168),height=u(36))
 def refresh():
  current=scan_items()
  for k,(kind,bad,entry) in current.items():
   if bad and kind!='Local development':kind=str(len(bad))+' differences'
   c.itemconfigure(rows[k],text=kind,fill=mint if kind=='Verified' else '#ffbd83')
   if kind=='Local development':c.itemconfigure(sources[k],text='Local')
   elif c.itemcget(sources[k],'text')=='Local':c.itemconfigure(sources[k],text='GitHub')
  c.itemconfigure(headline,text='Review mod files' if any(a[0]=='Review' for a in current.values()) else 'Mod files reviewed')
  threading.Thread(target=safe_detect,daemon=True).start()
 def open_review():
  hold()
  manage(root,refresh)
 def poll():
  nonlocal timer
  while not events.empty():
   k,s=events.get()
   if k=='detect':
    found,total,extra=s
    for key,item in sources.items():
     val=found.get(key,'—')
     c.itemconfigure(item,text=val,fill=('#ffbd83' if val=='Mismatch' else muted))
    report.configure(text='Mod files')
    continue
   if k=='end':
    title='Updated packages: '+str(len(updated)) if updated else 'Update check complete'
    if errors:title='Some checks failed'
    c.itemconfigure(headline,text=title)
    c.itemconfigure(bar,fill='#ffbd83' if errors else mint)
    if errors:c.itemconfigure(note,text='See update history',fill='#ffbd83')
    else:c.itemconfigure(note,text='Launching VODKA…' if not scan else 'Check only • Game not launched')
    report.configure(state='normal')
    issues=[k for k in rows if c.itemcget(rows[k],'text') in ('Review','Unknown version')]
    if issues or linked:
     c.itemconfigure(headline,text='Review mod files')
     c.itemconfigure(bar,fill='#ffbd83')
     root.protocol('WM_DELETE_WINDOW',root.destroy)
     open_review()
     return
    if scan:
     root.update()
     root.protocol('WM_DELETE_WINDOW',root.destroy)
     return
    timer=root.after(4500 if errors or updated else 2800,finish)
    return
   if k=='error':
    errors.append(s)
    for row in rows.values():
     if c.itemcget(row,'text').startswith('Downloaded'):c.itemconfigure(row,text='Skipped',fill='#ffbd83')
    continue
   if s.startswith('Updated'):updated.append(k)
   failed=s in ('Check failed','Review','Unknown version')
   if failed:errors.append(k)
   c.itemconfigure(rows[k],text=s,fill='#ffbd83' if failed else (muted if s=='Not detected' else mint))
   seen.add(k)
   c.itemconfigure(count,text=f'{len(seen)} / {len(mods)}')
   c.coords(bar,u(30),u(222),u(30+600*len(seen)/len(mods)),u(226))
  root.after(80,poll)
 log('Check')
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
