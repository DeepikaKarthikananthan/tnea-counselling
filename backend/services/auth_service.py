"""Auth helpers — profile sync after Supabase Auth."""

from repositories.user_repository import UserRepository


class AuthService:
    """Bridges Supabase Auth with public.users profile rows."""

    def __init__(self, users: UserRepository | None = None) -> None:
        self._users = users or UserRepository()

    def get_profile(self, user_id: str) -> dict | None:
        return self._users.find_by_id(user_id)
