import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Enum, Text, JSON, Boolean, Table
from sqlalchemy.orm import relationship
import enum
from pgvector.sqlalchemy import Vector

from app.core.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class DocumentStatus(enum.Enum):
    UPLOADING = "UPLOADING"
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    EXTRACTING_TEXT = "EXTRACTING_TEXT"
    GENERATING_EMBEDDINGS = "GENERATING_EMBEDDINGS"
    EXTRACTING_ENTITIES = "EXTRACTING_ENTITIES"
    READY = "READY"
    FAILED = "FAILED"

class ChunkType(enum.Enum):
    TEXT = "TEXT"
    TABLE = "TABLE"
    IMAGE = "IMAGE"
    CHART = "CHART"
    DIAGRAM = "DIAGRAM"
    HEADER = "HEADER"
    FOOTER = "FOOTER"
    EQUATION = "EQUATION"

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=True)
    name = Column(String, nullable=True)
    avatar = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Document(Base):
    __tablename__ = "documents"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    name = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String, nullable=False)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADING)
    error_message = Column(Text, nullable=True)
    page_count = Column(Integer, default=0)
    language = Column(String, nullable=True)
    collection_id = Column(String, ForeignKey("collections.id"), nullable=True)
    document_type = Column(String, default="general_text_image", nullable=True)
    quality_score = Column(Float, nullable=True)
    image_width = Column(Integer, nullable=True)
    image_height = Column(Integer, nullable=True)
    quality_details = Column(JSON, nullable=True)
    preprocessing_details = Column(JSON, nullable=True)
    analysis_report = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    ocr_regions = relationship("OCRRegion", back_populates="document", cascade="all, delete-orphan")
    topics = relationship("DocumentTopic", back_populates="document", cascade="all, delete-orphan")
    corrections = relationship("OCRCorrection", back_populates="document", cascade="all, delete-orphan")
    collection = relationship("Collection", back_populates="documents")

class DocumentPage(Base):
    __tablename__ = "document_pages"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id"), index=True)
    page_number = Column(Integer, nullable=False)
    text = Column(Text, nullable=True)
    image_url = Column(String, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    metadata_ = Column("metadata", JSON, nullable=True)
    
    document = relationship("Document", back_populates="pages")

class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id"), index=True)
    page_id = Column(String, ForeignKey("document_pages.id"), nullable=True)
    content = Column(Text, nullable=False)
    chunk_type = Column(Enum(ChunkType), default=ChunkType.TEXT)
    embedding = Column(Vector(768), nullable=True) # e.g. Gemini embedding dimension stored as vector
    metadata_ = Column("metadata", JSON, nullable=True)
    
    document = relationship("Document", back_populates="chunks")
    page = relationship("DocumentPage")

    @property
    def page_number(self):
        if self.page and self.page.page_number is not None:
            return self.page.page_number
        if self.metadata_ and isinstance(self.metadata_, dict):
            return self.metadata_.get("page_number")
        return None

class Entity(Base):
    __tablename__ = "entities"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=True)
    name = Column(String, index=True)
    type = Column(String, index=True) # e.g., Person, Organization
    description = Column(Text, nullable=True)
    metadata_ = Column("metadata", JSON, nullable=True)

class Concept(Base):
    __tablename__ = "concepts"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=True)
    name = Column(String, index=True)
    description = Column(Text, nullable=True)

class Fact(Base):
    __tablename__ = "facts"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id"), index=True)
    subject = Column(String, index=True)
    predicate = Column(String, index=True)
    object = Column(String, index=True)
    source_chunk_id = Column(String, ForeignKey("document_chunks.id"), nullable=True)
    confidence = Column(Float, nullable=True)

class Relationship(Base):
    __tablename__ = "relationships"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id"), index=True)
    source_entity_id = Column(String, ForeignKey("entities.id"))
    target_entity_id = Column(String, ForeignKey("entities.id"))
    relationship_type = Column(String, index=True)
    source_evidence_id = Column(String, nullable=True)

