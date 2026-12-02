ns=[n for n in range(1,100001) if (n*n+20)%(n+2)==0]
print(ns,sum(ns))
