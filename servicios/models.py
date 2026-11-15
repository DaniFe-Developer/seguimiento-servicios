
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Usuario(AbstractUser):
    id_usuario = models.CharField(
        max_length=20,
        primary_key=True,
        verbose_name="Cédula",
    )

    username = models.CharField(
        max_length=150,
        unique=True,
        db_column="usuario",
        verbose_name="Usuario",
    )

    first_name = models.CharField(
        max_length=150,
        blank=True,
        db_column="nombre",
        verbose_name="Nombre",
    )

    last_name = models.CharField(
        max_length=150,
        blank=True,
        db_column="apellido",
        verbose_name="Apellido",
    )

    email = models.EmailField(
        blank=True,
        db_column="correo",
        verbose_name="Correo electrónico",
    )

    area = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Área",
    )

    class TipoUsuario(models.TextChoices):
        ADMINISTRADOR = "0", "Administrador"
        PROJECT_MANAGER = "1", "Project Manager"
        SOPORTE = "2", "Soporte"
        CLIENTE = "3", "Cliente"

    tipo_usuario = models.CharField(
        max_length=20,
        choices=TipoUsuario.choices,
        default=TipoUsuario.CLIENTE,
        verbose_name="Tipo de usuario",
    )

    class Meta:
        db_table = "usuario"
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return f"{self.id_usuario} - {self.username}"


class Servicio(models.Model):

    class Fase(models.TextChoices):
        VIABILIDAD = "VIABILIDAD", "Viabilidad"
        CONSTRUCCION = "CONSTRUCCION", "Construcción UK"
        EQUIPOS = "EQUIPOS", "Equipos"
        MIGRACION = "MIGRACION", "Migración"
        ENTREGA = "ENTREGA", "Entrega"
        FINALIZADO = "FINALIZADO", "Finalizado"

    class Estado(models.TextChoices):
        ACTIVO = "ACTIVO", "Activo"
        FINALIZADO = "FINALIZADO", "Finalizado"
        CANCELADO = "CANCELADO", "Cancelado"

    circuito = models.CharField(
        max_length=100,
        primary_key=True,
        verbose_name="Circuito",
    )

    fase_actual = models.CharField(
        max_length=20,
        choices=Fase.choices,
        default=Fase.VIABILIDAD,
    )

    porcentaje_avance = models.PositiveSmallIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    estado_servicio = models.CharField(
        max_length=15,
        choices=Estado.choices,
        default=Estado.ACTIVO,
    )

    fecha_cancelacion = models.DateTimeField(
        null=True,
        blank=True,
    )

    motivo_cancelacion = models.TextField(blank=True)

    fecha_finalizacion = models.DateTimeField(
        null=True,
        blank=True,
    )

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "servicio"
        verbose_name = "Servicio"
        verbose_name_plural = "Servicios"

    def __str__(self):
        return self.circuito


class Viabilidad(models.Model):
    circuito = models.OneToOneField(
        Servicio,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="circuito",
        related_name="viabilidad",
    )

    nit = models.CharField(max_length=30)
    cliente = models.CharField(max_length=200)
    servicio = models.CharField(max_length=150)
    sede = models.CharField(max_length=200)
    departamento = models.CharField(max_length=100)
    ciudad = models.CharField(max_length=100)
    direccion = models.CharField(max_length=250)
    ancho_banda = models.CharField(max_length=50)
    tecnologia = models.CharField(max_length=100)
    proveedor = models.CharField(max_length=150)
    contratista = models.CharField(max_length=150, blank=True)

    fecha_viabilidad = models.DateField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "viabilidad"
        verbose_name = "Viabilidad"
        verbose_name_plural = "Viabilidades"

    def __str__(self):
        return str(self.circuito_id)


class Construccion(models.Model):
    circuito = models.OneToOneField(
        Servicio,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="circuito",
        related_name="construccion",
    )

    nodo_a = models.CharField(max_length=100, blank=True)
    odf_externo = models.CharField(max_length=100, blank=True)
    posiciones_externas = models.CharField(max_length=100, blank=True)

    nodo_b = models.CharField(max_length=100, blank=True)
    odf_interno = models.CharField(max_length=100, blank=True)
    posiciones_internas = models.CharField(max_length=100, blank=True)

    fecha_construccion = models.DateField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "construccion"
        verbose_name = "Construcción UK"
        verbose_name_plural = "Construcciones UK"

    def __str__(self):
        return str(self.circuito_id)


class Equipos(models.Model):
    circuito = models.OneToOneField(
        Servicio,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="circuito",
        related_name="equipos",
    )

    # CAPA 2: acceso y conectividad
    olt = models.CharField(max_length=100, blank=True)
    ip_olt = models.CharField(max_length=45, blank=True)
    puerto_olt = models.CharField(max_length=100, blank=True)
    vlan_olt = models.CharField(max_length=50, blank=True)
    cai = models.CharField(max_length=100, blank=True)
    cto = models.CharField(max_length=100, blank=True)
    tx = models.CharField(max_length=100, blank=True)
    idu = models.CharField(max_length=100, blank=True)
    odu = models.CharField(max_length=100, blank=True)

    # CAPA 3: direccionamiento y red
    vprn = models.CharField(max_length=100, blank=True)
    nombre_pe = models.CharField(max_length=100, blank=True)
    ip_pe = models.CharField(max_length=45, blank=True)
    ip_red = models.CharField(max_length=100, blank=True)
    ip_cpe = models.CharField(max_length=45, blank=True)
    ip_wan = models.CharField(max_length=45, blank=True)
    sap = models.CharField(max_length=100, blank=True)
    interface = models.CharField(max_length=100, blank=True)
    vlan = models.CharField(max_length=50, blank=True)
    ip_publica = models.CharField(max_length=45, blank=True)
    loopback = models.CharField(max_length=45, blank=True)
    lan = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "equipos"
        verbose_name = "Equipos"
        verbose_name_plural = "Equipos"

    def __str__(self):
        return str(self.circuito_id)


