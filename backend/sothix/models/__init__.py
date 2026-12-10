"""Modelo de datos: las 20 tablas de SQLAlchemy (tablas.py) y la lectura del esquema real de Oracle (esquema.py)."""
from sothix.models.tablas import (
    AppUser,
    AstroObject,
    Band,
    Base,
    BrokerClassification,
    Candidate,
    ChatTurn,
    ClassLabel,
    DatasetSplit,
    Detection,
    HumanReview,
    IngestRun,
    MLModel,
    ObservationPlan,
    Observatory,
    PlanItem,
    Prediction,
    Stamp,
    Survey,
    SystemEvent,
    UserSession,
)

__all__ = ["AppUser", "AstroObject", "Band", "Base", "BrokerClassification", "Candidate", "ChatTurn", "ClassLabel",
           "DatasetSplit", "Detection", "HumanReview", "IngestRun", "MLModel", "ObservationPlan", "Observatory",
           "PlanItem", "Prediction", "Stamp", "Survey", "SystemEvent", "UserSession"]
