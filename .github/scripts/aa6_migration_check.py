"""
Seed and verify Assets data across the Alliance Auth 5 -> 6 database upgrade.

Usage (from the repository root, DJANGO_SETTINGS_MODULE must be set):
    python .github/scripts/aa6_migration_check.py seed <snapshot.json>
    python .github/scripts/aa6_migration_check.py verify <snapshot.json>

``seed`` runs under Alliance Auth 5 after ``migrate``: it creates test data and
writes a snapshot of it. ``verify`` runs under Alliance Auth 6 after ``migrate``
and compares the data in the database against that snapshot. Records are keyed
by EVE IDs, not by database IDs, because Alliance Auth 6 switches the primary
key of EveCharacter, EveCorporationInfo and EveAllianceInfo to the EVE ID.
"""

# Standard Library
import json
import os
import sys

# The repository root holds the testauth settings package
sys.path.insert(0, os.getcwd())

# Django
import django  # noqa: E402

django.setup()

# Alliance Auth
from allianceauth.authentication.models import CharacterOwnership  # noqa: E402
from allianceauth.eveonline.models import (  # noqa: E402
    EveAllianceInfo,
    EveCharacter,
    EveCorporationInfo,
)

# AA Assets
from assets.models import (  # noqa: E402
    Assets,
    EveEntity,
    Location,
    Owner,
    OwnerUpdateStatus,
    Request,
    RequestAssets,
    UserSettings,
)

ALLIANCE_ID = 99000001
CORPORATION_ID = 98000001
CHARACTER_ID = 90000001
USERNAME = "migration_user"
LOCATION_ID = 60003760
SYSTEM_ID = 30000142
TYPE_IDS = (34, 35)


def snapshot() -> dict:
    """Return the app data in the database, keyed by EVE IDs."""
    owners = []
    for owner in Owner.objects.select_related(
        "corporation", "character__character"
    ).order_by("pk"):
        corporation = owner.corporation
        character = owner.character.character if owner.character else None
        owners.append(
            {
                "corporation_id": corporation.corporation_id if corporation else None,
                "character_id": character.character_id if character else None,
                "character_user": (
                    owner.character.user.username if owner.character else None
                ),
                "is_active": owner.is_active,
                "status": sorted(
                    OwnerUpdateStatus.objects.filter(owner=owner).values_list(
                        "section", "is_success", "error_message", "has_token_error"
                    )
                ),
                "assets": sorted(
                    Assets.objects.filter(owner=owner).values_list(
                        "item_id",
                        "eve_type_id",
                        "location_id",
                        "location_flag",
                        "location_type",
                        "quantity",
                        "singleton",
                        "blueprint_copy",
                        "price",
                    )
                ),
            }
        )
    locations = [
        {
            "id": location.id,
            "name": location.name,
            "parent_id": location.parent_id,
            "eve_solar_system_id": location.eve_solar_system_id,
            "eve_type_id": location.eve_type_id,
            "owner_id": location.owner_id,
        }
        for location in Location.objects.order_by("id")
    ]
    entities = [
        {
            "id": entity.id,
            "category": entity.category,
            "name": entity.name,
            "corporation_id": entity.corporation_id,
            "alliance_id": entity.alliance_id,
        }
        for entity in EveEntity.objects.order_by("id")
    ]
    requests = [
        {
            "name": request.name,
            "requesting_user": request.requesting_user.username,
            "approver_user": (
                request.approver_user.username if request.approver_user else None
            ),
            "status": request.status,
            "items": sorted(
                RequestAssets.objects.filter(request=request).values_list(
                    "name",
                    "asset_location_id",
                    "asset_location_flag",
                    "eve_type_id",
                    "quantity",
                )
            ),
        }
        for request in Request.objects.select_related(
            "requesting_user", "approver_user"
        ).order_by("status", "name")
    ]
    settings = sorted(
        UserSettings.objects.values_list("user__username", "disable_notifications")
    )
    # JSON round trip, so tuples and lists compare equal
    return json.loads(
        json.dumps(
            {
                "owners": owners,
                "locations": locations,
                "entities": entities,
                "requests": requests,
                "settings": settings,
            }
        )
    )


