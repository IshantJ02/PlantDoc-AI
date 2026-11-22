"""PlantDoc AI — ML Provider Factory"""

from app.ml.providers.base import ModelProvider
from app.ml.providers.development import DevelopmentProvider
from app.ml.providers.mobilenet import MobileNetV2Provider


def get_model_provider(provider_type: str = "mobilenet") -> ModelProvider:
    """Factory to create the appropriate model provider."""
    p_type = provider_type.lower()
    if p_type in ["mobilenet", "production", "local"]:
        return MobileNetV2Provider()
    elif p_type == "development":
        return DevelopmentProvider()
    else:
        raise ValueError(f"Unknown model provider: {provider_type}")

