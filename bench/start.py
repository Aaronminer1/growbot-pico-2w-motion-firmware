"""Stage one RAM-only walk and launch its sender on the selected Android device."""
from pathlib import Path
import argparse,ipaddress,secrets,subprocess,time
import serial,serial.tools.list_ports
p=argparse.ArgumentParser()
p.add_argument('--port',required=True)
p.add_argument('--adb',required=True,help='adb device serial')
p.add_argument('--phone',required=True,help='phone Wi-Fi IPv4 address')
p.add_argument('--seconds',type=int,choices=[10,180,1200],default=10)
p.add_argument('--live',action='store_true')
p.add_argument('--inject',action='store_true')
p.add_argument('--battery',action='store_true')
args=p.parse_args()
phone=ipaddress.IPv4Address(args.phone)
if not phone.is_private or phone.is_loopback or phone.is_multicast or phone.is_unspecified:
 p.error('Use a private Wi-Fi address')
adb=['adb','-s',args.adb]
if b'package:' not in subprocess.check_output(adb+['shell','pm','path','lab.q9.walk']):
 p.error('Install the bench APK first')
devices=[x for x in serial.tools.list_ports.comports() if x.device==args.port and x.vid==0x2e8a]
if len(devices)!=1 or not devices[0].serial_number:p.error('Select a USB Pico serial device')
if args.live and input('CH0, CH1 and CH2 will be driven. Type CLEAR to arm: ')!='CLEAR':
 raise SystemExit('Cancelled')
key=secrets.token_hex(16)
code=f'live={args.live}\nphone="{phone}"\nseconds={args.seconds}\ninject={args.inject}\nkey="{key}"\n'
code+=Path(__file__).with_name('receiver.py').read_text()
with serial.Serial(args.port,115200,timeout=6) as s:
 s.write(b'\r\x03\x03\x01')
 if not s.read_until(b'CTRL-B to exit\r\n>').endswith(b'>'):raise SystemExit('No raw REPL')
 for i in range(0,len(code),150):
  s.write(code[i:i+150].encode())
  time.sleep(.02)
 s.write(b'\x04')
 line=s.readline().decode(errors='replace').strip()
 if not line.startswith('OKREADY '):
  s.write(b'\x03')
  raise SystemExit('Receiver failed. Check Q9, Wi-Fi, pair [0,1] and outputs=False. Reset before retry.')
 ip=str(ipaddress.IPv4Address(line.split()[-1]))
print('Receiver ready',ip,'LIVE' if args.live else 'DRY')
if args.battery:
 input('Keep battery connected, remove only Pico USB and press Enter within 45 seconds. ')
 if any(x.serial_number==devices[0].serial_number for x in serial.tools.list_ports.comports()):
  raise SystemExit('Pico still on USB')
cmd=adb+['shell','am','start-foreground-service','-n','lab.q9.walk/.Runner','--es','label','Q9_bench','--es','ip',ip,'--es','key',key]
if subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
 raise SystemExit('Sender launch failed. Reset and restage.')
print('Launch requested. Verify status and completion in Q9Walk logcat.')
