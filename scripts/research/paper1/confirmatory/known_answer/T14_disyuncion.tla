---- MODULE T14_disyuncion ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 3 /\ x' = x + 1
Spec == Init /\ [][Next]_x
Dis ==
  \/ P0:: \A i \in 0..3 : x = 9 => x > i
  \/ x < 4
====
