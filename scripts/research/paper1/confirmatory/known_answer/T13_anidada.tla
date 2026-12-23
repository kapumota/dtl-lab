---- MODULE T13_anidada ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 3 /\ x' = x + 1
Spec == Init /\ [][Next]_x
Anid == \A i, j \in 0..1 : i # j =>
          /\ (x = 2 => x > 1)
          /\ (x = 9 /\ i = 0 => x > 1)
Equi == (x < 2) <=> (x <= 1)
====
