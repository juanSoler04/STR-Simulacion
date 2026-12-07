"""Paneles de inspeccion, experimentos y resultados de la interfaz Tk."""
import csv
import json
from pathlib import Path
import tempfile
from tkinter import ttk, filedialog, messagebox
import tkinter as tk
from diseno_experimental import catalogo
from experimentos import configuracion_efectiva, exportar_modelo, huella

RAIZ=Path(__file__).resolve().parent


class PanelesGUI:
    def crear_paneles(self, parent):
        self.tabs=ttk.Notebook(parent)
        self.tabs.pack(fill='both',expand=True)
        self.sim_tab=ttk.Frame(self.tabs)
        self.tabs.add(self.sim_tab,text='Simulación')
        self.textos={}
        for nombre,titulo in [('equipo','Equipo'),('defensor','Defensa'),('reglas','Reglas')]:
            frame=ttk.Frame(self.tabs,padding=8);self.tabs.add(frame,text=titulo)
            if nombre == 'equipo':
                controles = ttk.Frame(frame)
                controles.pack(fill='x', pady=5)
                ttk.Button(controles, text='Actualizar SO ahora', command=self.actualizar_so_seleccionado).pack(side='left')
                ttk.Button(controles, text='Activar / desactivar actualizacion automatica', command=self.alternar_actualizacion_so).pack(side='left', padx=5)
            texto=tk.Text(frame,wrap='word',font=('Consolas',10))
            scroll=ttk.Scrollbar(frame,command=texto.yview)
            scroll.pack(side='right',fill='y');texto.pack(fill='both',expand=True)
            texto.configure(yscrollcommand=scroll.set,state='disabled');self.textos[nombre]=texto
        eventos=ttk.Frame(self.tabs,padding=8);self.tabs.add(eventos,text='Eventos')
        ttk.Label(eventos,text='Últimos 200 eventos. Seleccioná una fila para ver el detalle.').pack(anchor='w')
        self.event_table=self.arbol(eventos,[('tick','Tick'),('tipo','Evento'),('origen','Origen / equipo'),
                                            ('destino','Destino / objetivo'),('motivo','Motivo')])
        self.event_detail=tk.Text(eventos,height=8,wrap='word',state='disabled')
        self.event_detail.pack(fill='x',pady=6)
        self.event_table.bind('<<TreeviewSelect>>',self.detalle_evento)
        self.event_rows={}
        resultados=ttk.Frame(self.tabs,padding=8);self.tabs.add(resultados,text='Resultados')
        ttk.Label(resultados,text='Resultados guardados: cada fila resume réplicas; no ejecuta nuevas campañas.').pack(anchor='w')
        botones=ttk.Frame(resultados);botones.pack(fill='x',pady=6)
        ttk.Button(botones,text='Cargar resultados del paso 9',command=self.resultados_paso9).pack(side='left')
        ttk.Button(botones,text='Abrir resumen CSV',command=self.abrir_resultados).pack(side='left',padx=6)
        self.result_table=self.arbol(resultados,[('fase','Fase'),('caso','Caso'),('n','Réplicas'),
            ('compromiso','Compromiso medio'),('trabajo','Trabajo medio'),('brote','Brote medio')])
        self.result_chart=tk.Canvas(resultados,height=180,bg='white',highlightthickness=0)
        self.result_chart.pack(fill='x',pady=6)
        self.result_table.bind('<<TreeviewSelect>>',lambda e:self.dibujar_comparacion())
        self.result_chart.bind('<Configure>',lambda e:self.dibujar_comparacion())
        ttk.Label(resultados,text='Brote extenso: ≥25 % de los hosts. Valores sintéticos; los intervalos están en el informe del paso 10.',wraplength=700).pack(anchor='w',pady=6)
        self.result_status=tk.StringVar(value='Sin resultados cargados.')
        ttk.Label(resultados,textvariable=self.result_status,wraplength=700).pack(anchor='w')
        return self.sim_tab

    def arbol(self,parent,columnas):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True)
        tree=ttk.Treeview(frame,columns=[c for c,_ in columnas],show='headings',height=8)
        for c,t in columnas:tree.heading(c,text=t);tree.column(c,width=120,minwidth=90,anchor='w')
        v=ttk.Scrollbar(frame,orient='vertical',command=tree.yview)
        h=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=v.set,xscrollcommand=h.set)
        tree.grid(row=0,column=0,sticky='nsew');v.grid(row=0,column=1,sticky='ns');h.grid(row=1,column=0,sticky='ew')
        frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
        return tree

    def poner_texto(self,widget,texto):
        widget.configure(state='normal');widget.delete('1.0','end');widget.insert('1.0',texto);widget.configure(state='disabled')

    def seleccionar_nodo(self,nombre):
        self.nodo_seleccionado=nombre
        self.actualizar_equipo()
        self.tabs.select(self.textos['equipo'].master)

    def actualizar_so_seleccionado(self):
        nombre = getattr(self, 'nodo_seleccionado', None)
        if nombre in self.model.equipos():
            self.model.programar(self.model.tick + 1, 'actualizar', nombre)
            self.status.set(f'Actualizacion de {nombre} programada para el proximo tick.')

    def alternar_actualizacion_so(self):
        nombre = getattr(self, 'nodo_seleccionado', None)
        if nombre in self.model.equipos():
            valor = self.model.equipos()[nombre].actualizacion_automatica
            for evento in self.model.programados:
                if evento['equipo'] == nombre and evento['accion'] == 'actualizacion_automatica':
                    valor = evento['valor']
            self.model.programar(self.model.tick + 1, 'actualizacion_automatica', nombre, not valor)
            self.status.set(f'Actualizacion automatica de {nombre}: {not valor}, desde el proximo tick.')

    def actualizar_equipo(self):
        nombre=getattr(self,'nodo_seleccionado',None)
        if nombre not in self.model.G:
            self.poner_texto(self.textos['equipo'],'Hacé clic en un equipo de la red o en una fila de la tabla.');return
        p=self.model.equipos().get(nombre)
        if p:
            datos=dict(equipo=nombre,departamento=p.departamento,vlan=p.vlan,rol=p.rol,ip=p.ip,
                version_so=p.version_so, actualizacion_automatica=p.actualizacion_automatica,
                catalogo_so=self.model.historia[-1]["sistemas_operativos"],
                servicios=sorted(p.servicios),estado_real=self.model.historia[-1]['equipos'][nombre],
                conocimiento_del_host=self.model.propagador.instantanea()[nombre],
                cubierto_por_detector=nombre in self.model.defensor.cubiertos,
                contactos_observados=[e for e in self.model.defensor.memoria if e['origen']==nombre],
                alertas=[a for a in self.model.defensor.alertas if a['origen']==nombre])
        else:
            datos=dict(dispositivo=nombre,tipo=self.model.G.nodes[nombre]['tipo'],
                activo_efectivo=self.model.defensor.red_efectiva().nodes[nombre].get('activo',True),
                puertos=self.model.G.nodes[nombre]['dispositivo'].estado_puertos())
        self.poner_texto(self.textos['equipo'],json.dumps(datos,ensure_ascii=False,indent=2,default=str))

    def actualizar_paneles(self,reinicio=False):
        d=self.model.defensor
        self.poner_texto(self.textos['defensor'],'Observaciones del defensor (no son confirmaciones de infección):\n\n'+
            json.dumps(d.instantanea(),ensure_ascii=False,indent=2,default=str))
        if reinicio:
            c=self.model.G.graph['escenario']
            datos=dict(id=c['id'],departamentos=c['departamentos'],vlans=c['vlans'],
                politica=self.model.politica,propagacion=self.model.propagador.config,
                actividad=self.model.actividad.config,defensa=d.config,
                estrategia='Política fija. Paso 11 / IA adaptativa omitido por decisión del usuario.')
            self.poner_texto(self.textos['reglas'],json.dumps(datos,ensure_ascii=False,indent=2))
            self.poner_texto(self.event_detail,'Seleccioná un evento.')
        self.event_table.delete(*self.event_table.get_children());self.event_rows={}
        for i,e in enumerate(self.model.eventos[-200:]):
            iid=str(i);self.event_rows[iid]=e
            self.event_table.insert('','end',iid=iid,values=(e.get('tick'),e.get('tipo'),
                e.get('origen',e.get('equipo','')),e.get('destino',e.get('objetivo','')),e.get('motivo',e.get('accion',''))))
        self.actualizar_equipo()

    def detalle_evento(self,event=None):
        seleccion=self.event_table.selection()
        if seleccion and seleccion[0] in self.event_rows:
            self.poner_texto(self.event_detail,json.dumps(self.event_rows[seleccion[0]],ensure_ascii=False,indent=2))

    def resultados_paso9(self):
        self.cargar_resultados(RAIZ/'docs/evidencia/paso9/resumen.csv')

    def abrir_resultados(self):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('Resumen de campaña','*.csv')])
        if path:self.cargar_resultados(path)

    def cargar_resultados(self,path):
        try:
            with Path(path).open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f)
                requeridos={'caso','n','fraccion_comprometida_media','fraccion_trabajo_media','brote_extenso_media'}
                if not requeridos<=set(reader.fieldnames or []):raise ValueError('Usá el resumen por configuración del paso 9.')
                filas=[]
                for r in reader:
                    n=int(r['n']);valores=[float(r[k]) for k in ['fraccion_comprometida_media','fraccion_trabajo_media','brote_extenso_media']]
                    if n<1 or any(not 0<=v<=1 for v in valores):raise ValueError('Resumen con valores inválidos.')
                    filas.append((r.get('fase',''),r['caso'],n,*[f'{v:.2%}' for v in valores]))
                if not filas:raise ValueError('El resumen está vacío.')
        except (OSError,ValueError,csv.Error,UnicodeError) as e:
            messagebox.showerror('No se pudieron cargar los resultados',str(e),parent=self.root);return False
        self.result_table.delete(*self.result_table.get_children())
        for fila in filas:self.result_table.insert('','end',values=fila)
        self.result_status.set(f'{len(filas)} configuraciones/fases cargadas de {Path(path).name}.')
        return True

    def dibujar_comparacion(self):
        canvas=self.result_chart;canvas.delete('all')
        elegidos=self.result_table.selection()[:5]
        if not elegidos:
            canvas.create_text(15,20,text='Seleccioná hasta cinco filas (Ctrl + clic) para comparar sus medias.',anchor='w');return
        w=max(400,canvas.winfo_width());left=240;ancho=max(100,w-left-20)
        canvas.create_text(left,12,text='Compromiso (rojo) · Trabajo (verde) · Escala 0–100 %',anchor='w',font=('Segoe UI',8))
        for i,iid in enumerate(elegidos):
            f=self.result_table.item(iid,'values');y=40+i*28
            canvas.create_text(8,y+4,text=f'{f[0]} / {f[1]} (n={f[2]})',anchor='w',font=('Segoe UI',8))
            for j,(valor,color) in enumerate(zip(f[3:5],['#e45756','#16a085'])):
                fraccion=float(valor.rstrip('%'))/100
                canvas.create_rectangle(left,y+j*9,left+fraccion*ancho,y+j*9+7,fill=color,outline='')

    def exportar_cientifico(self,directorio=None):
        self.pause()
        if self.motor_error:
            messagebox.showerror('Corrida inválida','Reiniciá antes de generar una corrida científica.',parent=self.root);return
        destino=directorio or filedialog.askdirectory(parent=self.root,title='Carpeta para guardar una nueva corrida')
        if not destino:return
        try:
            ruta=Path(tempfile.mkdtemp(prefix=f'gui-{self.model.semilla}-t{self.tick}-',dir=destino))
            efectivo=configuracion_efectiva(self.model,self.tick)
            if self.tick<self.horizonte:
                efectivo.update(horizonte_solicitado_gui=self.horizonte,ejecucion_parcial_gui=True)
            if not self.caso_activo and not self.escenario_path:
                for equipo in efectivo['escenario']['equipos']:
                    equipo['estado']={k:v for k,v in self.model.historia[0]['equipos'][equipo['id']].items() if k!='comprometido_en'}
            identidad=huella(dict(configuracion=efectivo,origen='gui'))
            exportar_modelo(self.model,efectivo,ruta,identidad,huella(dict(origen='gui',configuracion=efectivo)))
        except (OSError,ValueError,KeyError) as e:
            messagebox.showerror('No se pudo exportar la corrida',str(e),parent=self.root);return
        etiqueta=f'Captura parcial {self.tick}/{self.horizonte}' if self.tick<self.horizonte else 'Corrida completa'
        self.status.set(f'{etiqueta} exportada: {ruta}')
        return ruta
