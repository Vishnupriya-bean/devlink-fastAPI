from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from enum import Enum

# Enum class — use Python Enum for typed fields, all as str Enums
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

# str Enum means the value stored is the string.
# Editor support: IDE knows all valid values → autocompletion + error checks.

# SQLModel Table Models
class ProjectTagLink(SQLModel, table=True):
    project_id: int = Field(foreign_key="project.id", primary_key=True)
    tag_id: int = Field(foreign_key="tag.id", primary_key=True)

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True, min_length=3, max_length=30)
    email: str = Field(unique=True)
    hashed_password: str
    is_active: bool = True
    role: UserRole = UserRole.user

    # Relationships
    profile: Optional["Profile"] = Relationship(back_populates="user")
    links: List["Link"] = Relationship(back_populates="user")
    projects: List["Project"] = Relationship(back_populates="user")
    endorsements_received: List["Endorsement"] = Relationship(back_populates="user")

class Profile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_username: str = Field(foreign_key="user.username")
    bio: Optional[str] = None
    avatar_url: Optional[str] = None

    # Relationships
    user: User = Relationship(back_populates="profile")

class Link(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_username: str = Field(foreign_key="user.username")
    type: LinkType
    url: str
    title: str

    # Relationships
    user: User = Relationship(back_populates="links")

class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_username: str = Field(foreign_key="user.username")
    title: str
    description: str
    status: ProjectStatus = ProjectStatus.active
    stars: int = 0

    # Relationships
    user: User = Relationship(back_populates="projects")
    tags: List["Tag"] = Relationship(back_populates="projects", link_model=ProjectTagLink)

class Tag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True)

    # Relationships
    projects: List[Project] = Relationship(back_populates="tags", link_model=ProjectTagLink)

class Endorsement(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_username: str = Field(foreign_key="user.username")  # received by
    endorser_username: str  # given by, not foreign key to avoid ambiguity
    skill: str
    message: Optional[str] = None

    # Relationships
    user: User = Relationship(back_populates="endorsements_received")