---- MODULE T06_refina ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 3 /\ x' = x + 1
Spec == Init /\ [][Next]_x /\ WF_x(Next)
A == INSTANCE AbsCont WITH y <- x
Ref == A!Spec
====
