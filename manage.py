#!/usr/bin/env python
"""Utilitário de linha de comando do Django para o projeto Doaê."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "doae.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Não foi possível importar o Django. Ele está instalado e o "
            "ambiente virtual está ativado? Rode: pip install -r requirements.txt"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
