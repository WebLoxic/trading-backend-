

#user_routes.py

from fastapi import APIRouter, Depends
from app.core.auth import get_current_user, oauth2_scheme

router = APIRouter(
    prefix="/api/profile",
    tags=["User"],
)

@router.get(
    "",
    dependencies=[Depends(oauth2_scheme)],  # 🔒 Swagger lock trigger
)
def profile(user=Depends(get_current_user)):
    return user
