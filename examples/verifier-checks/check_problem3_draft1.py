import math
# reading A: both are legs
h=math.hypot(20,21); print("legs:",(20+21-h)/2)
# reading B: 21 is hypotenuse, 20 a leg
l=math.sqrt(21**2-20**2); print("hyp21,leg20:",(20+l-21)/2,"= (sqrt41-1)/2")
# 20 hypotenuse, 21 leg impossible
print("hyp20,leg21 impossible:",21>20)
