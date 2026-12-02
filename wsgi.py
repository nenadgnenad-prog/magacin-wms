"""WSGI entry point for hosted deployments."""
from app import app, pokreni_servise

pokreni_servise()
