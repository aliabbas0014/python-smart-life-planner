"""Trip model representing a Pakistan trip plan and its calculated state."""

from dataclasses import dataclass, field


VALID_TRAVEL_CATEGORIES = ("Budget", "Standard", "Premium")


@dataclass
class TripPlan:
    """Stores inputs, calculations, status, and confirmation state for a trip."""

    destination_name: str
    departure_city: str
    budget: float
    travellers: int
    days: int
    nights: int
    travel_category: str = "Standard"
    transport_preference: str = "Road"
    accommodation_preference: str = "Hotel"
    is_confirmed: bool = False
    cost_breakdown: dict[str, float] = field(default_factory=dict)
    feasibility_status: str = "Pending"
    itinerary: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate core trip parameters and day/night boundaries."""
        if not self.destination_name or not self.destination_name.strip():
            raise ValueError("Destination name cannot be empty.")
        if not self.departure_city or not self.departure_city.strip():
            raise ValueError("Departure city cannot be empty.")
        if self.budget <= 0:
            raise ValueError("Budget must be greater than zero.")
        if self.travellers <= 0:
            raise ValueError("Travellers must be at least 1.")
        if self.days <= 0:
            raise ValueError("Days must be at least 1.")
        if self.nights < 0:
            raise ValueError("Nights cannot be negative.")
        if self.nights > self.days:
            raise ValueError("Nights cannot be greater than days.")
        if self.travel_category not in VALID_TRAVEL_CATEGORIES:
            raise ValueError(
                f"Invalid travel category '{self.travel_category}'. "
                f"Choose from: {', '.join(VALID_TRAVEL_CATEGORIES)}."
            )

    def clone(self) -> "TripPlan":
        """Create an independent copy for safe editing before confirmation."""
        return TripPlan(
            destination_name=self.destination_name,
            departure_city=self.departure_city,
            budget=self.budget,
            travellers=self.travellers,
            days=self.days,
            nights=self.nights,
            travel_category=self.travel_category,
            transport_preference=self.transport_preference,
            accommodation_preference=self.accommodation_preference,
            is_confirmed=self.is_confirmed,
            cost_breakdown=dict(self.cost_breakdown),
            feasibility_status=self.feasibility_status,
            itinerary=list(self.itinerary),
        )