class Migracion(models.Model):
    circuito = models.OneToOneField(
        Servicio,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="circuito",
        related_name="migracion",
    )

    implantador = models.CharField(max_length=150, blank=True)
    cgp_pm = models.CharField(max_length=150, blank=True)
    pm_lider = models.CharField(max_length=150, blank=True)
    equipo = models.CharField(max_length=150, blank=True)
    serial = models.CharField(max_length=150, blank=True)
    linea = models.CharField(max_length=100, blank=True)
    adicionales = models.TextField(blank=True)
    plantilla_txt = models.TextField(blank=True)

    fecha_migracion = models.DateField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "migracion"
        verbose_name = "Migración"
        verbose_name_plural = "Migraciones"

    def __str__(self):
        return str(self.circuito_id)


class Entrega(models.Model):
    circuito = models.OneToOneField(
        Servicio,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="circuito",
        related_name="entrega",
    )

    cliente_remoto = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Nombre del contacto remoto",
    )

    cliente_sitio = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Nombre de la persona en sitio",
    )

    cedula_cliente_sitio = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Cédula de la persona en sitio",
    )

    # No se agrega telefono_cliente_sitio.
    # El recordatorio de contacto está en los formularios
    # de actualización de Viabilidad y Construcción.

    class Meta:
        db_table = "entrega"
        verbose_name = "Entrega"
        verbose_name_plural = "Entregas"

    def __str__(self):
        return str(self.circuito_id)


class ActualizacionViabilidad(models.Model):

    class TipoActualizacion(models.TextChoices):
        AVANCE = "AVANCE", "Avance"
        BLOQUEO = "BLOQUEO", "Bloqueo o inconveniente"
        SOLICITUD = "SOLICITUD", "Solicitud de información"

    class EstadoActividad(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_PROCESO = "EN_PROCESO", "En proceso"
        COMPLETADA = "COMPLETADA", "Completada"

    class Visibilidad(models.TextChoices):
        CLIENTE = "CLIENTE", "Visible para el cliente"
        INTERNA = "INTERNA", "Uso interno"

    id_actualizacion_viabilidad = models.BigAutoField(
        primary_key=True,
    )

    circuito = models.ForeignKey(
        Servicio,
        on_delete=models.CASCADE,
        db_column="circuito",
        related_name="actualizaciones_viabilidad",
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="actualizaciones_viabilidad",
    )

    fecha_hora = models.DateTimeField(auto_now_add=True)

    tipo_actualizacion = models.CharField(
        max_length=20,
        choices=TipoActualizacion.choices,
    )

    estado_actividad = models.CharField(
        max_length=20,
        choices=EstadoActividad.choices,
        default=EstadoActividad.PENDIENTE,
    )

    descripcion = models.TextField()
    motivo_bloqueo = models.TextField(blank=True)
    proxima_accion = models.TextField(blank=True)
    responsable_accion = models.CharField(max_length=150, blank=True)

    visibilidad = models.CharField(
        max_length=10,
        choices=Visibilidad.choices,
        default=Visibilidad.INTERNA,
    )

    class Meta:
        db_table = "actualizacion_viabilidad"
        ordering = ["-fecha_hora"]
        verbose_name = "Actualización de viabilidad"
        verbose_name_plural = "Actualizaciones de viabilidad"

    def __str__(self):
        return f"{self.circuito_id} - {self.fecha_hora}"


class ActualizacionConstruccion(models.Model):

    class TipoActualizacion(models.TextChoices):
        AVANCE = "AVANCE", "Avance"
        BLOQUEO = "BLOQUEO", "Bloqueo o inconveniente"
        SOLICITUD = "SOLICITUD", "Solicitud de información"

    class EstadoActividad(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_PROCESO = "EN_PROCESO", "En proceso"
        COMPLETADA = "COMPLETADA", "Completada"

    class Visibilidad(models.TextChoices):
        CLIENTE = "CLIENTE", "Visible para el cliente"
        INTERNA = "INTERNA", "Uso interno"

    id_actualizacion_construccion = models.BigAutoField(
        primary_key=True,
    )

    circuito = models.ForeignKey(
        Servicio,
        on_delete=models.CASCADE,
        db_column="circuito",
        related_name="actualizaciones_construccion",
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="actualizaciones_construccion",
    )

    fecha_hora = models.DateTimeField(auto_now_add=True)

    tipo_actualizacion = models.CharField(
        max_length=20,
        choices=TipoActualizacion.choices,
    )

    estado_actividad = models.CharField(
        max_length=20,
        choices=EstadoActividad.choices,
        default=EstadoActividad.PENDIENTE,
    )

    descripcion = models.TextField()
    motivo_bloqueo = models.TextField(blank=True)
    proxima_accion = models.TextField(blank=True)
    responsable_accion = models.CharField(max_length=150, blank=True)

    visibilidad = models.CharField(
        max_length=10,
        choices=Visibilidad.choices,
        default=Visibilidad.INTERNA,
    )

    class Meta:
        db_table = "actualizacion_construccion"
        ordering = ["-fecha_hora"]
        verbose_name = "Actualización de construcción"
        verbose_name_plural = "Actualizaciones de construcción"

    def __str__(self):
        return f"{self.circuito_id} - {self.fecha_hora}"
