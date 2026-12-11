"""Core research-agent package (provider- and topic-agnostic)."""

from .orchestrator import ResearchAgent
from .topic_loader import TopicConfig, load_topic

__all__ = ["ResearchAgent", "TopicConfig", "load_topic"]
