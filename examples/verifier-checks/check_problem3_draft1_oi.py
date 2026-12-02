from fractions import Fraction as F
B=(F(0),F(0));C=(F(14),F(0));A=(F(5),F(12))
ox=F(7)
oy=(F(4+144-49))/24
assert ox**2+oy**2==(A[0]-ox)**2+(A[1]-oy)**2
a,b,c=14,15,13
s=a+b+c
I=((a*A[0]+b*B[0]+c*C[0])/s,(a*A[1]+b*B[1]+c*C[1])/s)
print("OI^2 =",(ox-I[0])**2+(oy-I[1])**2)
