from fractions import Fraction as F
sols=set()
for n in range(-4000,4001):
    x=F(n,100); y=5-x
    if x**3+y**3==65: sols.add((x,y))
print(sols,[x**4+y**4 for x,y in sols])
