from django.db import models
from django.db.models import F, Q
from apps.core.models import TimeStampedModel
from apps.instituciones.models import Institucion
from .catalogos_fijos import CanalAtencion, TipoCobro, TipoDependencia
from .categoria import CategoriaTramite


class TipoTramite(TimeStampedModel):
    class TipoCobroCodigo:
        GRATUITO = "GRATUITO"
        ARANCEL_FIJO_DIVISA = "ARANCEL_FIJO_DIVISA"
        ARANCEL_POR_FOLIO = "ARANCEL_POR_FOLIO"
        EXONERADO_CONDICIONAL = "EXONERADO_CONDICIONAL"

    TipoCobro = TipoCobroCodigo

    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    categoria = models.ForeignKey(
        CategoriaTramite,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    titulo = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    descripcion_corta = models.TextField()
    tiempo_estimado = models.CharField(max_length=80)
    tipo_cobro = models.ForeignKey(
        "tramites.TipoCobro",
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    monto_base_usd = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    costo_base = models.CharField(max_length=80, default="Exonerado")
    vigencia = models.CharField(max_length=80)
    canal = models.ForeignKey(
        CanalAtencion,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    requiere_cita = models.BooleanField(default=True)
    edad_minima = models.PositiveSmallIntegerField(default=0)
    requiere_mayoria_edad = models.BooleanField(default=False)
    permite_autorizacion_notariada = models.BooleanField(default=False)
    es_evento_vida = models.BooleanField(default=False)
    es_recuperacion = models.BooleanField(default=False)
    tags_busqueda = models.TextField(blank=True, default="")
    version = models.CharField(max_length=20, default="v1.0")
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"catalogo"."tipo_tramites"'
        ordering = ["titulo"]

    def __str__(self) -> str:
        return f"{self.institucion.siglas} - {self.titulo} ({self.version})"


class DependenciaTramiteDAG(TimeStampedModel):
    """Grafo Acíclico Dirigido (DAG) de prerrequisitos interinstitucionales."""

    class TipoDependenciaCodigo:
        OBLIGATORIO = "OBLIGATORIO"
        CONDICIONAL = "CONDICIONAL"

    TipoDependencia = TipoDependenciaCodigo

    tramite_origen = models.ForeignKey(
        TipoTramite,
        on_delete=models.CASCADE,
        related_name="prerrequisitos_dag",
    )
    tramite_prerrequisito = models.ForeignKey(
        TipoTramite,
        on_delete=models.CASCADE,
        related_name="habilita_tramites_dag",
    )
    tipo_dependencia = models.ForeignKey(
        "tramites.TipoDependencia",
        on_delete=models.PROTECT,
        related_name="dependencias_dag",
    )
    descripcion = models.CharField(max_length=240, blank=True, default="")
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"catalogo"."cat_dependencias_grafo_dag"'
        constraints = [
            models.CheckConstraint(
                condition=~Q(tramite_origen=F("tramite_prerrequisito")),
                name="chk_dag_no_autociclo",
            ),
            models.UniqueConstraint(
                fields=["tramite_origen", "tramite_prerrequisito"],
                name="uq_dag_arista",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.tramite_origen.slug} -> requiere -> {self.tramite_prerrequisito.slug}"
