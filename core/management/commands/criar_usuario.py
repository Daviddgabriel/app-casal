from getpass import getpass

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Cria um dos dois usuários do casal."

    def add_arguments(self, parser):
        parser.add_argument("login")
        parser.add_argument("nome")
        parser.add_argument("--senha", help="só para testes; sem ela a senha é pedida")

    def handle(self, login, nome, senha=None, **opts):
        User = get_user_model()
        if User.objects.filter(is_active=True).count() >= 2:
            raise CommandError("Já existem 2 usuários ativos; o app é só para o casal.")
        if User.objects.filter(username=login).exists():
            raise CommandError(f"O login '{login}' já existe.")
        if senha is None:
            senha = getpass("Senha: ")
            if senha != getpass("Repita a senha: "):
                raise CommandError("As senhas não conferem.")
        if not senha:
            raise CommandError("Senha vazia.")
        User.objects.create_user(login, password=senha, first_name=nome)
        self.stdout.write(f"Usuário '{login}' criado.")
