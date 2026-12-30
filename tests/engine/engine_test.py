"""Run a windowless campaign-generation test on a disposable 0.98.5a-RC10 profile."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

TEST = Path(__file__).resolve().parent
ROOT = TEST.parents[1]
BASE = ROOT/'build'/'engine'
GAME = Path(os.getenv("NPL_GAME",r"C:\Program Files (x86)\Fractal Softworks\Starsector"))
CORE = GAME/'starsector-core'
JDK = Path(os.getenv("NPL_JDK",r"C:\Program Files\Java\jdk-17\bin"))
STUB = Path(os.getenv("NPL_HEADLESS",ROOT.parent/'League'/'headless-test'/'headless.jar'))
JARS = ('janino.jar commons-compiler.jar commons-compiler-jdk.jar starfarer.api.jar starfarer_obf.jar jogg-0.0.7.jar jorbis-0.0.15.jar json.jar lwjgl.jar jinput.jar log4j-1.2.9.jar lwjgl_util.jar fs.sound_obf.jar fs.common_obf.jar xstream-1.4.10.jar txw2-3.0.2.jar jaxb-api-2.4.0-b180830.0359.jar webp-imageio-0.1.6.jar').split()
OPENS = ('java.base/sun.nio.ch java.base/java.nio java.base/java.util java.base/java.util.concurrent java.base/java.util.concurrent.locks java.base/jdk.internal.ref java.base/java.lang.reflect java.base/java.lang.ref java.base/java.text java.desktop/java.awt.font java.desktop/java.awt').split()
EXPS = ['jdk.internal.ref','jdk.internal.misc','sun.nio.ch']

def stage(work=BASE/'core'):
    work.mkdir(parents=True,exist_ok=True)
    if not (work/'copied.txt').exists():
        for folder in ('data','graphics','sounds','native'):
            shutil.copytree(CORE/folder,work/folder,dirs_exist_ok=True)
        (work/'copied.txt').write_text('Private graphics/data copy, paths redirected into build/engine.')
    for name in JARS:
        if not (work/name).exists():shutil.copy2(CORE/name,work/name)
    return work

def stage_live(home, mode):
    """Use the launcher's actual selection, keeping the installation read-only."""
    source = GAME/'mods'
    ids = json.loads((source/'enabled_mods.json').read_text('utf-8-sig'))['enabledMods']
    if ids.count('npl_navies') != 1 or len(set(ids)) != len(ids):
        raise RuntimeError('Expected exactly one enabled copy of Navies and no duplicate mod IDs')
    if mode in ('livebase','reloadbase'):
        ids.remove('npl_navies')
    registry = {}
    for manifest in source.glob('*/mod_info.json'):
        match = re.search(r'(?m)^\s*"?id"?\s*:\s*"([^"]+)"',manifest.read_text('utf-8-sig',errors='replace'))
        if match and match[1] in ids:
            if match[1] in registry: raise RuntimeError('Duplicate installation of '+match[1])
            registry[match[1]] = manifest.parent
    for mod in ids:
        folder = registry[mod]
        # Launch-agent caches are not used by the windowless engine.
        ignore = shutil.ignore_patterns('cache','afap.log') if mod == 'afap' else None
        shutil.copytree(folder,home/'mods'/folder.name,ignore=ignore)
    for name in ('common','missions'):
        config = GAME/'saves'/name
        if config.is_dir(): shutil.copytree(config,home/'saves'/name)
    if mode in ('upgrade','reloadbase'):
        # Only use the last successful disposable control. Never import a player save.
        for evidence in sorted(BASE.glob('livebase-*/patrols.txt'), reverse=True):
            if 'NPL_TEST PASS' not in evidence.read_text('utf-8'): continue
            control = evidence.parent
            if json.loads((control/'mods/enabled_mods.json').read_text())['enabledMods'] != [i for i in ids if i != 'npl_navies']:
                raise RuntimeError('Control selection changed. Run livebase again.')
            descriptor, = (control/'saves').glob('*/descriptor.xml')
            shutil.copytree(descriptor.parent,home/'saves'/descriptor.parent.name)
            break
        else: raise RuntimeError('First run the livebase control')
    return ids

