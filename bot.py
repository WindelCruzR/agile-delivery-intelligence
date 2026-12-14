"""
Bot simulador de NovaMart.
Simula un dia de trabajo del equipo en Jira: empieza tickets del sprint
activo y termina otros. Los tickets con dependencia externa a veces se
quedan atascados, como en la vida real.

Lee la conexion a Jira desde variables de entorno (en GitHub van como Secrets):
    JIRA_SITE   ej. https://novamartwin.atlassian.net
    JIRA_EMAIL  tu correo de Atlassian
    JIRA_TOKEN  tu token de API
"""

import os
import random

import requests
from requests.auth import HTTPBasicAuth

SITIO = os.environ["JIRA_SITE"].rstrip("/")
llave = HTTPBasicAuth(os.environ["JIRA_EMAIL"], os.environ["JIRA_TOKEN"])
ENCABEZADOS = {"Accept": "application/json"}

EMPEZAR_POR_DIA = 3
TERMINAR_POR_DIA = 5
PROB_ATASCO_PROVEEDOR = 0.7


def buscar(jql):
    r = requests.get(f"{SITIO}/rest/api/3/search/jql",
                     params={"jql": jql, "maxResults": 50, "fields": "labels"},
                     auth=llave, headers=ENCABEZADOS)
    if r.status_code != 200:
        raise SystemExit(f"Error buscando en Jira ({r.status_code}): {r.text[:300]}")
    return r.json()["issues"]


def mover(jql, destino, cantidad):
    tickets = buscar(jql)
    if not tickets:
        print("   No hay tickets para mover")
        return

    elegidos = random.sample(tickets, min(cantidad, len(tickets)))
    for t in elegidos:
        clave = t["key"]
        etiquetas = t["fields"].get("labels") or []

        if (destino == "done" and "external-dependency" in etiquetas
                and random.random() < PROB_ATASCO_PROVEEDOR):
            print("   ⏳", clave, "sigue esperando al proveedor externo")
            continue

        caminos = requests.get(f"{SITIO}/rest/api/3/issue/{clave}/transitions",
                               auth=llave, headers=ENCABEZADOS).json()["transitions"]
        camino = [c for c in caminos if c["to"]["statusCategory"]["key"] == destino]
        if camino:
            r = requests.post(f"{SITIO}/rest/api/3/issue/{clave}/transitions",
                              json={"transition": {"id": camino[0]["id"]}}, auth=llave)
            if r.status_code == 204:
                print("   🤖", clave, "→", camino[0]["to"]["name"])
            else:
                print("   ⚠️ No pude mover", clave, f"({r.status_code})")


def dia_de_trabajo():
    print("☀️ Empieza el día en NovaMart")
    print("Terminando trabajo:")
    mover("project = NOVA AND sprint in openSprints() AND statusCategory = 'In Progress'",
          "done", TERMINAR_POR_DIA)
    print("Empezando trabajo nuevo:")
    mover("project = NOVA AND sprint in openSprints() AND statusCategory = 'To Do'",
          "indeterminate", EMPEZAR_POR_DIA)
    print("🌙 Fin del día")


if __name__ == "__main__":
    dia_de_trabajo()



if __name__ == "__main__":
    dia_de_trabajo()
