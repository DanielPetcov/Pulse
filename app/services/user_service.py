from app.repositories import user_repository
from app.models.users_models import UserCreate

def get_users():
    users = user_repository.get_all()
    return users

def create_user(user_data: UserCreate) -> int:
    id = user_repository.create(user_data)
    return id