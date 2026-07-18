import pytest
from pydantic import ValidationError
from src.domain.models import AppHealth, TechnicianCreate


def test_app_health_default():
    health = AppHealth()
    assert health.status == "healthy"


def test_technician_create_valid():
    tech = TechnicianCreate(
        name="John Doe",
        email="john.doe@example.com",
        base_latitude=45.5,
        base_longitude=5.2,
    )
    assert tech.name == "John Doe"


@pytest.mark.parametrize(
    "name,email,lat,lon",
    [
        ("", "test@example.com", 45.0, 5.0),
        ("John", "invalid-email", 45.0, 5.0),
        ("John", "test@example.com", 95.0, 5.0),
        ("John", "test@example.com", 45.0, 185.0),
    ],
)
def test_technician_create_invalid(name, email, lat, lon):
    with pytest.raises(ValidationError):
        TechnicianCreate(
            name=name,
            email=email,
            base_latitude=lat,
            base_longitude=lon,
        )
