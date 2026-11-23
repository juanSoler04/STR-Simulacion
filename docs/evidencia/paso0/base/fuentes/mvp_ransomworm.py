import mesa
from topologia import crear_red_sencilla

class RedSimpleMVP(mesa.Model):
    def __init__(self, seed=42, num_nodos=5, prob_vulnerabilidad=0.40,
                 prob_infeccion=0.60, prob_defensa_it=0.20, tiempo_t=3):
        if not isinstance(num_nodos, int) or not 3 <= num_nodos <= 100:
            raise ValueError("La cantidad de equipos debe estar entre 3 y 100.")
        if any(not 0 <= p <= 1 for p in
               (prob_vulnerabilidad, prob_infeccion, prob_defensa_it)):
            raise ValueError("Las probabilidades deben estar entre 0 y 1.")
        if not isinstance(tiempo_t, int) or tiempo_t < 1:
            raise ValueError("El tiempo hasta el bloqueo debe ser un entero positivo.")
        super().__init__(seed=seed)
        self.num_nodos = num_nodos

        # Probabilidades de transición del diagrama
        self.prob_vulnerabilidad = prob_vulnerabilidad
        self.prob_infeccion = prob_infeccion
        self.prob_defensa_it = prob_defensa_it

        self.G, self.grid, self.switches, self.routers = crear_red_sencilla(
            self, num_computadoras=num_nodos, tiempo_t=tiempo_t)

        # Configuramos el escenario inicial para la prueba:
        # - PC 0: Arranca INFECTADA (Paciente cero)
        # - PC 1 y PC 2: Arrancan VULNERABLES (para ver el contagio inmediato)
        # - Las demás computadoras arrancan SANAS.
        agentes = list(self.agents)
        agentes[0].state = "INFECTADO"
        agentes[1].state = "VULNERABLE"
        agentes[2].state = "VULNERABLE"

    def computadoras_alcanzables(self, origen):
        """Recorre infraestructura activa; las computadoras no reenvían tráfico."""
        if not self.G.nodes[origen].get("activo", True):
            return []
        pendientes = [origen]
        visitados = {origen}
        destinos = []
        while pendientes:
            actual = pendientes.pop()
            for vecino in self.G.neighbors(actual):
                if vecino in visitados:
                    continue
                if not self.G.edges[actual, vecino].get("activo", True):
                    continue
                if not self.G.nodes[vecino].get("activo", True):
                    continue
                visitados.add(vecino)
                if self.G.nodes[vecino]["tipo"] == "computadora":
                    destinos.extend(self.grid.get_cell_list_contents([vecino]))
                else:
                    pendientes.append(vecino)
        return destinos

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