def run(mode):
    live = mode in ('full','livebase','upgrade','reloadbase')
    if not live and mode not in ('vanilla','packs','standalone','three','pla','att','allpacks','only_pla','only_att'):
        raise ValueError('Unknown test mode: '+mode)
    home=BASE/(mode+'-'+str(time.time_ns()))
    paths={key:home/key for key in ('saves','screenshots','mods','logs')}
    for folder in paths.values(): folder.mkdir(parents=True)
    mods=paths['mods']
    print(home,flush=True)
    ids=stage_live(home,mode) if live else []
    if mode=='allpacks':
        for folder,pack in [('LazyLib','lw_lazylib'),('LunaLib','lunalib'),('GraphicsLib','shaderLib'),
                ('MagicLib','MagicLib'),('PatchLib','patchlib'),('JaydeeProficiencies','JaydeeProficiencies'),
                ('JaydeePiracy','jaydeepiracy'),('NSP_3.0.5.8','NSP'),('Wondrous Weapons v0.6.2','Meatball-Wondrous_Weapons'),
                ('Ship and Weapon Pack','swp')]:
            shutil.copytree(GAME/'mods'/folder,mods/folder)
            ids.append(pack)
    if mode in ('three','pla','att','packs','allpacks','only_pla','only_att'):
        for name in ['Persean League Additions','PL_AgainstTheThreat']:
            if (name.startswith('Persean') and mode in ('att','only_att')) or (name.startswith('PL_') and mode in ('pla','only_pla')):continue
            src=GAME/'mods'/name
            shutil.copytree(src,mods/name)
            ids.append(json.loads((src/'mod_info.json').read_text('utf-8-sig'))['id'])
    if not live and mode not in ('vanilla','packs','only_pla','only_att'):
        dest=mods/'NPL'
        dest.mkdir()
        for sub in ('data','jars','graphics'):
            if (ROOT/sub).exists(): shutil.copytree(ROOT/sub,dest/sub)
        shutil.copy2(ROOT/'mod_info.json',dest)
        ids.append('npl_navies')
    (mods/'enabled_mods.json').write_text(json.dumps({'enabledMods':ids}),encoding='utf-8')
    core=stage(home/'starsector-core') if live else stage()
    cp=';'.join([str(home),str(STUB),*(str(core/k) for k in JARS)])
    if not STUB.is_file():raise RuntimeError('Windowless support jar not found at '+str(STUB))
    subprocess.run([str(JDK/'javac.exe'),'-proc:none','-cp',cp,'-d',str(home),str(TEST/'Runner.java'),str(TEST/'TestPreferences.java')],check=True)
    flags = subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS
    cmd=[str(GAME/'jre/bin/java.exe'),'-Djava.util.prefs.PreferencesFactory=headless.TestPreferences','--add-opens=java.prefs/java.util.prefs=ALL-UNNAMED','-DlaunchDirect=true',f'-Dnpl.mode={mode}',f'-Dnpl.saves={paths["saves"].as_posix()}','-DstartRes=1280x720','-DstartFS=false','-DstartSound=false','-Dheadless.norender=true',f'-XX:ErrorFile={home}/hs_err.log','-XX:+UseSerialGC','-noverify','-Xms768m','-Xmx2500m','-Xss4m',r'-Djava.library.path=native\windows','-Djava.util.Arrays.useLegacyMergeSort=true','--enable-preview',*(f'--add-opens={p}=ALL-UNNAMED' for p in OPENS),*(f'--add-exports=java.base/{p}=ALL-UNNAMED' for p in EXPS),*(f'-Dcom.fs.starfarer.settings.paths.{k}={v.as_posix()}' for k,v in paths.items()),'-classpath',cp,'com.fs.starfarer.StarfarerLauncher']
    if live:
        cmd[cmd.index('-Xmx2500m')]='-Xmx4608m'
        cmd[1:1]=['--add-opens='+p+'=ALL-UNNAMED' for p in
                  ('java.base/java.lang','java.base/java.util.concurrent.atomic','java.management/javax.management')]
    print('Launching campaign with',len(ids),'enabled mods',flush=True)
    with (home/'console.log').open('w') as out:
        result=subprocess.run(cmd,cwd=core,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,creationflags=flags,timeout=480 if live else 260)
    lines=(home/'console.log').read_text(encoding='utf-8',errors='replace')
    if live:
        found=re.findall(r'(?m)^NPL_ENABLED (.*)$',lines)
        if not found or sorted(found[0].split('|')) != sorted(ids):
            raise RuntimeError('Engine mod IDs did not match the launcher selection. Check '+str(home))
    if 'npl_navies' in ids:
        for name in ('nplAskColors','nplAskYards','nplColors_kazeron','nplColors_madeira','nplColors_westernesse',
                     'nplColors_mazalot','nplColors_salamanca','nplColors_laicaille','nplColors_yesod','nplColors_mayasura','nplColors_olinadu'):
            if 'Loading rule: '+name not in lines: raise RuntimeError('Missing '+name+' in '+str(home))
        if 'NPL retained League patrol' in lines or 'NPL could not load' in lines:
            raise RuntimeError('Unexpected fallback in '+str(home))
    with (home/'patrols.txt').open('w',encoding='utf-8') as f:
        for row in lines.splitlines():
            if row.startswith('NPL_'):print(row,file=f)
    output='\n'.join(l for l in lines.splitlines() if l.startswith('NPL_TEST'))
    if result.returncode or 'NPL_TEST PASS' not in lines:output+=lines[-3000:]
    print(output.encode('ascii','replace').decode(),flush=True)
    if result.returncode or 'NPL_TEST PASS' not in lines:raise RuntimeError('Check '+str(home))

if __name__=='__main__':
    for mode in sys.argv[1:] or ['standalone','three']:
        run(mode)
