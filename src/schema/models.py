from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class BaseArtifact(BaseModel):
    """Represents a raw piece of evidence (e.g., an issue body or a comment)."""
    artifact_id: str = Field(description="Unique ID, e.g., 'issue_1234' or 'comment_5678'")
    source_type: str = Field(description="'github_issue' or 'github_comment'")
    source_url: str = Field(description="URL back to the original source for grounding")
    author: str = Field(description="Username of the author")
    timestamp: datetime = Field(description="When this artifact was created")
    content: str = Field(description="The raw text content")
    parent_id: Optional[str] = Field(default=None, description="ID of the parent issue if this is a comment")

class EntityType(str, Enum):
    PERSON = "person"
    ORGANIZATION = "organization"
    SOFTWARE = "software"       # e.g. "LangChain", "Pydantic"
    CONCEPT = "concept"         # e.g. "RAG", "Agents"
    FEATURE = "feature"         # e.g. "RunnableLambda"

class ClaimStatus(str, Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected" 
    UNKNOWN = "unknown"

# --- Core Graph Objects ---

class Entity(BaseModel):
    """Represents a node in the graph (a noun)."""
    name: str = Field(description="The canonical name of the entity")
    type: EntityType
    description: Optional[str] = Field(default=None, description="Brief summary of what this is")
    aliases: List[str] = Field(default_factory=list, description="Other names used for this entity")

class Evidence(BaseModel):
    """Points back to the specific raw artifact where a claim was made."""
    artifact_id: Optional[str] = Field(default=None, description="ID of the source message (injected by system)")
    excerpt: str = Field(description="The exact quote from the text supporting this claim")
    confidence_score: float = Field(description="0.0 to 1.0 score of how strongly the text supports the claim")

class Claim(BaseModel):
    """Represents an edge or fact in the graph (Subject -> Predicate -> Object)."""
    subject: str = Field(description="Name of the entity the claim is about")
    predicate: str = Field(description="The relationship or action (e.g., 'is maintainer of', 'fixed bug in, or attribute (e.g. 'status', 'version')")
    object: Optional[str] = Field(default="N/A", description="The target entity or value. IF the sentence has no object (e.g., 'It crashed'), convert the verb to the object (Subject: 'It', Predicate: 'status', Object: 'crashed')")
    status: ClaimStatus = Field(default=ClaimStatus.UNKNOWN, description="The state of this claim if it involves a decision")
    evidence: List[Evidence] = Field(description="List of quotes supporting this claim")

class ExtractionResult(BaseModel):
    """The container for the LLM output."""
    entities: List[Entity]
    claims: List[Claim]
