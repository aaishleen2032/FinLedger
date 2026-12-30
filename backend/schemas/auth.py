from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    AliasChoices,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from .common import Input, Name, Output


def password_size(value):
    if len(value.encode()) > 72 or "\x00" in value:
        raise ValueError(
            "Passwords must fit within 72 UTF-8 bytes without null characters"
        )
    return value


Password = Annotated[
    str, Field(min_length=1, max_length=72), AfterValidator(password_size)
]
NewPassword = Annotated[Password, Field(min_length=12)]
Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$",
    ),
]
Surname = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=80, pattern=r"^[^\x00-\x1f]*$"),
]


class Login(Input):
    email: EmailStr
    password: Password


class SignupInput(Login):
    first_name: Name = Field(validation_alias=AliasChoices("first_name", "name"))
    last_name: Surname = ""
    username: Username | None = None
    password: NewPassword


class Profile(Input):
    first_name: Name = Field(validation_alias=AliasChoices("first_name", "name"))
    last_name: Surname = ""
    username: Username | None = None
    bio: str = Field(default="", max_length=300, pattern=r"^[^\x00]*$")
    current: Password | None = None


class Preferences(Input):
    currency: Literal["INR", "USD", "GBP", "EUR"]
    inr_per_unit: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    appearance: Literal["light", "dark", "system"]
    dashboard_range: Literal["Month", "Quarter", "Year"]
    budget_warnings: bool
    notifications: bool

    @model_validator(mode="after")
    def rupees(self):
        if self.currency == "INR" and self.inr_per_unit != 1:
            raise ValueError("INR must use a rate of 1")
        return self


class ChangePassword(Input):
    current: Password
    password: NewPassword


class DeleteAccount(Input):
    current: Password
    confirmation: Literal["DELETE"]


class PublicUser(Output):
    id: int
    name: str
    first_name: str
    last_name: str
    username: str
    bio: str
    avatar_version: str | None
    email: str
    demo: bool
    demo_month: date | None = None
    currency: str
    inr_per_unit: Decimal
    appearance: str
    dashboard_range: str
    budget_warnings: bool
    notifications: bool
