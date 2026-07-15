import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Site
from app.schemas import SiteCreate, SiteOut

router = APIRouter(prefix="/api/v1/sites", tags=["sites"])


@router.get("", response_model=list[SiteOut])
async def list_sites(session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(Site))
    return result.scalars().all()


@router.post("", response_model=SiteOut, status_code=201)
async def create_site(payload: SiteCreate, session: AsyncSession = Depends(get_db)):
    site = Site(**payload.model_dump())
    session.add(site)
    await session.commit()
    await session.refresh(site)
    return site


@router.get("/{site_id}", response_model=SiteOut)
async def get_site(site_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    site = await session.get(Site, site_id)
    if site is None:
        raise HTTPException(404, "site not found")
    return site
