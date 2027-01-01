"""Mean colour of the same spot in the reference and in the model (from cmpA.png / cmpB.png). python colcheck.py"""
import subprocess
S = {"cmpA.png": dict(neck=(160,190,30,40), belly=(330,325,50,24), thigh=(420,330,30,40), tail=(560,375,50,20), feather=(430,190,70,60), cheek=(904+200,275,60,30), crown=(904+200,150,60,40), mane=(904+470,130,60,60), headneck=(904+420,370,50,60), horn=(904+400,60,24,20), snout=(904+80,330,40,20)), "cmpB.png": dict(chest=(190,250,20,40), back=(399+185,280,30,60), shoulder=(798+260,200,60,50), side=(798+400,190,80,40), thigh2=(798+640,230,60,50), foreleg=(798+290,330,20,40), top=(1729+400,240,120,20), topwing=(1729+300,40,60,40))}
def mean(f, x, y, w, h): b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"crop={w}:{h}:{x}:{y},scale=1:1:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; return [v / 255 for v in b[:3]]
for f, B in S.items():
    for n, (x, y, w, h) in B.items(): a, m = mean(f, x, y, w, h), mean(f, x, y + 520, w, h); print(f"{n:9s} ref {a[0]:.2f} {a[1]:.2f} {a[2]:.2f}  model {m[0]:.2f} {m[1]:.2f} {m[2]:.2f}  ratio {a[0]/m[0]:.2f} {a[1]/m[1]:.2f} {a[2]/m[2]:.2f}")