class Collection(Base):
    __tablename__ = "collections"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    documents = relationship("Document", back_populates="collection")

conversation_documents = Table(
    "conversation_documents",
    Base.metadata,
    Column("conversation_id", String, ForeignKey("conversations.id", ondelete="CASCADE"), primary_key=True, index=True),
    Column("document_id", String, ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True, index=True),
)

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    document_id = Column(String, ForeignKey("documents.id"), nullable=True)
    title = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    documents = relationship("Document", secondary=conversation_documents, backref="linked_conversations")

class Message(Base):
    __tablename__ = "messages"
    id = Column(String, primary_key=True, default=generate_uuid)
    conversation_id = Column(String, ForeignKey("conversations.id"), index=True)
    role = Column(String, nullable=False) # user or assistant
    content = Column(Text, nullable=False)
    attachments = Column(JSON, nullable=True) # [{"type": "document"|"image", "id": "...", "name": "...", "url": "..."}]
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")

class OCRRegion(Base):
    __tablename__ = "ocr_regions"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_id = Column(String, ForeignKey("document_pages.id", ondelete="CASCADE"), nullable=True)
    page_number = Column(Integer, nullable=False, default=1)
    text = Column(Text, nullable=False)
    region_type = Column(String, default="text") # text, table, diagram, chart, heading, signature
    confidence = Column(Float, default=1.0)
    x = Column(Float, nullable=False, default=0.0) # normalized 0.0 - 1.0
    y = Column(Float, nullable=False, default=0.0) # normalized 0.0 - 1.0
    width = Column(Float, nullable=False, default=1.0) # normalized 0.0 - 1.0
    height = Column(Float, nullable=False, default=0.1) # normalized 0.0 - 1.0
    metadata_ = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    document = relationship("Document", back_populates="ocr_regions")

class LearningSession(Base):
    __tablename__ = "learning_sessions"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String, nullable=False)
    difficulty = Column(String, default="intermediate") # beginner, intermediate, advanced
    summary = Column(Text, nullable=True)
    simple_explanation = Column(Text, nullable=True)
    deep_dive = Column(Text, nullable=True)
    key_terms = Column(JSON, nullable=True) # [{"term": "...", "definition": "..."}]
    real_world_examples = Column(JSON, nullable=True) # ["...", "..."]
    learning_sequence = Column(JSON, nullable=True) # ["Step 1: ...", "Step 2: ..."]
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    quizzes = relationship("LearningQuiz", back_populates="session", cascade="all, delete-orphan")

