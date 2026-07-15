from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Customer, Device, Site
from device_simulator import SimulatorRegistry

CUSTOMER_NAME = "SolarFlex Energy GmbH"
NUM_SITES = 10

PROVIDER_BY_TYPE = {
    "solar": "SolarEdge",
    "battery": "Tesla",
    "ev_charger": "Easee",
    "heat_pump": "Generic",
    "meter": "Generic",
}
EXPECTED_INTERVAL_SECONDS_BY_TYPE = {
    "solar": 60,
    "battery": 60,
    "ev_charger": 60,
    "heat_pump": 120,
    "meter": 60,
}
DEVICE_SUFFIXES = [
    ("solar", "solar"),
    ("battery", "battery"),
    ("ev", "ev_charger"),
    ("heatpump", "heat_pump"),
    ("meter", "meter"),
]


async def bootstrap_fleet(session: AsyncSession, registry: SimulatorRegistry) -> None:
    """Idempotently seeds the fictional SolarFlex Energy GmbH fleet (once) and
    always rebuilds the in-memory simulator registry to match whatever sites
    exist in the database — the registry has no persistence of its own and
    starts empty on every process boot.
    """
    result = await session.execute(select(Customer).where(Customer.name == CUSTOMER_NAME))
    customer = result.scalar_one_or_none()

    if customer is None:
        customer = Customer(name=CUSTOMER_NAME, status="active")
        session.add(customer)
        await session.flush()

        for i in range(1, NUM_SITES + 1):
            site = Site(
                customer_id=customer.id,
                name=f"Site {i:02d}",
                location=f"Berlin District {i}",
                timezone="Europe/Berlin",
            )
            session.add(site)
            await session.flush()

            for suffix, device_type in DEVICE_SUFFIXES:
                device = Device(
                    site_id=site.id,
                    provider=PROVIDER_BY_TYPE[device_type],
                    device_type=device_type,
                    external_id=f"{site.id}-{suffix}",
                    status="healthy",
                    expected_interval_seconds=EXPECTED_INTERVAL_SECONDS_BY_TYPE[device_type],
                )
                session.add(device)

        await session.commit()

    result = await session.execute(select(Site))
    sites = result.scalars().all()
    for idx, site in enumerate(sites):
        registry.add_site(str(site.id), seed=idx)
