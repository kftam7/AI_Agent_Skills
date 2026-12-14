"""Core research-agent package (provider- and topic-agnostic)."""

from .orchestrator import ResearchAgent, ResearchResult
from .topic_loader import TopicConfig, load_topic

__all__ = ["ResearchAgent", "ResearchResult", "TopicConfig", "load_topic"]
