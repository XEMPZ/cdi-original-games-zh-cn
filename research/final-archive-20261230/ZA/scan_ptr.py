from pathlib import Path
import capstone as cs
P=Path(__file__).resolve().parent;d=(P.parent/'edge38/sweep0/runs/sweep0/loaded.dat').read_bytes()
c=cs.Cs(cs.CS_ARCH_M68K,cs.CS_MODE_BIG_ENDIAN|cs.CS_MODE_M68K_000);c.skipdata=True
for i in c.disasm(d[512:0x1d6b0],512):
 if any(s in i.op_str for s in ['$a2(a','$a6(a','$aa(a']) and i.mnemonic!='.byte':print(f'{i.address:05x} {i.bytes.hex():16s} {i.mnemonic} {i.op_str}')
