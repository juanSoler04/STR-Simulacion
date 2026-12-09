"""Interfaz de escritorio del MVP. Ejecutar: python gui_ransomworm.py."""

import csv
import json
from copy import deepcopy
from pathlib import Path
import math
import tkinter as tk
from collections import Counter
from tkinter import filedialog, messagebox, ttk

from mvp_ransomworm import RedSimpleMVP
from politicas_red import PERFILES
from escenarios_red import leer_escenario
from gui_paneles import PanelesGUI
from escenarios_comparacion import casos_100_pc
from experimentos import materializar


COLORES = {
    "SANO": "#16a085", "VULNERABLE": "#e5a323", "INFECTADO": "#e45756",
    "CUARENTENA": "#5689df", "BLOQUEADO": "#8e6bbd",
    "LATENTE": "#c084fc", "ELIMINADO": "#64748b",
}
ETIQUETAS_ESTADO={'SANO':'ACTUALIZADO','VULNERABLE':'DESACTUALIZADO'}


class SimulacionGUI(PanelesGUI):
    def __init__(self, root):
        self.root = root
        self.root.title("RansomWORM · Simulación de red")
        ancho=min(1360,self.root.winfo_screenwidth()-60);alto=min(900,self.root.winfo_screenheight()-80)
        self.root.geometry(f'{ancho}x{alto}')
        self.root.minsize(min(1080,ancho),min(760,alto))
        self.running = False
        self.pending = None
        self.model = None
        self.escenario_path = None
        self.perfil_variable = tk.StringVar(value='escenario')
        self.tick = 0
        self.history = []
        self.variables = {}
        self.caso_activo=None
        self.caso_variable=tk.StringVar(value='100pc-1redes')
        self.horizonte_variable=tk.StringVar(value='400')
        self.horizonte_fijo=tk.BooleanVar(value=False)
        self.propaga_cifrado=tk.BooleanVar(value=False)
        self.defensa_activa=tk.BooleanVar(value=True)
        self.switches_activos=tk.BooleanVar(value=False)
        self.prioridad_variable=tk.StringVar(value='fifo')
        self.layout_cache=None
        self.fast=False
        self.motor_error=False
        self.speed = tk.IntVar(value=600)
        self.status = tk.StringVar()
        self.counter = tk.StringVar()
        self.defense_status = tk.StringVar()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Propagación de RansomWORM", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(frame, text="100 PCs · Una, dos o cuatro redes · Descubrimiento obligatorio · Tiempo en ticks").pack(anchor="w", pady=(2, 14))
        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        sidebar_container = ttk.Frame(body)
        sidebar_container.pack(side='left', fill='y', padx=(0, 18))
        scroll_area=ttk.Frame(sidebar_container);scroll_area.pack(fill='both',expand=True)
        self.sidebar_canvas = tk.Canvas(scroll_area, width=265, highlightthickness=0)
        self.sidebar_canvas.pack(side='left', fill='both', expand=True)
        sidebar_scroll = ttk.Scrollbar(scroll_area, orient='vertical', command=self.sidebar_canvas.yview)
        sidebar_scroll.pack(side='right', fill='y')
        self.sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)
        sidebar = ttk.Frame(self.sidebar_canvas)
        sidebar_window = self.sidebar_canvas.create_window(0, 0, window=sidebar, anchor='nw')
        sidebar.bind('<Configure>', lambda event: self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox('all')))
        self.sidebar_canvas.bind('<Configure>', lambda event: self.sidebar_canvas.itemconfigure(sidebar_window, width=event.width))
        settings = ttk.LabelFrame(sidebar, text="Configuración inicial", padding=12)
        settings.pack(fill="x")
        ttk.Label(settings,text='Escenarios de 100 PCs').pack(anchor='w')
        self.casos={c['id']:c for c in casos_100_pc(400)}
        ttk.Combobox(settings,textvariable=self.caso_variable,values=tuple(self.casos),state='readonly').pack(fill='x')
        ttk.Button(settings,text='Cargar experimento',command=self.cargar_experimento).pack(fill='x',pady=4)
        self.origen_variable=tk.StringVar(value='100 PCs en una red')
        ttk.Label(settings,textvariable=self.origen_variable,wraplength=225).pack(anchor='w')
        for key, label, default in [
            ("num_nodos", "Cantidad de PCs del escenario", "100"),
            ("seed", "Semilla aleatoria", "42"),
            ("prob_vulnerabilidad", "Vulnerabilidad inicial del resto (0–1)", "0.40"),
            ("prob_vulnerabilidad_so", "Vulnerabilidad del SO por tick (0-1)", "0.02"),
            ("prob_actualizacion", "Actualizar por tick (0-1)", "0.5"),
            ("proporcion_actualizacion_automatica", "Proporcion con actualizacion automatica (0-1, exacta)", "0.5"),
            ("prob_infeccion", "Probabilidad de infección (0–1)", "0.60"),
            ("proporcion_desactualizadas", "Desactualizadas entre otras PCs (0–1)", "0.70"),
            ("prob_defensa_it", "Observación de contactos (0–1)", "0.20"),
            ("tiempo_t", "Ciclos hasta el bloqueo", "3"),
            ("latencia", "Ticks de latencia", "1"),
            ("presupuesto_descubrimiento", "Consultas por origen/tick", "3"),
            ("presupuesto_intentos", "Intentos por origen/tick", "1"),
            ("preferencia_local", "Preferencia por subred local (0–1)", "0.8"),
            ("capacidad", "Capacidad defensiva por tick", "1"),
            ("demora", "Demora de respuesta", "1"),
            ("duracion", "Duración del aislamiento", "3"),
            ("cobertura", "Cobertura del detector (0–1)", "1"),
            ("umbral", "Umbral de detección", "1"),
            ("parcheo_inicial", "Parcheo preventivo (0–1)", "0"),
        ]:
            var = tk.StringVar(value=default)
            self.variables[key] = var
            if key in {'prob_vulnerabilidad','prob_defensa_it','capacidad','demora','duracion','cobertura','umbral','parcheo_inicial'}:
                continue
            ttk.Label(settings, text=label).pack(anchor="w", pady=(5, 2))
            ttk.Entry(settings, textvariable=var, width=30,state='readonly' if key=='num_nodos' else 'normal').pack(fill="x")
        ttk.Checkbutton(settings,text='Cifrado continúa propagando',variable=self.propaga_cifrado).pack(anchor='w')
        ttk.Label(settings,text='Horizonte (1–10000 ticks)').pack(anchor='w')
        ttk.Entry(settings,textvariable=self.horizonte_variable).pack(fill='x')
        ttk.Checkbutton(settings,text='Conservar horizonte aunque se extinga',variable=self.horizonte_fijo).pack(anchor='w')
        ttk.Button(settings, text="Aplicar y reiniciar", command=self.reset).pack(fill="x", pady=(14, 2))
        ttk.Button(settings, text="Abrir escenario JSON", command=self.cargar_escenario).pack(fill="x", pady=2)
        ttk.Label(settings, text="Reiniciar borra el historial actual.", wraplength=220).pack(anchor="w")
        controls = ttk.LabelFrame(sidebar_container, text="Simulación", padding=12)
        controls.pack(fill="x", pady=12)
        self.play_button = ttk.Button(controls, text="▶ Iniciar", command=self.toggle)
        self.play_button.pack(fill="x")
        self.step_button = ttk.Button(controls, text="Avanzar un tick", command=self.step)
        self.step_button.pack(fill="x", pady=6)
        self.fast_button=ttk.Button(controls,text='Completar hasta horizonte',command=self.completar)
        self.fast_button.pack(fill='x',pady=2)
        ttk.Label(controls, text="Intervalo entre ticks (ms)").pack(anchor="w")
        ttk.Scale(controls, from_=100, to=1500, variable=self.speed).pack(fill="x")
        ttk.Button(controls, text="Exportar historial CSV", command=self.export).pack(fill="x", pady=(8, 0))
        ttk.Button(controls,text='Exportar corrida científica',command=self.exportar_cientifico).pack(fill='x',pady=4)
        ttk.Label(sidebar, text="Red didáctica: computadora1 propagando; computadora2 y 3 vulnerables. El resto sortea su version inicial. Las versiones comparten vulnerabilidad. Una nueva version segura sale entre 1 y 5 ticks despues de vulnerarse la ultima.\n\nEn JSON se usan sus equipos y estados iniciales. La configuración se aplica al reiniciar.", wraplength=235).pack(anchor="w")

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, textvariable=self.counter, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(right, textvariable=self.defense_status).pack(anchor='w')
        right=self.crear_paneles(right)
        legend = ttk.Frame(right)
        legend.pack(fill="x", pady=6)
        for i,(state,color) in enumerate(COLORES.items()):
            tk.Label(legend,text='● '+ETIQUETAS_ESTADO.get(state,state).title(),fg=color).grid(row=i//4,column=i%4,sticky='w',padx=8)
        network_frame=ttk.Frame(right);network_frame.pack(fill='both',expand=True)
        self.network = tk.Canvas(network_frame, background="#f3f6fa", highlightthickness=0, height=310)
        network_scroll=ttk.Scrollbar(network_frame,orient='vertical',command=self.network.yview)
        network_scroll.pack(side='right',fill='y');self.network.pack(fill="both", expand=True)
        self.network.configure(yscrollcommand=network_scroll.set)
        self.network.bind("<Configure>", lambda event: self.draw_network())
        ttk.Label(right, text="Resumen visual por equipo (la tabla muestra atributos independientes)").pack(anchor="w", pady=(10, 0))
        self.chart = tk.Canvas(right, background="white", highlightthickness=0, height=145)
        self.chart_mode=tk.StringVar(value='Impacto empresarial')
        chart_selector=ttk.Combobox(right,textvariable=self.chart_mode,values=('Impacto empresarial','Estados visuales'),state='readonly')
        chart_selector.pack(fill='x');chart_selector.bind('<<ComboboxSelected>>',lambda e:self.draw_chart())
        self.chart.pack(fill="x")
        self.chart.bind("<Configure>", lambda event: self.draw_chart())
        self.table = ttk.Treeview(right, columns=("pc", "version_so", "auto", "infection", "vulnerable", "isolated", "available", "encrypted", "timer"), show="headings", height=5)
        for column, title in [("pc", "Equipo"), ("version_so", "Version SO"), ("auto", "Actualizacion auto"), ("infection", "Infección"), ("vulnerable", "Vulnerable"), ("isolated", "Aislado"), ("available", "Disponible"), ("encrypted", "Cifrado"), ("timer", "Ticks desde compromiso")]:
            self.table.heading(column, text=title)
            self.table.column(column, width=105, minwidth=65, anchor="center")
        table_frame = ttk.Frame(right)
        table_frame.pack(fill="x", pady=(8, 0))
        self.table.pack(in_=table_frame, side="left", fill="x", expand=True)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.bind('<<TreeviewSelect>>',lambda event:self.seleccionar_tabla())
        ttk.Label(frame,textvariable=self.status,wraplength=1100).pack(anchor='w',pady=(10,0))
        self.root.bind('<MouseWheel>',self.scroll_configuracion,add='+')
        self.cargar_experimento()

    def scroll_configuracion(self,event):
        widget=self.root.winfo_containing(event.x_root,event.y_root)
        while widget is not None:
            if widget is self.sidebar_canvas:
                self.sidebar_canvas.yview_scroll(-int(event.delta/120),'units');return 'break'
            widget=getattr(widget,'master',None)

    def reset(self, usar_parametros_escenario=False):
        try:
            enteros=('seed','num_nodos','tiempo_t','latencia','presupuesto_descubrimiento','presupuesto_intentos','capacidad','demora','duracion','umbral')
            config = {key: (int(var.get()) if key in enteros
                            else float(var.get().replace(",", ".")))
                      for key, var in self.variables.items()}
            horizonte=int(self.horizonte_variable.get())
            if not 1<=horizonte<=10000:raise ValueError('El horizonte debe estar entre 1 y 10000.')
            perfil = self.perfil_variable.get()
            parametros_propagacion = {k: config.pop(k) for k in ('presupuesto_descubrimiento', 'presupuesto_intentos', 'preferencia_local')}
            edicion={k:config.pop(k) for k in ('capacidad','demora','duracion','cobertura','umbral','parcheo_inicial')}
            escenario=deepcopy(self.caso_activo['escenario']) if self.caso_activo else self.escenario_path
            if self.caso_activo:escenario['actividad']['horizonte']=horizonte;escenario['defensa']['horizonte']=horizonte
            defensa=leer_escenario(escenario)['defensa'] if escenario else None
            if usar_parametros_escenario and escenario:
                config['prob_defensa_it']=defensa['prob_observacion']
                declarados = leer_escenario(escenario)['propagacion']
                parametros_propagacion = {k: declarados[k] for k in parametros_propagacion}
            else:
                if parametros_propagacion['presupuesto_descubrimiento'] < 1:
                    raise ValueError('El descubrimiento es obligatorio: consultas por origen/tick debe ser al menos 1.')
                if defensa is None:
                    from topologia import escenario_sencillo
                    defensa=leer_escenario(escenario_sencillo(config['num_nodos']))['defensa']
                defensa.update(activo=self.defensa_activa.get(),s1=self.switches_activos.get(),
                    prioridad=self.prioridad_variable.get(),prob_observacion=config['prob_defensa_it'],
                    capacidad=edicion['capacidad'],cobertura=edicion['cobertura'],umbral=edicion['umbral'],
                    parcheo_inicial=edicion['parcheo_inicial'],horizonte=horizonte)
                for intervencion in defensa['intervenciones']:
                    if intervencion['tipo']==defensa['respuesta']:
                        intervencion.update(demora=edicion['demora'],duracion=edicion['duracion'])
            config['propaga_cifrado']=self.propaga_cifrado.get()
            model = RedSimpleMVP(**config, escenario=escenario,
                                 perfil=None if perfil == 'escenario' else perfil,
                                 propagacion=parametros_propagacion, defensa=defensa)
        except (ValueError, OverflowError, OSError,KeyError,TypeError) as error:
            messagebox.showerror("Configuración inválida", str(error), parent=self.root)
            return False
        self.pause()
        self.model = model
        self.motor_error=False
        self.horizonte=horizonte
        self.layout_cache=None
        self.config = config
        parametros_propagacion={k:model.propagador.config[k] for k in parametros_propagacion}
        self.config.update(parametros_propagacion)
        self.variables['prob_defensa_it'].set(str(model.defensor.config['prob_observacion']))
        for clave, valor in parametros_propagacion.items():
            self.variables[clave].set(str(valor))
        self.config['num_nodos'] = model.num_nodos
        self.config['escenario'] = self.caso_activo['id'] if self.caso_activo else str(self.escenario_path) if self.escenario_path else 'demo'
        self.config['perfil'] = model.politica.get('nombre', 'personalizada')
        self.variables['num_nodos'].set(str(model.num_nodos))
        self.sincronizar_defensa()
        self.configuracion_actual()
        self.tick = 0
        self.history = []
        self.record()
        self.actualizar_paneles(reinicio=True)
        self.origen_variable.set(f"Origen: {self.config['escenario']}")
        self.status.set(f"Escenario {model.G.graph['escenario']['id']}: {model.num_nodos} equipos. Política: {self.config['perfil']}.")
        return True

    def sincronizar_defensa(self):
        c=self.model.defensor.config
        for k in ['capacidad','cobertura','umbral','parcheo_inicial']:self.variables[k].set(str(c[k]))
        i=next(i for i in c['intervenciones'] if i['tipo']==c['respuesta'])
        self.variables['demora'].set(str(i['demora']));self.variables['duracion'].set(str(i['duracion']))
        self.defensa_activa.set(c['activo']);self.switches_activos.set(c['s1']);self.prioridad_variable.set(c['prioridad'])

    def configuracion_actual(self):
        m=self.model;d=m.defensor.config
        self.config.update(seed=m.semilla,num_nodos=m.num_nodos,prob_vulnerabilidad=m.prob_vulnerabilidad,
            proporcion_desactualizadas=m.proporcion_desactualizadas,
            prob_infeccion=m.prob_infeccion,prob_defensa_it=d['prob_observacion'],
            tiempo_t=next(iter(m.equipos().values())).tiempo_t,latencia=m.latencia,
            propaga_cifrado=m.propaga_cifrado,
            prob_vulnerabilidad_so=m.prob_vulnerabilidad_so, prob_actualizacion=m.prob_actualizacion,
            proporcion_actualizacion_automatica=m.proporcion_actualizacion_automatica,horizonte=self.horizonte,
            **{k:m.propagador.config[k] for k in ['presupuesto_descubrimiento','presupuesto_intentos','preferencia_local']})

    def cargar_experimento(self):
        try:
            seed=int(self.variables['seed'].get());horizonte=int(self.horizonte_variable.get())
            if not 1<=horizonte<=10000:raise ValueError('Horizonte inválido.')
            casos={c['id']:c for c in casos_100_pc(horizonte)}
            caso=deepcopy(casos[self.caso_variable.get()])
            # Conservar los controles al cambiar de topologia.
            for clave in ('proporcion_actualizacion_automatica', 'prob_actualizacion',
                          'prob_vulnerabilidad_so', 'proporcion_desactualizadas'):
                caso['parametros'][clave] = float(self.variables[clave].get().replace(',', '.'))
            # La misma materialización que la CLI; sin caché de red en la GUI.
            model,_=materializar(caso,seed,horizonte,optimizar_red=False)
        except (ValueError,KeyError,OSError,TypeError) as e:
            messagebox.showerror('Experimento inválido',str(e),parent=self.root);return False
        self.pause();self.caso_activo=caso;self.casos=casos;self.escenario_path=None;self.model=model;self.motor_error=False
        self.horizonte=horizonte;self.horizonte_fijo.set(True);self.layout_cache=None
        self.perfil_variable.set('escenario')
        self.config=dict(seed=seed,num_nodos=model.num_nodos,escenario=caso['id'],perfil=model.politica['nombre'])
        for k in ['prob_vulnerabilidad','prob_infeccion','latencia', 'prob_vulnerabilidad_so',
                  'prob_actualizacion','proporcion_actualizacion_automatica','proporcion_desactualizadas']:self.variables[k].set(str(getattr(model,k)))
        self.variables['num_nodos'].set(str(model.num_nodos));self.variables['tiempo_t'].set(str(next(iter(model.equipos().values())).tiempo_t))
        self.variables['prob_defensa_it'].set(str(model.defensor.config['prob_observacion']))
        for k in ['presupuesto_descubrimiento','presupuesto_intentos','preferencia_local']:self.variables[k].set(str(model.propagador.config[k]))
        self.propaga_cifrado.set(model.propaga_cifrado);self.sincronizar_defensa()
        self.configuracion_actual()
        self.tick=0;self.history=[];self.record();self.actualizar_paneles(reinicio=True)
        self.origen_variable.set(f"{caso['id']} · semilla {seed}")
        self.status.set(f"Experimento {caso['id']} cargado. Horizonte fijo: {horizonte} ticks.")
        return True

    def cargar_escenario(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[('Escenario JSON', '*.json')])
        if path:
            anterior,caso = self.escenario_path,self.caso_activo
            self.caso_activo=None
            self.escenario_path = path
            if not self.reset(usar_parametros_escenario=True):
                self.escenario_path = anterior
                self.caso_activo=caso

    def pause(self):
        self.running = False
        self.fast=False
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None
        self.play_button.configure(text="▶ Iniciar")
        self.step_button.configure(state="normal")
        self.fast_button.configure(state='normal')

    def toggle(self):
        if self.motor_error:self.status.set('Reiniciá la simulación antes de continuar.');return
        if self.running:
            self.pause()
            self.status.set("Simulación pausada.")
        else:
            if self.tick>=self.horizonte:
                self.status.set('Horizonte alcanzado. Reiniciá para volver a ejecutar.');return
            self.running = True
            self.play_button.configure(text="⏸ Pausar")
            self.step_button.configure(state="disabled")
            self.loop()

    def loop(self):
        self.pending = None
        if self.running:
            for _ in range(5 if self.fast else 1):
                if not self.running:break
                self.step()
            if self.running:
                self.pending = self.root.after(1 if self.fast else max(100,int(self.speed.get())),self.loop)

    def completar(self):
        self.pause()
        if self.motor_error:self.status.set('Reiniciá la simulación antes de continuar.');return
        if self.tick>=self.horizonte:
            self.status.set('Horizonte alcanzado. Reiniciá para volver a ejecutar.');return
        self.fast=True;self.running=True
        self.play_button.configure(text='⏸ Pausar');self.step_button.configure(state='disabled')
        self.fast_button.configure(state='disabled')
        self.loop()

    def step(self):
        if self.motor_error:self.status.set('Reiniciá la simulación antes de continuar.');return
        if self.tick>=self.horizonte:
            self.pause();self.status.set('Horizonte alcanzado.');return
        try:self.model.step()
        except Exception as e:
            self.motor_error=True
            self.pause();self.status.set(f'Error del motor en tick {self.model.tick}; reiniciá antes de continuar.')
            messagebox.showerror('No se pudo avanzar',str(e),parent=self.root);return
        self.tick = self.model.tick
        self.record()
        if self.tick>=self.horizonte:
            self.pause();self.status.set(f'Completados {self.horizonte} ticks. Los estados pendientes se conservan.')
        elif not self.horizonte_fijo.get() and not self.fast and not self.model.hay_actividad_pendiente:
            self.pause()
            self.status.set("Sin actividad prevista: pausa automática. Puede quedar infección aislada o cifrada; no implica limpieza.")
        else:
            self.status.set("Simulación en ejecución." if self.running else "Se avanzó un tick.")

    def record(self):
        counts = Counter(a.state for a in self.model.agents)
        trabajo = self.model.actividad.instantanea()["metricas"]
        pcs=list(self.model.equipos().values())
        self.history.append(dict(tick=self.tick,**{s:counts[s] for s in COLORES},
            infectados_reales=sum(p.tiene_infeccion for p in pcs)/len(pcs),
            cifrados_reales=sum(p.cifrado for p in pcs)/len(pcs),
            fraccion_trabajo=trabajo['solicitudes_completadas']/trabajo['solicitudes_generadas'] if trabajo['solicitudes_generadas'] else 1.,
            fraccion_disponible=sum(p.disponible and not p.aislado and not p.cifrado for p in pcs)/len(pcs)))
        d = self.model.defensor
        self.defense_status.set(f"{sum(not p.actualizada for p in pcs)} desactualizadas · {sum(p.actualizada for p in pcs)} actualizadas · Sin defensa automática")
        self.counter.set(f"Tick {self.tick}/{self.horizonte} · Trabajo {trabajo['solicitudes_completadas']}/{trabajo['solicitudes_generadas']} · {self.model.num_nodos} equipos · {sum(a.tiene_infeccion for a in self.model.agents)} con infección · {sum(a.cifrado for a in self.model.agents)} cifrados")
        self.table.delete(*self.table.get_children())
        for agent in sorted(self.model.agents, key=lambda a: a.pos):
            self.table.insert("", "end",iid=agent.pos,values=(agent.pos, agent.version_so, agent.actualizacion_automatica, agent.infeccion, agent.vulnerabilidades['worm'], agent.aislado, agent.disponible, agent.cifrado, agent.infection_timer))
        self.draw_network()
        self.draw_chart()
        self.actualizar_paneles()

    def seleccionar_tabla(self):
        seleccion=self.table.selection()
        if seleccion:self.seleccionar_nodo(seleccion[0])

    def posiciones_red(self,w,h):
        if self.layout_cache is None:
            grupos={}
            for n,p in self.model.equipos().items():grupos.setdefault(p.departamento,[]).append(n)
            self.layout_cache=grupos
        grupos=self.layout_cache;columnas=min(2,len(grupos));filas=math.ceil(len(grupos)/columnas)
        alto_grupo=max(210,125+math.ceil(max(map(len,grupos.values()))/6)*45)
        h=max(h,filas*alto_grupo+65);ancho=w/columnas;alto=(h-60)/filas;points={}
        for i,(departamento,nombres) in enumerate(grupos.items()):
            x0=(i%columnas)*ancho;y0=(i//columnas)*alto+40
            self.network.create_rectangle(x0+6,y0-30,x0+ancho-6,y0+alto-8,fill='#eaf0f7',outline='#d2dcea')
            vlans=sorted({self.model.equipos()[n].vlan for n in nombres})
            self.network.create_text(x0+14,y0-15,text=f'{departamento} · VLAN {vlans}',anchor='w',fill='#334155')
            cols=min(6,len(nombres))
            for j,n in enumerate(nombres):points[n]=(x0+(j%cols+.5)*ancho/cols,y0+80+(j//cols)*45)
            switches=sorted({self.model.defensor.switch_de(n) for n in nombres}-{None})
            for j,n in enumerate(switches):points[n]=(x0+(j+1)*ancho/(len(switches)+1),y0+30)
        for n,d in self.model.G.nodes(data=True):
            if n not in points:points[n]=(w/2,18)
        self.network.configure(scrollregion=(0,0,w,h))
        return points

    def draw_network(self):
        if self.model is None:
            return
        canvas = self.network
        canvas.delete("all")
        w, h = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 240)
        grafo = self.model.defensor.red_efectiva()
        points=self.posiciones_red(w,h)
        for origen, destino, datos in grafo.edges(data=True):
            x1, y1 = points[origen]
            x2, y2 = points[destino]
            activo = (datos.get("activo", True) and grafo.nodes[origen].get("activo", True)
                      and grafo.nodes[destino].get("activo", True))
            activo=activo and not any(self.model.equipos().get(n) and self.model.equipos()[n].aislado for n in (origen,destino))
            canvas.create_line(x1, y1, x2, y2, fill="#c6d1e0" if activo else "#e45756",
                               dash=() if activo else (4, 3))
            if self.model.num_nodos <= 20:
                for nombre, otro in ((origen, destino), (destino, origen)):
                    puerto = datos.get("puertos", {}).get(nombre)
                    if puerto is not None:
                        x, y = points[nombre]
                        ox, oy = points[otro]
                        canvas.create_text(x * .7 + ox * .3, y * .7 + oy * .3,
                                           text=str(puerto), fill="#64748b")
        for nombre, datos in grafo.nodes(data=True):
            x, y = points[nombre]
            dispositivo = datos.get("dispositivo")
            tag = f"nodo_{nombre}"
            if datos["tipo"] == "computadora":
                size = 13 if self.model.num_nodos <= 40 else 8
                canvas.create_oval(x-size, y-size, x+size, y+size,
                                   fill=COLORES[dispositivo.state], outline="#1d4ed8" if dispositivo.aislado else 'white',width=3 if dispositivo.aislado else 1,tags=tag)
                detalle = f"{nombre} | Rol: {dispositivo.rol} | Servicios: {sorted(dispositivo.servicios)} | Departamento: {dispositivo.departamento} | VLAN: {dispositivo.vlan} | Infección: {dispositivo.infeccion} | Aislado: {dispositivo.aislado} | Disponible: {dispositivo.disponible} | Cifrado: {dispositivo.cifrado} | IP: {dispositivo.ip} | Mascara: {dispositivo.mascara} | Gateway: {dispositivo.gateway}"
            else:
                activo = datos.get("activo", True)
                color = ("#2563a6" if datos["tipo"] == "router" else "#23364d") if activo else "#94a3b8"
                if datos["tipo"] == "router":
                    canvas.create_oval(x-23, y-23, x+23, y+23,
                                       fill=color, outline="#163858", width=2, tags=tag)
                    # Cuatro flechas radiales: símbolo de enrutamiento.
                    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                        canvas.create_line(x+dx*5, y+dy*5, x+dx*15, y+dy*15,
                                           arrow="last", arrowshape=(5, 6, 3),
                                           fill="white", width=2, tags=tag)
                else:
                    canvas.create_rectangle(x-24, y-20, x+24, y+20,
                                            fill=color, outline="#163858", width=2, tags=tag)
                    # Ocho puertos visibles en el frente del switch.
                    for fila in range(2):
                        for columna in range(4):
                            px, py = x-17+columna*9, y-9+fila*11
                            canvas.create_rectangle(px, py, px+6, py+6,
                                                    fill="#a8d8ed", outline="", tags=tag)
                canvas.create_text(x,y+24,text=nombre+(' · CORTE' if not activo else ''),fill='#23364d',tags=tag)
                detalle = f"{nombre} | Puertos: {dispositivo.estado_puertos()}"
            if datos["tipo"] == "computadora":
                canvas.create_text(x,y+20,text=nombre,fill='#23364d',tags=tag,font=('Segoe UI',8))
            canvas.tag_bind(tag,'<Button-1>',lambda event,n=nombre:self.seleccionar_nodo(n))

    def draw_chart(self):
        canvas = self.chart
        canvas.delete("all")
        if not self.history:
            return
        w, h = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 120)
        if self.chart_mode.get()=='Impacto empresarial':
            curvas=[('infectados_reales','Infección','#e45756'),('cifrados_reales','Cifrado','#8e6bbd'),
                    ('fraccion_trabajo','Trabajo acumulado','#16a085'),('fraccion_disponible','Disponibilidad local','#2563a6')]
            left,top,bottom=38,28,h-22
            canvas.create_line(left,top,left,bottom,w-15,bottom,fill='#a3afbf')
            canvas.create_text(left-5,top,text='100%',anchor='e');canvas.create_text(left-5,bottom,text='0',anchor='e')
            for i,(k,label,color) in enumerate(curvas):
                canvas.create_text(45+i*(w-50)/4,12,text=label,fill=color,anchor='w',font=('Segoe UI',8))
                points=[(left+r['tick']/max(1,self.tick)*(w-left-20),bottom-r[k]*(bottom-top)) for r in self.history]
                if len(points)>1:canvas.create_line(*[v for p in points for v in p],fill=color,width=2)
            canvas.create_text(w-20,h-8,text=str(self.tick));return
        left, top, bottom = 38, 12, h - 25
        canvas.create_line(left, top, left, bottom, w - 15, bottom, fill="#a3afbf")
        canvas.create_text(left-8, top, text=str(self.model.num_nodos), anchor="e")
        canvas.create_text(left-8, bottom, text="0", anchor="e")
        canvas.create_text(left, h-10, text="0")
        canvas.create_text(w-20, h-10, text=str(self.tick))
        for state, color in COLORES.items():
            points = [(left + row["tick"] / max(1, self.tick) * (w-left-20),
                       bottom - row[state] / self.model.num_nodos * (bottom-top)) for row in self.history]
            if len(points) > 1:
                canvas.create_line(*[v for point in points for v in point], fill=color, width=2)
            else:
                x, y = points[0]
                canvas.create_oval(x-2, y-2, x+2, y+2, fill=color, outline=color)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv", initialfile="ransomworm_historial.csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as output:
                fields = list(dict.fromkeys(["version_modelo",*self.history[0],*self.config,"equipos_json", "politica_json", "propagacion_json", "conocimiento_json", "actividad_json", "config_actividad_json", "defensa_json", "auditoria_defensa_json"]))
                writer = csv.DictWriter(output, fieldnames=fields)
                writer.writeheader()
                writer.writerows({"version_modelo": self.model.VERSION, **row, **self.config,
                                  "equipos_json": json.dumps(self.model.historia[row['tick']]['equipos'], ensure_ascii=False),
                                  "politica_json": json.dumps(self.model.politica, ensure_ascii=False),
                                  "propagacion_json": json.dumps(self.model.propagador.config, ensure_ascii=False),
                                  "conocimiento_json": json.dumps(self.model.historia[row['tick']]['conocimiento'], ensure_ascii=False),
                                  "actividad_json": json.dumps(self.model.historia[row['tick']]['actividad'], ensure_ascii=False),
                                  "config_actividad_json": json.dumps(self.model.actividad.config, ensure_ascii=False),
                                  "defensa_json": json.dumps(self.model.historia[row['tick']]['defensa'], ensure_ascii=False),
                                  "auditoria_defensa_json": json.dumps(self.model.historia[row['tick']]['auditoria_defensa'], ensure_ascii=False)}
                                 for row in self.history)
        except (OSError,ValueError,csv.Error) as error:
            messagebox.showerror("No se pudo exportar", str(error), parent=self.root)
            return
        self.status.set(f"Historial exportado: {path}")

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    SimulacionGUI(root)
    root.mainloop()
