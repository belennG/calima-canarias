"""GeoJSON building blocks shared by the routers that serve map layers.

Each router decides its own properties; these only give them the GeoJSON shape ArcGIS
reads, with coordinates in GeoJSON's order: longitude first, then latitude.
"""


def point_feature(longitude: float, latitude: float, properties: dict) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
        "properties": properties,
    }


def feature_collection(features: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": features}
