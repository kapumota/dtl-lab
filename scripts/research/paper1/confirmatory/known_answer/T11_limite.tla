---- MODULE T11_limite ----
EXTENDS Naturals
VARIABLES a, b, c
Init == a = 0 /\ b = 0 /\ c = 0
Next ==
  \/ a' = (a + 1) % 60 /\ UNCHANGED <<b, c>>
  \/ b' = (b + 1) % 60 /\ UNCHANGED <<a, c>>
  \/ c' = (c + 1) % 60 /\ UNCHANGED <<a, b>>
vars == <<a, b, c>>
Spec == Init /\ [][Next]_vars
Nada == [][a' < 60]_vars
====
