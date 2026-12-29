import secrets
import uuid

from django.conf import settings
from django.db import models

from .reglas.hoja import hoja_nueva

USUARIO = settings.AUTH_USER_MODEL
LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def codigo_nuevo():
    return "".join(secrets.choice(LETRAS) for _ in range(8))


class Partida(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=80)
    codigo = models.CharField(max_length=8, unique=True, default=codigo_nuevo)
    abierta = models.BooleanField(default=True)
    principios = models.TextField(blank=True)
    mapa_activo = models.ForeignKey("Mapa", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    creada = models.DateTimeField(auto_now_add=True)


class Miembro(models.Model):
    GM, JUGADOR = "gm", "jugador"
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="miembros")
    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name="membresias")
    rol = models.CharField(max_length=8, choices=[(GM, "Narrador"), (JUGADOR, "Jugador")], default=JUGADOR)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["partida", "usuario"], name="un_miembro_por_partida"),
            models.UniqueConstraint(fields=["partida"], condition=models.Q(rol="gm"), name="un_gm_por_partida"),
        ]


class Personaje(models.Model):
    """Sin dueño es un personaje del Narrador."""
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="personajes")
    dueno = models.ForeignKey(USUARIO, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    nombre = models.CharField(max_length=80)
    color = models.CharField(max_length=7, default="#b3202c")
    datos = models.JSONField(default=hoja_nueva)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class Mazo(models.Model):
    """Dónde está cada carta de Disciplina del personaje."""
    personaje = models.OneToOneField(Personaje, on_delete=models.CASCADE, related_name="mazo")
    mano = models.JSONField(default=list)
    activas = models.JSONField(default=list)
    reserva = models.JSONField(default=list)


class Mapa(models.Model):
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="mapas")
    nombre = models.CharField(max_length=80)
    imagen = models.BinaryField(null=True, blank=True)
    tipo_imagen = models.CharField(max_length=20, blank=True)
    ancho = models.PositiveIntegerField(default=1600)
    alto = models.PositiveIntegerField(default=1000)
    casilla = models.PositiveIntegerField(default=70)
    cuadricula = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]


class Ficha(models.Model):
    mapa = models.ForeignKey(Mapa, on_delete=models.CASCADE, related_name="fichas")
    personaje = models.ForeignKey(Personaje, null=True, blank=True, on_delete=models.CASCADE, related_name="fichas")
    nombre = models.CharField(max_length=80)
    color = models.CharField(max_length=7, default="#6b6b76")
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    tamano = models.PositiveSmallIntegerField(default=1)
    oculta = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]


class Homebrew(models.Model):
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="homebrew")
    tipo = models.CharField(max_length=12)
    clave = models.CharField(max_length=60)
    datos = models.JSONField()

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["partida", "clave"], name="clave_homebrew_unica")]


class Evento(models.Model):
    """Registro de mesa: tiradas, cartas usadas y chat."""
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="eventos")
    autor = models.ForeignKey(USUARIO, null=True, on_delete=models.SET_NULL, related_name="+")
    personaje = models.ForeignKey(Personaje, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    tipo = models.CharField(max_length=16)
    secreto = models.BooleanField(default=False)
    datos = models.JSONField(default=dict)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class SoloAnadir(models.QuerySet):
    def update(self, **_):
        raise TypeError("La auditoría no se modifica.")

    def delete(self):
        raise TypeError("La auditoría no se borra.")


class Auditoria(models.Model):
    """Quién cambió qué, cuándo, y el valor de antes y después. Solo se añade."""
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="auditoria")
    autor = models.ForeignKey(USUARIO, null=True, on_delete=models.SET_NULL, related_name="+")
    autor_nombre = models.CharField(max_length=150)
    accion = models.CharField(max_length=40)
    objeto = models.CharField(max_length=120)
    personaje_id_ref = models.BigIntegerField(null=True)
    dueno_ref = models.BigIntegerField(null=True)
    cambios = models.JSONField(default=list)
    creado = models.DateTimeField(auto_now_add=True)

    objects = SoloAnadir.as_manager()

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["partida", "-id"])]

    def save(self, *args, **kwargs):
        if self.pk:
            raise TypeError("La auditoría no se modifica.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("La auditoría no se borra.")
