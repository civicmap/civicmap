"""Comenzi CLI: flask --app app create-admin <email>."""

import click
from sqlalchemy.exc import IntegrityError

from .auth import credentials_problem, name_problem
from .extensions import db
from .models import ROLE_ADMIN, User


def register(app):
    @app.cli.command("create-admin")
    @click.argument("email")
    @click.option("--name", prompt="Nume")
    @click.password_option("--password", prompt="Parola", confirmation_prompt="Repetați parola")
    def create_admin(email, name, password):
        """Creează un cont de administrator."""
        email = email.strip().lower()
        name = name.strip()
        problem = name_problem(name) or credentials_problem(email, password)
        if problem:
            raise click.ClickException(problem)
        user = User(name=name, email=email, role=ROLE_ADMIN)
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            raise click.ClickException("Există deja un cont cu acest email.")
        click.echo(f"Administrator creat: {email}")
