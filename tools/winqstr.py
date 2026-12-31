from pathlib import Path
import sys,subprocess,re
src=b'\n'.join(Path(x).read_bytes() for x in sys.argv[2:5]).replace(b'\r',b'')
src=re.sub(rb'^(Q\(.*\))',rb'"\1"',src,flags=re.M)
out=subprocess.check_output(sys.argv[5:],input=src)
Path(sys.argv[1]).write_bytes(re.sub(rb'^"(Q\(.*\))"',rb'\1',out,flags=re.M))
