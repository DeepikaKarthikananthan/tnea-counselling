"""Authentication routes (Supabase Auth + public.users profile)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from core.supabase_client import get_supabase_client
from middleware.auth_middleware import get_current_user
from models.auth import AuthResponse, LoginRequest, RegisterRequest
from models.user import UserProfile, UserUpdate
from repositories.user_repository import UserRepository

router = APIRouter()
_users = UserRepository()


@router.post("/register", response_model=AuthResponse)
async def register(body: RegisterRequest) -> AuthResponse:
    client = get_supabase_client()
    try:
        auth_res = client.auth.sign_up(
            {"email": body.email, "password": body.password}
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration failed: {exc}",
        ) from exc

    if not auth_res.user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration failed — check email or password strength.",
        )

    user_id = str(auth_res.user.id)
    profile = {
        "id": user_id,
        "email": body.email,
        "full_name": body.full_name,
        "category": body.category,
        "gender": body.gender,
        "district": body.district,
        "cutoff_mark": float(body.cutoff_mark) if body.cutoff_mark is not None else None,
        "rank": body.rank,
        "role": "student",
    }
    _users.create_profile(profile)

    session = auth_res.session
    if not session or not session.access_token:
        return AuthResponse(
            access_token="",
            user=profile,
        )

    return AuthResponse(access_token=session.access_token, user=profile)


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginRequest) -> AuthResponse:
    client = get_supabase_client()
    try:
        auth_res = client.auth.sign_in_with_password(
            {"email": body.email, "password": body.password}
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        ) from exc

    if not auth_res.session or not auth_res.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    user_id = str(auth_res.user.id)
    profile = _users.find_by_id(user_id) or {
        "id": user_id,
        "email": body.email,
    }

    return AuthResponse(
        access_token=auth_res.session.access_token,
        user=profile,
    )


@router.get("/me", response_model=UserProfile)
async def me(current_user: dict = Depends(get_current_user)) -> UserProfile:
    profile = _users.find_by_id(current_user["id"])
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserProfile(**profile)


@router.put("/profile", response_model=UserProfile)
async def update_profile(
    body: UserUpdate,
    current_user: dict = Depends(get_current_user),
) -> UserProfile:
    updates = body.model_dump(exclude_unset=True)
    if "cutoff_mark" in updates and updates["cutoff_mark"] is not None:
        updates["cutoff_mark"] = float(updates["cutoff_mark"])
    updated = _users.update_profile(current_user["id"], updates)
    if not updated:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Update failed")
    return UserProfile(**updated)


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)) -> dict[str, str]:
    try:
        get_supabase_client().auth.sign_out()
    except Exception as exc:  # noqa: BLE001
        print(f"[auth] logout: {exc}")
    return {"message": "Logged out"}
