"""Where each island is: used to assign stations to islands (ingestion/stations.py) and to
decide which islands are neighbours when episodes are merged (episodes/detection.py)."""

from calima_api.models import Island

# Approximate centre of each island, (latitude, longitude). The islands are tens of
# kilometres apart, so the nearest centre is unambiguous - verified against every station
# name in canarias_station_coordinates.csv (e.g. "ARRECIFE" -> lanzarote, "SS GOMERA" ->
# la_gomera).
ISLAND_CENTROIDS: dict[Island, tuple[float, float]] = {
    Island.TENERIFE: (28.27, -16.60),
    Island.GRAN_CANARIA: (27.95, -15.59),
    Island.LANZAROTE: (29.04, -13.64),
    Island.FUERTEVENTURA: (28.40, -14.00),
    Island.LA_PALMA: (28.68, -17.84),
    Island.LA_GOMERA: (28.11, -17.21),
    Island.EL_HIERRO: (27.75, -17.99),
}
