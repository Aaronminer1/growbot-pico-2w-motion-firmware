"""Build the Android bench service from four locally supplied GrowBot files."""
from pathlib import Path
import hashlib, os, shutil, subprocess, sys, tempfile
src=Path(__file__).resolve().parent
sdk=Path(os.environ.get('ANDROID_HOME',os.environ.get('ANDROID_SDK_ROOT',str(Path.home()/'AppData/Local/Android/Sdk'))))
bt=sdk/'build-tools'/os.environ.get('BUILD_TOOLS','36.0.0')
jar=sdk/'platforms/android-34/android.jar'
if len(sys.argv)!=2:raise SystemExit('Pass a folder containing the four GrowBot inputs')
inputs=Path(sys.argv[1]).resolve()
dest=src/'walk-debug.apk'
store=src/'local-debug.jks'
def tool(name):
 for suffix in ('','.exe','.bat'):
  path=bt/(name+suffix)
  if path.is_file():return str(path)
 raise SystemExit('Missing Android build tool '+name)
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 def run(*args):subprocess.run(list(map(str,args)),cwd=root,check=True)
 shutil.copytree(src/'assets',root/'assets')
 for line in (src/'growbot-inputs.sha256').read_text().splitlines():
  digest,name=line.split()
  data=(inputs/name).read_bytes()
  if hashlib.sha256(data).hexdigest()!=digest:raise SystemExit('Different GrowBot version: '+name)
  (root/'assets'/name).write_bytes(data)
 (root/'classes').mkdir()
 run('javac','-source','8','-target','8','-classpath',jar,'-d','classes',src/'Main.java',src/'Runner.java')
 run(tool('d8'),'--lib',jar,'--min-api','26',*sorted((root/'classes').rglob('*.class')))
 run(tool('aapt'),'package','-f','-M',src/'AndroidManifest.xml','-I',jar,'-A','assets','-F','test.apk')
 run(tool('aapt'),'add','test.apk','classes.dex')
 run(tool('zipalign'),'-f','4','test.apk','aligned.apk')
 if not store.exists():
  run('keytool','-genkeypair','-alias','lab','-keyalg','RSA','-keystore',store,'-storepass','android','-keypass','android','-dname','CN=Local Debug','-validity','365')
 run(tool('apksigner'),'sign','--ks',store,'--ks-pass','pass:android','--out','debug.apk','aligned.apk')
 run(tool('apksigner'),'verify','debug.apk')
 shutil.copyfile(root/'debug.apk',dest)
print(dest)
