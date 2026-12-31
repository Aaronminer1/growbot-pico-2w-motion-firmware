from pathlib import Path
src=Path(__file__).resolve().parents[1]/'src'
(src/'q9_assets.py').write_text('ROOT='+repr((src/'root.b64').read_text().strip())+'\nPAGE='+repr((src/'control.html').read_bytes().removeprefix(bytes.fromhex('efbbbf')))+'\n')
