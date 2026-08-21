"""Locust distributed load testing script for Food Ordering AI Agent."""

import uuid
from locust import HttpUser, task, between


class FoodOrderingUser(HttpUser):
    """Simulates realistic customer traffic on API endpoints."""
    wait_time = between(1, 3)

    def on_start(self):
        """Initializes user session."""
        self.session_id = f"locust_user_{uuid.uuid4().hex[:8]}"

    @task(3)
    def view_menu(self):
        """Fetches active menu."""
        self.client.get("/api/v1/menu")

    @task(2)
    def view_cart(self):
        """Checks cart."""
        self.client.get("/api/v1/cart")

    @task(1)
    def health_check(self):
        """Monitors health endpoint."""
        self.client.get("/health/ready")
