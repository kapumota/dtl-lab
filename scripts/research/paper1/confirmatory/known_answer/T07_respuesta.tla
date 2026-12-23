---- MODULE T07_respuesta ----
VARIABLE s
Init == s = "libre"
Pedir == s = "libre" /\ s' = "pend"
Servir == s = "pend" /\ s' = "hecho"
Next == Pedir \/ Servir
Spec ==
  /\ Init
  /\ [][Next]_s
  /\ WF_s(Servir)
Resp == (s = "pend") ~> (s = "hecho")
====
