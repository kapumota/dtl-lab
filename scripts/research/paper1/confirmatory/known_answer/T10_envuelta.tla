---- MODULE T10_envuelta ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 3 /\ x' = x + 1
Spec == Init /\ [][Next]_x /\ WF_x(Next)
Live == Spec /\ SF_x(Next)
Crece == [][x' >= x]_x
====