def seed(path: str) -> None:
    """Create test data under Alliance Auth 5 and write the snapshot."""
    # Alliance Auth (External Libs)
    from evesde_factory.allianceauth import (
        EveAllianceInfoFactory,
        EveCharacterFactory,
        EveCorporationInfoFactory,
        UserFactory,
    )
    from evesde_factory.eve_sde import ItemTypeFactory

    # Alliance Auth (External Libs)
    from eve_sde.models.map import SolarSystem

    alliance = EveAllianceInfoFactory(
        alliance_id=ALLIANCE_ID,
        alliance_name="Migration Alliance",
        alliance_ticker="MIGA",
        executor_corp_id=CORPORATION_ID,
    )
    corporation = EveCorporationInfoFactory(
        corporation_id=CORPORATION_ID,
        corporation_name="Migration Corporation",
        corporation_ticker="MIGC",
        alliance=alliance,
    )
    character = EveCharacterFactory(
        character_id=CHARACTER_ID,
        character_name="Migration Pilot One",
        corporation=corporation,
    )
    user = UserFactory(username=USERNAME)
    approver = UserFactory(username="migration_approver")
    ownership = CharacterOwnership.objects.create(
        character=character, user=user, owner_hash="migration-owner-hash"
    )
    UserSettings.objects.create(user=user, disable_notifications=True)

    types = [
        ItemTypeFactory(id=type_id, name=f"Item {type_id}") for type_id in TYPE_IDS
    ]
    system = SolarSystem.objects.first()

    # EveEntity has its own primary key, it is not linked to eveonline
    entity_alliance = EveEntity.objects.create(
        id=ALLIANCE_ID,
        category=EveEntity.CATEGORY_ALLIANCE,
        name=alliance.alliance_name,
    )
    entity_corporation = EveEntity.objects.create(
        id=CORPORATION_ID,
        category=EveEntity.CATEGORY_CORPORATION,
        name=corporation.corporation_name,
        alliance=entity_alliance,
    )
    EveEntity.objects.create(
        id=CHARACTER_ID,
        category=EveEntity.CATEGORY_CHARACTER,
        name=character.character_name,
        corporation=entity_corporation,
        alliance=entity_alliance,
    )

    parent = Location.objects.create(
        id=SYSTEM_ID, name="Migration System", eve_solar_system=system
    )
    location = Location.objects.create(
        id=LOCATION_ID,
        name="Migration Station",
        parent=parent,
        eve_solar_system=system,
        eve_type=types[0],
        owner=entity_corporation,
    )

    corporation_owner = Owner.objects.create(corporation=corporation)
    character_owner = Owner.objects.create(character=ownership, is_active=False)
    for index, owner in enumerate((corporation_owner, character_owner)):
        OwnerUpdateStatus.objects.create(
            owner=owner,
            section="assets",
            is_success=bool(index == 0),
            error_message="" if index == 0 else "Migration test error",
        )
        for number, eve_type in enumerate(types):
            Assets.objects.create(
                item_id=5000 + index * 10 + number,
                owner=owner,
                eve_type=eve_type,
                location=location,
                location_flag=Assets.LocationFlag.HANGAR,
                location_type="station",
                quantity=10 + number,
                singleton=False,
                blueprint_copy=None,
                price=1.5 + number,
            )

    asset = Assets.objects.filter(owner=corporation_owner).first()
    for status, order_approver in (
        (Request.STATUS_OPEN, None),
        (Request.STATUS_COMPLETED, approver),
    ):
        order = Request.objects.create(
            name=f"Migration order {status}",
            requesting_user=user,
            approver_user=order_approver,
            status=status,
        )
        RequestAssets.objects.create(
            name=asset.eve_type.name,
            request=order,
            asset_pk=asset.pk,
            asset_location_id=location.id,
            asset_location_flag=asset.location_flag,
            eve_type=asset.eve_type,
            quantity=3,
        )

    data = snapshot()
    if len(data["owners"]) != 2 or len(data["requests"]) != 2:
        sys.exit(f"Seed failed: unexpected data {data}")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    print(
        f"Seeded {len(data['owners'])} owners, {len(data['locations'])} locations, "
        f"{len(data['requests'])} requests, snapshot written to {path}"
    )


def verify(path: str) -> None:
    """Compare the data under Alliance Auth 6 with the snapshot."""
    with open(path, encoding="utf-8") as file:
        expected = json.load(file)
    actual = snapshot()
    if actual != expected:
        print("Expected:", json.dumps(expected, indent=2))
        print("Actual:", json.dumps(actual, indent=2))
        sys.exit("Data changed during the Alliance Auth 6 migration")

    # Alliance Auth 6 uses the EVE ID as primary key of the eveonline models
    for model, field, eve_id in (
        (EveCharacter, "character_id", CHARACTER_ID),
        (EveCorporationInfo, "corporation_id", CORPORATION_ID),
        (EveAllianceInfo, "alliance_id", ALLIANCE_ID),
    ):
        obj = model.objects.get(**{field: eve_id})
        if obj.pk != eve_id:
            sys.exit(f"{model.__name__} {eve_id} has pk {obj.pk}, expected the EVE ID")
    owner = Owner.objects.get(corporation__corporation_id=CORPORATION_ID)
    if owner.corporation_id != CORPORATION_ID:
        sys.exit(f"Owner points to corporation {owner.corporation_id}")
    owner = Owner.objects.get(character__character__character_id=CHARACTER_ID)
    if owner.character.character_id != CHARACTER_ID:
        sys.exit(f"Ownership points to character {owner.character.character_id}")
    print(f"Verified {len(actual['owners'])} owners, all data preserved")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("seed", "verify"):
        sys.exit(__doc__)
    {"seed": seed, "verify": verify}[sys.argv[1]](sys.argv[2])