class LearningQuiz(Base):
    __tablename__ = "learning_quizzes"
    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(String, ForeignKey("learning_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=False) # list of string options
    correct_index = Column(Integer, nullable=False, default=0)
    explanation = Column(Text, nullable=True)
    user_selected_index = Column(Integer, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    
    session = relationship("LearningSession", back_populates="quizzes")

class DocumentTopic(Base):
    __tablename__ = "document_topics"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = Column(String, nullable=False, index=True) # e.g. "topic_001"
    title = Column(String, nullable=False)
    module = Column(String, nullable=False, default="Module 1")
    parent_topic = Column(String, nullable=True)
    order = Column(Integer, nullable=False, default=1)
    start_page = Column(Integer, nullable=False, default=1)
    end_page = Column(Integer, nullable=False, default=1)
    source_chunk_ids = Column(JSON, nullable=True) # list of chunk UUIDs
    summary = Column(Text, nullable=True)
    prerequisites = Column(JSON, nullable=True) # list of strings
    related_topics = Column(JSON, nullable=True) # list of strings
    difficulty = Column(String, default="intermediate") # beginner, intermediate, advanced
    estimated_learning_time = Column(String, default="12 mins")
    visual_type = Column(String, default="concept_card") # concept_card, process_animation, technical_diagram, formula, flowchart, comparison, network_graph, timeline, code, table
    is_validated = Column(Boolean, default=True) # SOURCE GROUNDED
    evidence_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document = relationship("Document", back_populates="topics")

class VideoJob(Base):
    __tablename__ = "video_jobs"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True)
    topic_id = Column(String, nullable=True, index=True)
    title = Column(String, nullable=False)
    topic = Column(String, nullable=False)
    module = Column(String, nullable=True)
    scope = Column(String, default="topic") # topic, module, course
    requested_duration = Column(Integer, default=60) # seconds
    difficulty = Column(String, default="intermediate")
    visual_style = Column(String, default="cosmic_dark")
    status = Column(String, default="QUEUED", index=True) # QUEUED, PLANNING, SCRIPTING, STORYBOARDING, GENERATING_ASSETS, READY, FAILED, CANCELLED
    progress = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    script_text = Column(Text, nullable=True)
    video_url = Column(String, nullable=True)
    thumbnail_url = Column(String, nullable=True)
    metadata_ = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    scenes = relationship("VideoScene", back_populates="video_job", cascade="all, delete-orphan")

class VideoScene(Base):
    __tablename__ = "video_scenes"
    id = Column(String, primary_key=True, default=generate_uuid)
    video_job_id = Column(String, ForeignKey("video_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    scene_order = Column(Integer, nullable=False, default=1)
    scene_type = Column(String, default="concept") # intro, concept, breakdown, visual, example, conclusion, quiz
    title = Column(String, nullable=False)
    narration = Column(Text, nullable=False)
    on_screen_text = Column(JSON, nullable=True)
    visual_description = Column(Text, nullable=True)
    visual_type = Column(String, default="concept_card")
    visual_svg = Column(Text, nullable=True)
    quiz_data = Column(JSON, nullable=True)
    source_pages = Column(JSON, nullable=True)
    source_chunks = Column(JSON, nullable=True)
    duration = Column(Float, default=10.0) # seconds
    asset_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    video_job = relationship("VideoJob", back_populates="scenes")

class ExternalRecommendation(Base):
    __tablename__ = "external_recommendations"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=True, index=True)
    topic_id = Column(String, nullable=True, index=True)
    topic = Column(String, index=True, nullable=False)
    source_topic = Column(String, nullable=True)
    page_range = Column(String, nullable=True)
    search_query = Column(String, nullable=True, index=True)
    category = Column(String, default="LEARN_THIS") # LEARN_THIS, BEFORE_THIS, GO_DEEPER, NEXT_TOPIC
    title = Column(String, nullable=False)
    url = Column(String, nullable=False)
    thumbnail_url = Column(String, nullable=True)
    channel = Column(String, nullable=True)
    duration = Column(String, nullable=True)
    relevance_explanation = Column(Text, nullable=True)
    why_recommended = Column(JSON, nullable=True)
    difficulty = Column(String, default="all")
    created_at = Column(DateTime, default=datetime.utcnow)

class OCRCorrection(Base):
    """
    Stores verified user/expert corrections separately from original model OCR outputs.
    Ensures model outputs remain auditable while downstream processing uses corrected ground truth.
    """
    __tablename__ = "ocr_corrections"
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    region_id = Column(String, ForeignKey("ocr_regions.id", ondelete="SET NULL"), nullable=True, index=True)
    page_number = Column(Integer, nullable=False, default=1)
    original_text = Column(Text, nullable=False)
    corrected_text = Column(Text, nullable=False)
    corrected_by = Column(String, nullable=True) # User ID or Email
    reviewer_role = Column(String, default="user") # user, pharmacist, doctor, admin
    is_verified = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    metadata_ = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document = relationship("Document", back_populates="corrections")
    region = relationship("OCRRegion")


class TrainingDataset(Base):
    """
    Manages custom user datasets for handwriting, prescription, and Indic OCR model training.
    """
    __tablename__ = "training_datasets"
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    language = Column(String, default="en-hi") # "en", "hi", "en-hi"
    script = Column(String, default="Devanagari/Latin")
    version = Column(String, default="1.0.0")
    is_frozen = Column(Boolean, default=False)
    total_samples = Column(Integer, default=0)
    verified_samples = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    samples = relationship("DatasetSample", back_populates="dataset", cascade="all, delete-orphan")
    jobs = relationship("TrainingJob", back_populates="dataset", cascade="all, delete-orphan")


class DatasetSample(Base):
    """
    Single uploaded prescription or handwritten document image inside a TrainingDataset.
    """
    __tablename__ = "dataset_samples"
    id = Column(String, primary_key=True, default=generate_uuid)
    dataset_id = Column(String, ForeignKey("training_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    image_path = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    split = Column(String, default="train") # "train", "val", "test"
    is_verified = Column(Boolean, default=False)
    is_unreadable = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("TrainingDataset", back_populates="samples")
    annotations = relationship("DatasetAnnotation", back_populates="sample", cascade="all, delete-orphan")


class DatasetAnnotation(Base):
    """
    Line-level or word-level bounding box and human-verified ground-truth transcription.
    """
    __tablename__ = "dataset_annotations"
    id = Column(String, primary_key=True, default=generate_uuid)
    sample_id = Column(String, ForeignKey("dataset_samples.id", ondelete="CASCADE"), nullable=False, index=True)
    bbox_x = Column(Float, nullable=False, default=0.0) # normalized 0.0 - 1.0
    bbox_y = Column(Float, nullable=False, default=0.0) # normalized 0.0 - 1.0
    bbox_w = Column(Float, nullable=False, default=1.0) # normalized 0.0 - 1.0
    bbox_h = Column(Float, nullable=False, default=0.1) # normalized 0.0 - 1.0
    crop_path = Column(String, nullable=True)
    ground_truth_transcription = Column(Text, nullable=False)
    language = Column(String, default="en") # "en", "hi", "latin"
    is_medicine_name = Column(Boolean, default=False)
    is_dosage = Column(Boolean, default=False)
    is_unreadable = Column(Boolean, default=False)
    verified_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    sample = relationship("DatasetSample", back_populates="annotations")


class TrainingJob(Base):
    """
    Asynchronous backend model fine-tuning job and evaluation tracker.
    """
    __tablename__ = "training_jobs"
    id = Column(String, primary_key=True, default=generate_uuid)
    dataset_id = Column(String, ForeignKey("training_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    model_type = Column(String, default="microsoft/trocr-base-handwritten") # "microsoft/trocr-base-handwritten", "indic_devanagari_v5"
    status = Column(String, default="QUEUED", index=True) # QUEUED, RUNNING, PAUSED, COMPLETED, FAILED, CANCELLED
    current_epoch = Column(Integer, default=0)
    total_epochs = Column(Integer, default=10)
    batch_size = Column(Integer, default=4)
    learning_rate = Column(Float, default=5e-5)
    device = Column(String, default="cpu")
    train_loss = Column(Float, nullable=True)
    val_loss = Column(Float, nullable=True)
    cer = Column(Float, nullable=True) # Character Error Rate
    wer = Column(Float, nullable=True) # Word Error Rate
    exact_match_accuracy = Column(Float, nullable=True)
    medicine_name_accuracy = Column(Float, nullable=True)
    dosage_accuracy = Column(Float, nullable=True)
    checkpoints_saved = Column(JSON, nullable=True) # list of checkpoint paths
    training_logs = Column(JSON, nullable=True) # [{"epoch": 1, "step": 10, "loss": 0.42, "time": "..."}]
    output_model_dir = Column(String, nullable=True)
    hardware_telemetry = Column(JSON, nullable=True) # {"cpu_usage_pct": 45, "ram_used_gb": 4.2, "gpu": null}
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    dataset = relationship("TrainingDataset", back_populates="jobs")

