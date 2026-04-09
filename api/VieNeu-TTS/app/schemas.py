"""Pydantic request/response schemas."""

from typing import Optional, List
from pydantic import BaseModel, Field


class InitRequest(BaseModel):
    """Initialize or switch TTS engine."""
    mode: str = Field("turbo", description="turbo | turbo_gpu | standard | fast | remote | xpu")
    backbone_repo: Optional[str] = Field(None, description="HuggingFace repo or local path")
    backbone_device: str = "cpu"
    codec_repo: Optional[str] = None
    codec_device: str = "cpu"
    decoder_repo: Optional[str] = None
    encoder_repo: Optional[str] = None
    hf_token: Optional[str] = None
    memory_util: float = Field(0.3, ge=0.0, le=1.0, description="GPU memory util for LMDeploy")
    tp: int = Field(1, ge=1, description="Tensor parallel size")
    enable_prefix_caching: bool = False
    enable_triton: bool = True
    backend: str = Field("standard", description="turbo_gpu backend: standard | lmdeploy")


class SynthesizeRequest(BaseModel):
    """Text-to-speech with preset voice."""
    text: str = Field(..., min_length=1, max_length=10000)
    voice_id: Optional[str] = Field(None, description="Preset voice ID")
    ref_text: Optional[str] = Field(None, description="Reference text for custom voice")
    temperature: float = Field(0.4, ge=0.0, le=2.0)
    top_k: int = Field(50, ge=1, le=500)
    max_chars: int = Field(256, ge=50, le=1000)
    silence_p: float = Field(0.15, ge=0.0, le=2.0, description="Silence between chunks (s)")
    crossfade_p: float = Field(0.0, ge=0.0, le=1.0, description="Crossfade between chunks (s)")
    skip_normalize: bool = False
    apply_watermark: bool = True


class StreamRequest(BaseModel):
    """Stream audio in real-time."""
    text: str = Field(..., min_length=1, max_length=10000)
    voice_id: Optional[str] = None
    ref_text: Optional[str] = None
    temperature: float = Field(0.4, ge=0.0, le=2.0)
    top_k: int = Field(50, ge=1, le=500)
    max_chars: int = Field(256, ge=50, le=1000)
    skip_normalize: bool = False


class BatchRequest(BaseModel):
    """Batch synthesis of multiple texts."""
    texts: List[str] = Field(..., min_length=1)
    voice_id: Optional[str] = None
    ref_text: Optional[str] = None
    temperature: float = Field(1.0, ge=0.0, le=2.0)
    top_k: int = Field(50, ge=1, le=500)
    max_batch_size: int = Field(4, ge=1, le=32)
    skip_normalize: bool = False
    apply_watermark: bool = True


class LoraRequest(BaseModel):
    """Load a LoRA adapter (standard mode only)."""
    lora_repo_id: str
    hf_token: Optional[str] = None


class UrlExtractRequest(BaseModel):
    """Extract article text from a URL."""
    url: str
    max_chars: int = Field(5000, le=20000)
