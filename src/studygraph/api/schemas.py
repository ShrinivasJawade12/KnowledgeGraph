"""Request/response models for the study-guide endpoints."""
from typing import List, Optional

from pydantic import BaseModel


class QuizItem(BaseModel):
    question: str
    options: List[str]
    answer_index: int
    explanation: str


class FlashCard(BaseModel):
    front: str   # a term or question
    back: str    # its definition or answer


class GlossaryItem(BaseModel):
    term: str
    definition: str


class StudyGuideResult(BaseModel):
    markdown: str
    quiz: List[QuizItem]
    flashcards: List[FlashCard]
    glossary: List[GlossaryItem]
    objective_notice: str   # set only when the learner's goal note was ignored


class ObjectiveCheck(BaseModel):
    is_valid_learning_preference: bool
    reason: str


class StudyGuideRequest(BaseModel):
    concept_id: str
    scope: str = "neighbors"
    rel_type_filter: Optional[str] = None
    level: str = "intermediate"
    related_mode: str = "detail"
    main_include: List[str] = ["explanation"]
    objective: Optional[str] = None
    big_picture: bool = True
    quiz_count: int = 4
    flashcard_count: int = 6


class RouteGuideRequest(BaseModel):
    concept_ids: List[str]           # already in learning order
    level: str = "intermediate"
    main_include: List[str] = ["explanation"]
    objective: Optional[str] = None
    big_picture: bool = True
    quiz_count: int = 5
    flashcard_count: int = 8
