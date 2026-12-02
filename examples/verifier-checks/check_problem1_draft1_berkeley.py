from itertools import permutations
s=set(permutations("BERKELEY"))
good=[p for p in s if all(not(p[i]=='E' and p[i+1]=='E') for i in range(7))]
print("distinct strings:",len(s),"no adjacent EE:",len(good))
print("labelled (all 8! perms, E's distinguishable):",sum(1 for p in permutations("BERKELEY") if all(not(p[i]=='E' and p[i+1]=='E') for i in range(7))))
