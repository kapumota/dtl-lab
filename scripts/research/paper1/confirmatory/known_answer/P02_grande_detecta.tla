---- MODULE P02_grande_detecta ----
EXTENDS Naturals
VARIABLES a, b, c
Init == a = 0 /\ b = 0 /\ c = 0
Next ==
  \/ a' = (a + 1) % 400 /\ UNCHANGED <<b, c>>
  \/ b' = (b + 1) % 400 /\ UNCHANGED <<a, c>>
  \/ c' = (c + 1) % 400 /\ UNCHANGED <<a, b>>
vars == <<a, b, c>>
Spec == Init /\ [][Next]_vars
Sube == [][a' >= a \/ a = 399]_vars
====
