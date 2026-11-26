"""Destination model representing a travel destination and its estimated costs."""

from dataclasses import dataclass, field


@dataclass
class Destination:
    """Stores destination details and estimated costs in PKR."""

    name: str
    region: str
    destination_type: str
    transport_cost_per_person: float
    accommodation_cost_per_room_night: float
    food_cost_per_person_day: float
    activities_misc_cost: float
    room_capacity: int
    travel_categories: list[str] = field(default_factory=list)
    accommodation_types: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate core destination fields and numeric values."""
        if not self.name or not self.name.strip():
            raise ValueError("Destination name cannot be empty.")
        if not self.region or not self.region.strip():
            raise ValueError("Destination region cannot be empty.")
        if not self.destination_type or not self.destination_type.strip():
            raise ValueError("Destination type cannot be empty.")
        if self.room_capacity <= 0:
            raise ValueError("Room capacity must be greater than zero.")

        numeric_fields = {
            "transport_cost_per_person": self.transport_cost_per_person,
            "accommodation_cost_per_room_night": self.accommodation_cost_per_room_night,
            "food_cost_per_person_day": self.food_cost_per_person_day,
            "activities_misc_cost": self.activities_misc_cost,
        }
        for field_name, value in numeric_fields.items():
            if value < 0:
                raise ValueError(f"{field_name} cannot be negative.")

    @classmethod
    def from_dict(cls, data: dict) -> "Destination":
        """Create a Destination instance from a dictionary."""
        return cls(
            name=str(data["name"]),
            region=str(data["region"]),
            destination_type=str(data["destination_type"]),
            transport_cost_per_person=float(data["transport_cost_per_person"]),
            accommodation_cost_per_room_night=float(data["accommodation_cost_per_room_night"]),
            food_cost_per_person_day=float(data["food_cost_per_person_day"]),
            activities_misc_cost=float(data["activities_misc_cost"]),
            room_capacity=int(data["room_capacity"]),
            travel_categories=list(data.get("travel_categories", [])),
            accommodation_types=list(data.get("accommodation_types", [])),
        )