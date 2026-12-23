import json,random,hashlib
from openpyxl import Workbook
from openpyxl.styles import Font,Alignment,PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
L=json.load(open('items.json'))
CL=["E estado","T transición","R refinamiento","V vivacidad","M mixta","O no puedo decidir"]
ins=[("Planilla de clasificación de propiedades TLA+",1),
("Su tarea es clasificar 78 propiedades temporales tomadas de especificaciones públicas. No hay respuestas esperadas y no detectar algo no es un defecto de la especificación.",0),
("Reglas",1),
("1. Deje al menos 14 días entre el final de la primera ronda y el inicio de la segunda. No consulte las respuestas anteriores.",0),
("2. No busque las especificaciones en internet ni consulte los datos del piloto de DLT-Lab. No use asistentes de IA.",0),
("3. Use solo la propiedad y las definiciones auxiliares de la fila. Los nombres originales se omitieron a propósito.",0),
("4. Si falta información para decidir, elija «O no puedo decidir» y diga qué falta en Comentario.",0),
("5. Anote la fecha de término en el Comentario de la primera fila. No modifique la columna Id.",0),
("Cómo elegir la clase. Aplique la primera regla que se cumpla",1),
("R refinamiento. La fórmula es, o contiene, la especificación completa de otro modelo, con estado inicial y relación de transición. Ejemplo: Abs!Spec, donde Spec == Init /\\ [][Next]_v.",0),
("M mixta. Es una conjunción cuyas partes pertenecen a clases distintas. Ejemplo: []P /\\ (A ~> B).",0),
("V vivacidad. Exige que algo ocurra alguna vez. Suele usar <>, ~>, WF o SF. Incluye <>[]P y []<>P. Ejemplo: pedido ~> atendido.",0),
("T transición. Limita qué cambio se permite entre estados, o exige que algo ya cierto siga cierto. Ejemplos: [][x' >= x]_x y [](fin => []fin).",0),
("E estado. Cada estado alcanzado se puede juzgar por separado. Ejemplo: [](a => b). También si la condición inicial aparece como premisa: p => []q, con p y q predicados de estado.",0),
("O no puedo decidir. Ninguna regla anterior se aplica o falta información.",0),
("Segunda pregunta. ¿Podría violarla deshacer un solo paso?",1),
("Imagine que, una sola vez en toda la ejecución, el sistema vuelve exactamente al estado anterior y luego continúa con normalidad. Responda Sí si existe alguna ejecución en la que ese retroceso haría falsa la propiedad. Responda No si nunca podría. Si no está seguro, responda No sé.",0),
("Confianza",1),("1 baja. 2 media. 3 alta. Se refiere a la clase elegida.",0)]
def build(who,seed,path):
    wb=Workbook(); a=wb.active; a.title="Instrucciones"; a.column_dimensions['A'].width=95
    for i,(t,h) in enumerate(ins,1):
        c=a.cell(i,1,t); c.font=Font(bold=bool(h),size=13 if i==1 else 10); c.alignment=Alignment(wrap_text=True,vertical='top')
    s=wb.create_sheet("Clasificación"); H=["Id","Propiedad","Definiciones auxiliares","Clase","¿Deshacer un paso podría violarla?","Confianza","Comentario"]
    for j,(t,w) in enumerate(zip(H,[7,52,52,20,20,11,34]),1):
        c=s.cell(1,j,t); c.font=Font(bold=True); c.fill=PatternFill('solid',fgColor='E6E6E6'); c.alignment=Alignment(wrap_text=True,vertical='top'); s.column_dimensions['ABCDEFG'[j-1]].width=w
    R=L[:]; random.Random(seed).shuffle(R)
    for i,r in enumerate(R,2):
        for j,v in enumerate([r['id'],r['definition'],r['aux'] or "(ninguna)"],1):
            c=s.cell(i,j); c.value=v; c.data_type='s'; c.alignment=Alignment(wrap_text=True,vertical='top')
        for j in range(4,8): s.cell(i,j).alignment=Alignment(wrap_text=True,vertical='top')
    n=len(R)+1; s.freeze_panes="B2"
    for rng,o in((f"D2:D{n}",CL),(f"E2:E{n}",["Sí","No","No sé"]),(f"F2:F{n}",["1","2","3"])):
        d=DataValidation(type="list",formula1='"'+",".join(o)+'"',allow_blank=True); s.add_data_validation(d); d.add(rng)
    wb.save(path)
build('A',101,'ronda_1.xlsx'); build('B',202,'ronda_2.xlsx')
json.dump([{k:r[k] for k in('id','spec','prop','heuristic')} for r in L],open('clave_NO_COMPARTIR.json','w'),indent=1,ensure_ascii=False)
print(len(L),hashlib.sha256(open('clave_NO_COMPARTIR.json','rb').read()).hexdigest())
