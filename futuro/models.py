from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.acesso import visiveis
from core.models import Conteudo, Visibilidade
from metas.models import Meta
from projetos.models import Projeto


def elegiveis(modelo, visibilidade, dono):
    """Metas/projetos que um plano com essa visibilidade e esse dono pode ligar/mostrar:
    pessoal -> os visíveis ao dono; casal/casa -> só os de casal/casa (nunca os pessoais)."""
    if visibilidade == Visibilidade.PESSOAL:
        return visiveis(modelo.objects.all(), dono)
    return modelo.objects.filter(visibilidade__in=[Visibilidade.CASAL, Visibilidade.CASA])


class Plano(Conteudo):
    titulo = models.CharField(max_length=200)
    ano = models.PositiveSmallIntegerField(validators=[MinValueValidator(2000), MaxValueValidator(2100)])
    descricao = models.CharField(max_length=300, blank=True)
    meta = models.ForeignKey(Meta, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    projeto = models.ForeignKey(Projeto, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def meta_ligada(self):
        """A meta só vale se continua elegível (checado na leitura, não só ao salvar)."""
        return elegiveis(Meta, self.visibilidade, self.dono).filter(pk=self.meta_id).first() if self.meta_id else None

    def projeto_ligado(self):
        return elegiveis(Projeto, self.visibilidade, self.dono).filter(pk=self.projeto_id).first() if self.projeto_id else None


def plano_do_parametro(request):
    """Plano de ?plano=<id> se existe e o usuário o vê; senão None (sem 404)."""
    pk = request.GET.get("plano", "")
    return visiveis(Plano.objects.all(), request.user).filter(pk=int(pk)).first() if pk.isdigit() else None


def ligar_ao_plano(request, obj, campo):
    """Liga obj (Meta/Projeto recém-salvo) ao plano do parâmetro, se elegível. True se ligou."""
    plano = plano_do_parametro(request)
    if plano is None or not elegiveis(type(obj), plano.visibilidade, plano.dono).filter(pk=obj.pk).exists():
        return False
    setattr(plano, campo, obj)
    plano.save()
    return True


def inicial_do_plano(request):
    plano = plano_do_parametro(request)
    return {"visibilidade": plano.visibilidade} if plano else {}
