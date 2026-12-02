from fractions import Fraction as F
from itertools import product
t=d=0
for a,b,c in product(range(1,7),repeat=3):
    x,y,z=sorted((a,b,c))
    if x+y>z: t+=1
    if x+y>=z: d+=1
print("nondegenerate:",F(t,216),"; degenerate allowed:",F(d,216))
