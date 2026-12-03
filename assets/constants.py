"""
Constants
"""

# Standard Library
import os

AA_ASSETS_BASE_DIR = os.path.join(os.path.dirname(__file__))
AA_ASSETS_STATIC_DIR = os.path.join(AA_ASSETS_BASE_DIR, "static", "assets")

LOCATION_FLAGS = ["Deliveries", "Hangar", "HangarAll", "AssetSafety"]
CORPORATION_FLAGS = [
    "CorpDeliveries",
    "CorpSAG1",
    "CorpSAG2",
    "CorpSAG3",
    "CorpSAG4",
    "CorpSAG5",
    "CorpSAG6",
    "CorpSAG7",
]
OWN_CITADELS = ["StructureFuel"]  # Ensure we get own citadels updates

STANDARD_FLAG = LOCATION_FLAGS + CORPORATION_FLAGS + OWN_CITADELS
