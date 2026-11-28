from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.api.deps import get_current_active_user, ensure_farmer_access, require_roles
from app.models.user import User
from app.models.farmer import Farmer
from app.schemas.farmer import FarmerCreate, FarmerUpdate, FarmerOut

router = APIRouter(
    prefix="/farmers",
    tags=["Farmers"],
    dependencies=[Depends(get_current_active_user)],
)

@router.post("/", response_model=FarmerOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("loan_officer", "admin"))])
def create_farmer(farmer_in: FarmerCreate, db: Session = Depends(get_db)):
    """
    Onboard a new smallholder farmer.
    """
    existing_id = db.query(Farmer).filter(Farmer.national_id == farmer_in.national_id).first()
    if existing_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Farmer with national ID '{farmer_in.national_id}' is already registered."
        )

    existing_phone = db.query(Farmer).filter(Farmer.phone_number == farmer_in.phone_number).first()
    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Farmer with phone number '{farmer_in.phone_number}' is already registered."
        )

    farmer = Farmer(**farmer_in.model_dump())
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return farmer

@router.get("/", response_model=List[FarmerOut])
def list_farmers(
    county: Optional[str] = Query(None, description="Filter by county e.g. Kiambu, Nakuru, Uasin Gishu"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    List registered farmers with optional geographic filtering.
    """
    query = db.query(Farmer)
    if current_user.role.lower() == "farmer":
        query = query.filter(Farmer.id == current_user.farmer_id)
    if county:
        query = query.filter(Farmer.county.ilike(f"%{county}%"))
    return query.offset(skip).limit(limit).all()

@router.get("/{farmer_id}", response_model=FarmerOut)
def get_farmer(farmer_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    """
    Retrieve farmer profile by ID.
    """
    return ensure_farmer_access(db, farmer_id, current_user)

@router.put("/{farmer_id}", response_model=FarmerOut, dependencies=[Depends(require_roles("loan_officer", "admin"))])
def update_farmer(farmer_id: int, farmer_in: FarmerUpdate, db: Session = Depends(get_db)):
    """
    Update farmer details.
    """
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found.")

    update_data = farmer_in.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(farmer, field, val)

    db.commit()
    db.refresh(farmer)
    return farmer

@router.delete("/{farmer_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles("admin"))])
def delete_farmer(farmer_id: int, db: Session = Depends(get_db)):
    """
    Delete a farmer profile and associated records.
    """
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found.")
    db.delete(farmer)
    db.commit()
    return None
