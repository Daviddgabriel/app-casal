from django.db import migrations

NOMES = ["Mercado", "Transporte", "Lazer", "Saúde", "Casa", "Assinaturas", "Renda", "Outros"]


def criar(apps, schema_editor):
    Categoria = apps.get_model("financas", "Categoria")
    for n in NOMES:
        Categoria.objects.get_or_create(nome=n)


class Migration(migrations.Migration):
    dependencies = [("financas", "0001_initial")]
    operations = [migrations.RunPython(criar, migrations.RunPython.noop)]
