import mesa
import networkx as nx

class ComputadoraAgent(mesa.Agent):
    def __init__(self, model):
        super().__init__(model)
        self.state = "SANO"
        self.infection_timer = 0
        self.tiempo_t = 3  # Ciclos T antes de pasar a Bloqueado

    def step(self):
        # 1. Sano -> Vulnerable
        if self.state == "SANO":
            if self.random.random() < self.model.prob_vulnerabilidad:
                self.state = "VULNERABLE"

        # 2. Vulnerable -> Infectado
        elif self.state == "VULNERABLE":
            # Obtenemos las PCs vecinas conectadas al mismo switch
            vecinos = self.model.grid.get_neighbors(self.pos, include_center=False)
            vecinos_infectados = [v for v in vecinos if v.state == "INFECTADO"]

            # Si al menos un vecino está infectado, evalúa si el ataque tiene éxito
            if vecinos_infectados and self.random.random() < self.model.prob_infeccion:
                self.state = "INFECTADO"
                self.infection_timer = 0

        # 3. Infectado -> Cuarentena o Bloqueado
        elif self.state == "INFECTADO":
            self.infection_timer += 1
            if self.random.random() < self.model.prob_defensa_it:
                self.state = "CUARENTENA"
            elif self.infection_timer >= self.tiempo_t:
                self.state = "BLOQUEADO"

        # 4. Cuarentena -> Sano
        elif self.state == "CUARENTENA":
            self.state = "SANO"
            self.infection_timer = 0

        # 5. Bloqueado (Estado final)
        elif self.state == "BLOQUEADO":
            pass


class RedSimpleMVP(mesa.Model):
    def __init__(self, seed=42):
        super().__init__(seed=seed)
        self.num_nodos = 5

        # Probabilidades de transición del diagrama
        self.prob_vulnerabilidad = 0.40  # Alta para ver cambios rápido en 5 nodos
        self.prob_infeccion = 0.60       # Probabilidad de que el gusano salte por el switch
        self.prob_defensa_it = 0.20      # Probabilidad de que IT lo mande a cuarentena

        # Topología: 5 computadoras conectadas al mismo Switch (todas se ven con todas)
        self.G = nx.complete_graph(self.num_nodos)
        self.grid = mesa.space.NetworkGrid(self.G)

        # Crear las 5 computadoras y ubicarlas en los nodos 0 al 4
        for node_id in self.G.nodes():
            pc = ComputadoraAgent(self)
            self.grid.place_agent(pc, node_id)

        # Configuramos el escenario inicial para la prueba:
        # - PC 0: Arranca INFECTADA (Paciente cero)
        # - PC 1 y PC 2: Arrancan VULNERABLES (para ver el contagio inmediato)
        # - PC 3 y PC 4: Arrancan SANAS
        agentes = list(self.agents)
        agentes[0].state = "INFECTADO"
        agentes[1].state = "VULNERABLE"
        agentes[2].state = "VULNERABLE"

    def step(self):
        self.agents.shuffle_do("step")


# --- PRUEBA DEL MVP ---
if __name__ == "__main__":
    modelo = RedSimpleMVP()

    print("Estado inicial de las 5 PCs en el Switch:")
    estados_init = [f"PC-{a.pos}: {a.state}" for a in modelo.agents]
    print(" | ".join(estados_init))
    print("-" * 80)

    # Corremos 10 ciclos de tiempo (ticks)
    for tick in range(1, 11):
        modelo.step()
        estados_actuales = [f"PC-{a.pos}: {a.state:<10}" for a in modelo.agents]
        print(f"Tick {tick:2d} -> " + " | ".join(estados_actuales))