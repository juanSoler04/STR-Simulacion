"""Paneles de inspeccion, experimentos y resultados de la interfaz Tk."""
import csv
import json
from pathlib import Path
import tempfile
from tkinter import ttk, filedialog, messagebox
import tkinter as tk
from experimentos import configuracion_efectiva, exportar_modelo, huella
from metricas import reconstruir

RAIZ=Path(__file__).resolve().parent


class PanelesGUI:
    def crear_paneles(self, parent):
        self.tabs=ttk.Notebook(parent)
        self.tabs.pack(fill='both',expand=True)
        self.sim_tab=ttk.Frame(self.tabs)
        self.tabs.add(self.sim_tab,text='Simulación')
        self.textos={}
        for nombre,titulo in [('equipo','Equipo'),('reglas','Reglas')]:
            frame=ttk.Frame(self.tabs,padding=8);self.tabs.add(frame,text=titulo)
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
        velocidad=ttk.Frame(self.tabs,padding=8);self.tabs.add(velocidad,text='Velocidad de propagación')
        ttk.Label(velocidad,text='Agregá el control sin medidas y las variantes exportadas. Tiempo en ticks, sin equivalencia en minutos.').pack(anchor='w')
        acciones=ttk.Frame(velocidad);acciones.pack(fill='x')
        ttk.Button(acciones,text='Agregar corrida exportada',command=self.agregar_curva).pack(side='left')
        ttk.Button(acciones,text='Limpiar comparación',command=self.limpiar_curvas).pack(side='left',padx=6)
        self.curvas_velocidad=[]
        self.tabla_velocidad=self.arbol(velocidad,[('caso','Corrida'),('t25','Tick 25 %'),('t50','Tick 50 %'),
            ('critico','Servidor crítico'),('final','Alcance final'),('trabajo','Trabajo completado')])
        self.canvas_velocidad=tk.Canvas(velocidad,height=260,bg='white',highlightthickness=0)
        self.canvas_velocidad.pack(fill='both',expand=True)
        self.canvas_velocidad.bind('<Configure>',lambda e:self.dibujar_velocidad())
        ttk.Label(velocidad,text='Cada curva representa una corrida, no una media. Compará varias semillas antes de concluir. NR: no alcanzado hasta el cierre; NA: sin servidor crítico. Criticidad ≥4.',wraplength=750).pack(anchor='w')
        return self.sim_tab

    def limpiar_curvas(self):
        self.curvas_velocidad.clear()
        self.tabla_velocidad.delete(*self.tabla_velocidad.get_children())
        self.dibujar_velocidad()

    def agregar_curva(self):
        ruta=filedialog.askdirectory(parent=self.root,title='Carpeta de una corrida exportada')
        if not ruta:return
        try:
            ruta=Path(ruta)
            def leer(nombre):return json.loads((ruta/nombre).read_text(encoding='utf-8'))
            config=leer('configuracion.json');historia=leer('estados.json')
            eventos=[json.loads(linea) for linea in (ruta/'eventos.jsonl').read_text(encoding='utf-8').splitlines() if linea.strip()]
            serie,resumen=reconstruir(config['escenario'],historia,eventos)
            # Exigir condiciones mínimas para que los tiempos sean comparables.
            firma=(sorted(historia[0]['equipos']), config['semilla'],
                   config['paciente_cero']['equipos'],serie[-1]['tick'],config['version_modelo'])
            if self.curvas_velocidad and firma!=self.curvas_velocidad[0][3]:
                raise ValueError('Compará igual inventario, semilla, paciente cero, horizonte y versión del motor. Limpiá la comparación para cambiar de réplica.')
            if len(self.curvas_velocidad)>=5:raise ValueError('Compará hasta cinco corridas por vista.')
        except (OSError,ValueError,KeyError,TypeError) as e:
            messagebox.showerror('No se pudo agregar la corrida',str(e),parent=self.root);return
        nombre=f'{ruta.parent.name}/{ruta.name}'
        self.curvas_velocidad.append((nombre,serie,resumen,firma))
        def tiempo(k):return resumen[k] if resumen[k] is not None else 'NR'
        trabajo=resumen['fraccion_trabajo']
        self.tabla_velocidad.insert('','end',values=(nombre,tiempo('tick_25_por_ciento'),tiempo('tick_50_por_ciento'),
            tiempo('tick_primer_servidor_critico') if resumen['servidores_criticos_evaluados'] else 'NA',
            f"{resumen['fraccion_comprometida']:.1%}",f'{trabajo:.1%}' if trabajo is not None else 'NA'))
        self.dibujar_velocidad()

    def dibujar_velocidad(self):
        c=self.canvas_velocidad;c.delete('all')
        w=max(400,c.winfo_width());h=max(220,c.winfo_height());izq=45;arriba=100;abajo=h-30
        c.create_line(izq,arriba,izq,abajo,w-20,abajo)
        c.create_text(izq,abajo+15,text='0');c.create_text(izq-5,arriba,text='100%',anchor='e')
        for umbral in (.25,.5):
            y=abajo-umbral*(abajo-arriba)
            c.create_line(izq,y,w-20,y,dash=(3,3),fill='#bbbbbb')
            c.create_text(izq-5,y,text=f'{umbral:.0%}',anchor='e')
        for i,(nombre,serie,resumen,_) in enumerate(self.curvas_velocidad):
            color=['#e45756','#2563a6','#16a085','#9467bd','#e69500'][i]
            c.create_text(izq,12+i*17,text=nombre,fill=color,anchor='w')
            puntos=[v for f in serie for v in (izq+f['tick']/max(1,serie[-1]['tick'])*(w-izq-20),
                abajo-f['fraccion_comprometida']*(abajo-arriba))]
            if len(puntos)>2:c.create_line(*puntos,fill=color,width=2)
            else:c.create_oval(puntos[0]-2,puntos[1]-2,puntos[0]+2,puntos[1]+2,fill=color)
            c.create_text(w-35,abajo+15,text=f"{serie[-1]['tick']} ticks")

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

    def actualizar_equipo(self):
        nombre=getattr(self,'nodo_seleccionado',None)
        if nombre not in self.model.G:
            self.poner_texto(self.textos['equipo'],'Hacé clic en un equipo de la red o en una fila de la tabla.');return
        p=self.model.equipos().get(nombre)
        if p:
            datos=dict(equipo=nombre,departamento=p.departamento,vlan=p.vlan,rol=p.rol,ip=p.ip,
                servicios=sorted(p.servicios),estado_real=self.model.historia[-1]['equipos'][nombre],
                conocimiento_del_host=self.model.propagador.instantanea()[nombre],
                actualizada=p.actualizada,desactualizada=not p.actualizada,
                probabilidad_infeccion_por_intento=0 if p.actualizada else self.model.prob_infeccion)
        else:
            datos=dict(dispositivo=nombre,tipo=self.model.G.nodes[nombre]['tipo'],
                activo_efectivo=self.model.defensor.red_efectiva().nodes[nombre].get('activo',True),
                puertos=self.model.G.nodes[nombre]['dispositivo'].estado_puertos())
        self.poner_texto(self.textos['equipo'],json.dumps(datos,ensure_ascii=False,indent=2,default=str))

    def actualizar_paneles(self,reinicio=False):
        d=self.model.defensor
        if reinicio:
            c=self.model.G.graph['escenario']
            datos=dict(id=c['id'],departamentos=c['departamentos'],vlans=c['vlans'],
                politica=self.model.politica,propagacion=self.model.propagador.config,
                actividad=self.model.actividad.config,defensa_automatica=False,
                estrategia='Política fija.')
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

    def abrir_resultados(self):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('Resumen de campaña','*.csv')])
        if path:self.cargar_resultados(path)

    def cargar_resultados(self,path):
        try:
            with Path(path).open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f)
                requeridos={'caso','n','fraccion_comprometida_media','fraccion_trabajo_media','brote_extenso_media'}
                if not requeridos<=set(reader.fieldnames or []):raise ValueError('Usá un resumen por configuración con columnas de compromiso, trabajo y brote.')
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
