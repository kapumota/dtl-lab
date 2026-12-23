---- MODULE T03_ida_vuelta ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x' = 1 - x
Spec == Init /\ [][Next]_x
Salta == [][x' # x]_x
====
