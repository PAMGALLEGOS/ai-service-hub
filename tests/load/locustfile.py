"""Prueba de carga: 10 usuarios concurrentes. Ejecutar:
locust -f tests/load/locustfile.py --headless -u 10 -r 2 -t 60s --host https://<url-cloud-run> --csv reports/load
Mezcla realista: consultas de tickets y salud (lecturas) + solicitudes nuevas con IA (escrituras)."""
import random

from locust import HttpUser, between, task

QUERIES = [
    "¿Qué días se paga la nómina?", "Necesito una constancia salarial para el banco",
    "La VPN me marca error de certificado", "¿Cómo genero mi carta laboral?",
    "Olvidé mi contraseña del portal", "¿Cuándo se pagan las horas extra?",
]


class Employee(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        email = random.choice(["laura.empleado@servicehub.demo", "carlos.empleado@servicehub.demo"])
        self.client.post("/api/v1/auth/login", json={"email": email, "password": "SoloLocal-Demo1"})

    @task(4)
    def my_tickets(self):
        self.client.get("/api/v1/tickets")

    @task(2)
    def health(self):
        self.client.get("/api/v1/health")

    @task(1)
    def new_request(self):
        self.client.post("/api/v1/query", json={"text": random.choice(QUERIES)}, name="/api/v1/query")
