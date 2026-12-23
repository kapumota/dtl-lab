---- MODULE T12_mixta ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 3 /\ x' = x + 1
Spec == Init /\ [][Next]_x /\ WF_x(Next)
Mix == [](x < 4) /\ <>(x = 3)
====
