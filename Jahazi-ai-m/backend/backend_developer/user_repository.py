from .models import User


class UserRepository:
    """
    Temporary user repository.
    Will be replaced with MySQL implementation later.
    """

    def __init__(self):
        self.users = []


    def get_by_email(self, email: str):
        """
        Find a user by email.
        """

        for user in self.users:
            if user.email == email:
                return user

        return None


    def create_user(
        self,
        username: str,
        email: str,
        hashed_password: str
    ):
        """
        Create a temporary user.
        """

        user = User(
            id=len(self.users) + 1,
            username=username,
            email=email,
            hashed_password=hashed_password
        )

        self.users.append(user)

        return user