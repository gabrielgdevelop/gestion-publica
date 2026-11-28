from decimal import Decimal
from django.db import models
from django.db.models import F, Q
from apps.core.models import Moneda, TimeStampedModel
from apps.instituciones.models import Institucion
from .catalogos_fijos import (
    CanalAtencion,
    ClasificacionTramite,
    PoliticaEdad,
    TiempoEstimado,
    TipoCobro,
    TipoDependencia,
    VigenciaTramite,
)
from .categoria import CategoriaTramite


class TipoTramite(TimeStampedModel):
    """Tabla núcleo de trámites normalizada en 3FN (mayoría Foreign Keys a tablas fijas).

    - Todos los aranceles de catálogo están fijados en divisa (`moneda_base` = USD).
    - `costo_base` se calcula dinámicamente en `@property` (cero texto redundante en BD).
    - Elegibilidad etaria delegada a `politica_edad` y flujo a `clasificacion`.
    """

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
    tipo_cobro = models.ForeignKey(
        "tramites.TipoCobro",
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    moneda_base = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    canal = models.ForeignKey(
        CanalAtencion,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    vigencia = models.ForeignKey(
        VigenciaTramite,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    tiempo_estimado = models.ForeignKey(
        TiempoEstimado,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    politica_edad = models.ForeignKey(
        PoliticaEdad,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    clasificacion = models.ForeignKey(
        ClasificacionTramite,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    titulo = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    descripcion_corta = models.TextField()
    monto_base_usd = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    requiere_cita = models.BooleanField(default=True)
    version = models.CharField(max_length=20, default="v1.0")
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"catalogo"."tipo_tramites"'
        ordering = ["titulo"]

    @property
    def costo_base(self) -> str:
        if not self.monto_base_usd or self.monto_base_usd <= Decimal("0"):
            return "Gratuito"
        simb = self.moneda_base.simbolo if self.moneda_base_id else "$"
        entero = self.monto_base_usd == self.monto_base_usd.to_integral_value()
        monto_txt = f"{int(self.monto_base_usd)}" if entero else f"{self.monto_base_usd:.2f}"
        return f"{simb}{monto_txt} (tasa BCV)"

    @property
    def edad_minima(self) -> int:
        return self.politica_edad.edad_minima

    @property
    def requiere_mayoria_edad(self) -> bool:
        return self.politica_edad.requiere_mayoria_edad

    @property
    def permite_autorizacion_notariada(self) -> bool:
        return self.politica_edad.permite_autorizacion_notariada

    @property
    def es_evento_vida(self) -> bool:
        return self.clasificacion.codigo in ("EVENTO_VIDA", "EVENTO_VIDA_RECUPERACION")

    @property
    def es_recuperacion(self) -> bool:
        return self.clasificacion.codigo in ("RECUPERACION", "EVENTO_VIDA_RECUPERACION")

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
