---- MODULE T08_vacua ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 3 /\ x' = x + 1
Spec == Init /\ [][Next]_x /\ WF_x(Next)
Mala ==
  /\ x = 7 => x < 0
  /\ \A k \in 0..3 : x = k =>
       x <= 3
====
