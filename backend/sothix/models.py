"""Modelo de datos de SothiX (3FN). De aquí salen las migraciones, el diagrama ER y el diccionario."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Survey(Base):
    """Telescopio o proyecto de observación del que proceden los datos (ZTF y Rubin)."""
    __tablename__ = "survey"
    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    broker: Mapped[str] = mapped_column(String(40))
    license: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)


class Band(Base):
    """Filtro fotométrico de un survey: la «g» de ZTF y la «g» de Rubin son filtros físicos distintos."""
    __tablename__ = "band"
    __table_args__ = (UniqueConstraint("survey_id", "name", name="uq_band_survey_name"),)
    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)  # fid de ZTF (1-3); 11-16 para Rubin
    survey_id: Mapped[int] = mapped_column(ForeignKey("survey.id"))
    name: Mapped[str] = mapped_column(String(8))
    wavelength_nm: Mapped[int] = mapped_column(SmallInteger)


class ClassLabel(Base):
    """Clase astronómica de una taxonomía (stamp_classifier o lc_classifier)."""
    __tablename__ = "class_label"
    __table_args__ = (UniqueConstraint("taxonomy", "name"),)
    id: Mapped[int] = mapped_column(SmallInteger, Identity(), primary_key=True)
    taxonomy: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(40))


class AstroObject(Base):
    """Fuente astronómica agrupada por el broker (un objeto = varias detecciones)."""
    __tablename__ = "astro_object"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    oid: Mapped[str] = mapped_column(String(20), unique=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("survey.id"))
    ra_deg: Mapped[float] = mapped_column(Float)
    dec_deg: Mapped[float] = mapped_column(Float)
    first_mjd: Mapped[float] = mapped_column(Float)
    last_mjd: Mapped[float] = mapped_column(Float)
    n_det: Mapped[int] = mapped_column(Integer)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    detections: Mapped[list[Detection]] = relationship(back_populates="object")
    __table_args__ = (
        CheckConstraint("ra_deg >= 0 AND ra_deg < 360", name="ck_ra"),
        CheckConstraint("dec_deg BETWEEN -90 AND 90", name="ck_dec"),
        Index("ix_object_last_mjd", "last_mjd"),
    )


class Detection(Base):
    """Medición individual (una alerta) de un objeto."""
    __tablename__ = "detection"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    object_id: Mapped[int] = mapped_column(ForeignKey("astro_object.id", ondelete="CASCADE"))
    candid: Mapped[int] = mapped_column(BigInteger, unique=True)
    band_id: Mapped[int] = mapped_column(ForeignKey("band.id"))
    mjd: Mapped[float] = mapped_column(Float)
    mag: Mapped[float | None] = mapped_column(Float)
    mag_err: Mapped[float | None] = mapped_column(Float)
    broker_rb: Mapped[float | None] = mapped_column(Float)  # puntaje real/falso del survey
    is_diff_positive: Mapped[bool] = mapped_column(Boolean)
    object: Mapped[AstroObject] = relationship(back_populates="detections")
    __table_args__ = (Index("ix_detection_object_mjd", "object_id", "mjd"),)


class Stamp(Base):
    """Recorte de 63x63 píxeles (FITS comprimido) de una detección."""
    __tablename__ = "stamp"
    __table_args__ = (
        UniqueConstraint("detection_id", "kind"),
        CheckConstraint("kind IN ('science','template','difference')", name="ck_stamp_kind"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    detection_id: Mapped[int] = mapped_column(ForeignKey("detection.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(12))
    fits_gz: Mapped[bytes] = mapped_column(LargeBinary)


class BrokerClassification(Base):
    """Clase que un clasificador del broker asigna a un objeto (no es verdad de campo)."""
    __tablename__ = "broker_classification"
    __table_args__ = (UniqueConstraint("object_id", "classifier", "class_id"),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    object_id: Mapped[int] = mapped_column(ForeignKey("astro_object.id", ondelete="CASCADE"))
    classifier: Mapped[str] = mapped_column(String(60))
    class_id: Mapped[int] = mapped_column(ForeignKey("class_label.id"))
    probability: Mapped[float] = mapped_column(Float)
    ranking: Mapped[int] = mapped_column(SmallInteger)


class DatasetSplit(Base):
    """Partición entrenamiento/validación/prueba de cada objeto, por tarea."""
    __tablename__ = "dataset_split"
    __table_args__ = (
        CheckConstraint("split IN ('train','val','test')", name="ck_split"),
        CheckConstraint("task IN ('vision','curvas','anomalias','vision_rubin')", name="ck_task"),
    )
    object_id: Mapped[int] = mapped_column(
        ForeignKey("astro_object.id", ondelete="CASCADE"), primary_key=True)
    task: Mapped[str] = mapped_column(String(12), primary_key=True)
    split: Mapped[str] = mapped_column(String(5))
    label: Mapped[str] = mapped_column(String(40))


class MLModel(Base):
    """Modelo entrenado, con sus métricas medidas (ficha del modelo)."""
    __tablename__ = "ml_model"
    __table_args__ = (UniqueConstraint("name", "version"),)
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    version: Mapped[str] = mapped_column(String(20))
    task: Mapped[str] = mapped_column(String(12))
    is_baseline: Mapped[bool] = mapped_column(Boolean, default=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    metrics: Mapped[dict] = mapped_column(JSON)
    params: Mapped[dict] = mapped_column(JSON)


class Prediction(Base):
    """Salida de un modelo para un objeto."""
    __tablename__ = "prediction"
    __table_args__ = (UniqueConstraint("object_id", "model_id"),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    object_id: Mapped[int] = mapped_column(ForeignKey("astro_object.id", ondelete="CASCADE"))
    model_id: Mapped[int] = mapped_column(ForeignKey("ml_model.id", ondelete="CASCADE"))
    label: Mapped[str | None] = mapped_column(String(40))
    score: Mapped[float] = mapped_column(Float)
    explanation: Mapped[dict | None] = mapped_column(JSON)


class Candidate(Base):
    """Objeto raro preparado para revisión humana. Nunca se envía a catálogos oficiales."""
    __tablename__ = "candidate"
    __table_args__ = (
        UniqueConstraint("object_id"),
        CheckConstraint("status IN ('pendiente','revisado','descartado')", name="ck_status"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    object_id: Mapped[int] = mapped_column(ForeignKey("astro_object.id", ondelete="CASCADE"))
    priority: Mapped[float] = mapped_column(Float)
    anomaly_score: Mapped[float] = mapped_column(Float)
    p_real: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12), default="pendiente")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Observatory(Base):
    """Sitio de observación en México."""
    __tablename__ = "observatory"
    id: Mapped[int] = mapped_column(SmallInteger, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    lat_deg: Mapped[float] = mapped_column(Float)
    lon_deg: Mapped[float] = mapped_column(Float)
    elevation_m: Mapped[float] = mapped_column(Float)
    timezone: Mapped[str] = mapped_column(String(40))
    source_url: Mapped[str] = mapped_column(Text)


class ObservationPlan(Base):
    """Plan de observación de una noche en un observatorio."""
    __tablename__ = "observation_plan"
    __table_args__ = (UniqueConstraint("observatory_id", "night"),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    observatory_id: Mapped[int] = mapped_column(ForeignKey("observatory.id"))
    night: Mapped[date] = mapped_column(Date)
    params: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    items: Mapped[list[PlanItem]] = relationship(back_populates="plan")


class PlanItem(Base):
    """Un candidato asignado a una ventana de tiempo del plan."""
    __tablename__ = "plan_item"
    __table_args__ = (UniqueConstraint("plan_id", "candidate_id"),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("observation_plan.id", ondelete="CASCADE"))
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate.id", ondelete="CASCADE"))
    start_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    altitude_deg: Mapped[float] = mapped_column(Float)
    moon_sep_deg: Mapped[float] = mapped_column(Float)
    plan: Mapped[ObservationPlan] = relationship(back_populates="items")


class IngestRun(Base):
    """Bitácora de cada ejecución de la ingesta (para repetirla y auditarla)."""
    __tablename__ = "ingest_run"
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    params: Mapped[dict] = mapped_column(JSON)
    n_objects: Mapped[int] = mapped_column(Integer, default=0)
    note: Mapped[str | None] = mapped_column(Text)



class AppUser(Base):
    """Persona que puede marcar candidatos (mirar el sistema no requiere cuenta)."""
    __tablename__ = "app_user"
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(200))  # scrypt con sal aleatoria
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserSession(Base):
    """Sesión iniciada: solo se guarda el hash SHA-256 del token, nunca el token."""
    __tablename__ = "user_session"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class HumanReview(Base):
    """Decisión de una persona sobre un objeto (sobrevive aunque el agente recalcule los candidatos)."""
    __tablename__ = "human_review"
    __table_args__ = (CheckConstraint("status IN ('pendiente','revisado','descartado')", name="ck_review_status"),
                      Index("ix_review_object", "object_id", "created_at"))
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    object_id: Mapped[int] = mapped_column(ForeignKey("astro_object.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("app_user.id"))
    status: Mapped[str] = mapped_column(String(12))
    note: Mapped[str | None] = mapped_column(String(500))  # «comment» es palabra reservada en Oracle
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())



class SystemEvent(Base):
    """Bitácora real de lo que hace el sistema (peticiones, esperas, objetos nuevos, inferencias, candidatos)."""
    __tablename__ = "system_event"
    __table_args__ = (Index("ix_event_kind_time", "kind", "created_at"),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    kind: Mapped[str] = mapped_column(String(30))
    message: Mapped[str] = mapped_column(String(500))
    data: Mapped[dict | None] = mapped_column(JSON)



class ChatTurn(Base):
    """Una pregunta a «Pregúntale a SothiX» con su respuesta, fuentes y traza (por qué respondió así)."""
    __tablename__ = "chat_turn"
    __table_args__ = (Index("ix_chat_conversation", "conversation_id", "id"),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    question: Mapped[str] = mapped_column(String(1000))
    intent: Mapped[str] = mapped_column(String(30))
    confidence: Mapped[float] = mapped_column(Float)
    answer: Mapped[str] = mapped_column(Text)
    sources: Mapped[dict] = mapped_column(JSON)
    trace: Mapped[dict] = mapped_column(JSON)
    mentioned_oid: Mapped[str | None] = mapped_column(String(20))


__all__ = [n for n in dir() if n[0].isupper()]
