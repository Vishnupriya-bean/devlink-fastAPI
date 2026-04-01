from pydantic import BaseModel, Field, AfterValidator, model_validator
from typing import Optional, List, Annotated
import re
from enum import Enum

# Reusable type aliases using Annotated + Field
UsernameStr = Annotated[str, Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_-]+$")]
PasswordStr = Annotated[str, Field(min_length=8, max_length=100)]

def normalize_username(value: str) -> str:
    return value.strip().lower()

def sanitize_bio(value: Optional[str]) -> Optional[str]:
    if value:
        # Remove <script> tags
        value = re.sub(r'<script[^>]*>.*?</script>', '', value, flags=re.IGNORECASE | re.DOTALL)
    return value

BioStr = Annotated[Optional[str], Field(default=None, max_length=500), AfterValidator(sanitize_bio)]

# AfterValidator runs AFTER pydantic's built-in type check

# Enums
class LinkType(str, Enum):
    github = "github"
    twitter = "twitter"
    linkedin = "linkedin"
    website = "website"
    youtube = "youtube"
    blog = "blog"
    other = "other"

class ProjectStatus(str, Enum):
    active = "active"
    archived = "archived"
    wip = "wip"

class UserRole(str, Enum):
    admin = "admin"
    user = "user"

# Schemas
class UserRegister(BaseModel):
    username: UsernameStr
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: PasswordStr

    model_config = {"json_schema_extra": {"examples": [{"username": "johndoe", "email": "john@example.com", "password": "secret123"}]}}

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = {"json_schema_extra": {"examples": [{"access_token": "eyJ...", "token_type": "bearer"}]}}

class TokenData(BaseModel):
    username: Optional[str] = None

class UserPublic(BaseModel):
    id: int
    username: str
    email: str
    is_active: bool
    role: UserRole

    model_config = {"from_attributes": True}  # allows ORM model → Pydantic parsing

class UserUpdate(BaseModel):
    email: Optional[str] = Field(default=None, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: Optional[PasswordStr] = None

class ProfileCreate(BaseModel):
    bio: BioStr
    avatar_url: Optional[str] = None

class ProfileUpdate(BaseModel):
    bio: BioStr
    avatar_url: Optional[str] = None

class ProfilePublic(BaseModel):
    bio: Optional[str]
    avatar_url: Optional[str]

    model_config = {"from_attributes": True}

class LinkCreate(BaseModel):
    type: LinkType
    url: str
    title: str

class LinkPublic(BaseModel):
    id: int
    type: LinkType
    url: str
    title: str

    model_config = {"from_attributes": True}

class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=1000)
    status: ProjectStatus = ProjectStatus.active

class ProjectPublic(BaseModel):
    id: int
    title: str
    description: str
    status: ProjectStatus
    stars: int

    model_config = {"from_attributes": True}

class EndorsementCreate(BaseModel):
    skill: str = Field(min_length=1, max_length=50)
    message: Optional[str] = Field(default=None, max_length=200)

class EndorsementPublic(BaseModel):
    id: int
    endorser_username: str
    skill: str
    message: Optional[str]

    model_config = {"from_attributes": True}

class PaginationParams(BaseModel):
    page: int = Field(ge=1, default=1)
    limit: int = Field(ge=1, le=100, default=20)

class PaginatedResponse(BaseModel):
    items: List[dict]
    total: int
    page: int
    limit: int

class ProjectFilter(BaseModel):
    search: Optional[str] = None
    status: Optional[ProjectStatus] = None
    q: Optional[str] = Field(default=None, deprecated=True, description="[DEPRECATED] Use 'search' instead")

    @model_validator(mode='after')
    def handle_deprecated_q(self):
        if self.q and not self.search:
            self.search = self.q
        return self