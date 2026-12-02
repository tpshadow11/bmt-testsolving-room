from itertools import permutations
s=set(permutations("BANANA"))
good=[p for p in s if all(not(p[i]=='A' and p[i+1]=='A') for i in range(5))]
print("distinct strings, no adjacent A:",len(good))
allp=list(permutations("BANANA"))
print("labelled-letter positions count (all 720 perms):",sum(1 for p in allp if all(not(p[i]=='A' and p[i+1]=='A') for i in range(5))))
