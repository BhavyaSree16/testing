"""
Dreaded Meeting Escape Hatch - Core Detection Engine

This module provides AI-powered detection of stale/unproductive meetings
by analyzing conversation flow, engagement metrics, and content relevance.
"""

import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Tuple
from datetime import datetime


class MeetingState(Enum):
    """Possible states of a meeting."""
    ACTIVE = "active"
    STALE = "stale"
    UNPRODUCTIVE = "unproductive"
    ENDED = "ended"


class EscapeScenarioType(Enum):
    """Types of escape scenarios available."""
    SCHEDULING_CONFLICT = "scheduling_conflict"
    TECHNICAL_ISSUE = "technical_issue"
    URGENT_MATTER = "urgent_matter"
    PRODUCTIVE_HANDOFF = "productive_handoff"


@dataclass
class Participant:
    """Represents a meeting participant."""
    id: str
    name: str
    is_speaking: bool = False
    last_spoke_at: Optional[datetime] = None
    speaking_duration: float = 0.0  # in seconds
    engagement_score: float = 1.0  # 0.0 to 1.0


@dataclass
class ConversationSegment:
    """A segment of conversation for analysis."""
    timestamp: datetime
    speaker_id: str
    text: str
    duration: float  # seconds


@dataclass
class MeetingMetrics:
    """Metrics collected during a meeting."""
    total_duration: float = 0.0
    active_speaking_time: float = 0.0
    silent_time: float = 0.0
    interruption_count: int = 0
    topic_changes: int = 0
    action_items_identified: int = 0
    decision_points: int = 0
    participant_engagement_avg: float = 1.0
    repetition_detected: bool = False
    circular_discussion: bool = False


@dataclass
class DetectionResult:
    """Result of meeting staleness detection."""
    state: MeetingState
    confidence: float  # 0.0 to 1.0
    reasons: List[str] = field(default_factory=list)
    recommended_action: Optional[EscapeScenarioType] = None
    urgency_level: str = "low"  # low, medium, high


class StaleMeetingDetector:
    """
    Detects stale or unproductive meetings using various heuristics.
    
    This class analyzes conversation patterns, engagement levels, and
    content relevance to determine if a meeting should continue.
    """
    
    # Thresholds for detection
    SILENCE_THRESHOLD_SECONDS = 30.0
    LOW_ENGAGEMENT_THRESHOLD = 0.3
    REPETITION_WORD_THRESHOLD = 0.4
    CIRCULAR_DISCUSSION_TURN_THRESHOLD = 5
    
    # Keywords indicating productivity
    PRODUCTIVE_KEYWORDS = [
        "decision", "action item", "next step", "deliverable", 
        "deadline", "assign", "owner", "complete", "done"
    ]
    
    # Keywords indicating unproductive discussion
    UNPRODUCTIVE_KEYWORDS = [
        "circling back", "as I said before", "like I mentioned",
        "to recap", "again", "still discussing", "haven't decided"
    ]
    
    def __init__(self):
        self.conversation_history: List[ConversationSegment] = []
        self.participants: Dict[str, Participant] = {}
        self.meeting_start_time: Optional[datetime] = None
        self.topics_discussed: List[str] = []
        self.recent_phrases: List[str] = []
        
    def start_meeting(self, participants: List[Participant]) -> None:
        """Initialize tracking for a new meeting."""
        self.meeting_start_time = datetime.now()
        self.participants = {p.id: p for p in participants}
        self.conversation_history = []
        self.topics_discussed = []
        self.recent_phrases = []
        
    def add_conversation_segment(
        self, 
        speaker_id: str, 
        text: str, 
        duration: float
    ) -> None:
        """Add a conversation segment for analysis."""
        segment = ConversationSegment(
            timestamp=datetime.now(),
            speaker_id=speaker_id,
            text=text.lower(),
            duration=duration
        )
        self.conversation_history.append(segment)
        self._update_participant_stats(speaker_id, duration)
        self._analyze_content(text)
        
    def _update_participant_stats(self, speaker_id: str, duration: float) -> None:
        """Update statistics for a participant."""
        if speaker_id in self.participants:
            participant = self.participants[speaker_id]
            participant.last_spoke_at = datetime.now()
            participant.speaking_duration += duration
            participant.is_speaking = True
            
    def _analyze_content(self, text: str) -> None:
        """Analyze conversation content for patterns."""
        text_lower = text.lower()
        
        # Track recent phrases for repetition detection
        self.recent_phrases.append(text_lower)
        if len(self.recent_phrases) > 20:
            self.recent_phrases.pop(0)
            
        # Check for productive keywords
        for keyword in self.PRODUCTIVE_KEYWORDS:
            if keyword in text_lower:
                pass  # Will be counted in metrics
                
        # Check for unproductive keywords
        for keyword in self.UNPRODUCTIVE_KEYWORDS:
            if keyword in text_lower:
                pass  # Will be counted in metrics
                
    def calculate_metrics(self) -> MeetingMetrics:
        """Calculate current meeting metrics."""
        metrics = MeetingMetrics()
        
        if not self.meeting_start_time:
            return metrics
            
        # Calculate total duration
        metrics.total_duration = (
            datetime.now() - self.meeting_start_time
        ).total_seconds()
        
        # Analyze conversation segments
        if self.conversation_history:
            total_speaking_time = sum(
                seg.duration for seg in self.conversation_history
            )
            metrics.active_speaking_time = total_speaking_time
            metrics.silent_time = max(
                0, metrics.total_duration - total_speaking_time
            )
            
        # Count productive indicators
        for segment in self.conversation_history:
            text = segment.text
            for keyword in self.PRODUCTIVE_KEYWORDS:
                if keyword in text:
                    metrics.action_items_identified += 1
                    break
                    
            for keyword in self.UNPRODUCTIVE_KEYWORDS:
                if keyword in text:
                    metrics.repetition_detected = True
                    break
        
        # Calculate average engagement
        if self.participants:
            engagement_scores = [
                p.engagement_score for p in self.participants.values()
            ]
            metrics.participant_engagement_avg = (
                sum(engagement_scores) / len(engagement_scores)
            )
            
        # Detect circular discussion
        metrics.circular_discussion = self._detect_circular_discussion()
        
        return metrics
    
    def _detect_circular_discussion(self) -> bool:
        """Detect if the conversation is going in circles."""
        if len(self.recent_phrases) < self.CIRCULAR_DISCUSSION_TURN_THRESHOLD:
            return False
            
        # Simple similarity check for recent phrases
        recent = self.recent_phrases[-self.CIRCULAR_DISCUSSION_TURN_THRESHOLD:]
        
        # Check if phrases are too similar (indicating repetition)
        similarity_count = 0
        for i in range(len(recent) - 1):
            if self._phrase_similarity(recent[i], recent[i + 1]) > 0.6:
                similarity_count += 1
                
        return similarity_count >= 2
    
    def _phrase_similarity(self, phrase1: str, phrase2: str) -> float:
        """Calculate simple similarity between two phrases."""
        words1 = set(phrase1.split())
        words2 = set(phrase2.split())
        
        if not words1 or not words2:
            return 0.0
            
        intersection = words1 & words2
        union = words1 | words2
        
        return len(intersection) / len(union) if union else 0.0
    
    def detect_staleness(self) -> DetectionResult:
        """
        Analyze the meeting and determine if it's stale/unproductive.
        
        Returns:
            DetectionResult with state, confidence, and recommendations
        """
        metrics = self.calculate_metrics()
        reasons = []
        confidence = 0.0
        recommended_action = None
        
        # Check for extended silence
        if metrics.silent_time > self.SILENCE_THRESHOLD_SECONDS * 2:
            reasons.append("Extended silence detected")
            confidence += 0.2
            
        # Check for low engagement
        if metrics.participant_engagement_avg < self.LOW_ENGAGEMENT_THRESHOLD:
            reasons.append("Low participant engagement")
            confidence += 0.25
            
        # Check for repetition without progress
        if metrics.repetition_detected and metrics.action_items_identified == 0:
            reasons.append("Repetitive discussion without action items")
            confidence += 0.3
            recommended_action = EscapeScenarioType.PRODUCTIVE_HANDOFF
            
        # Check for circular discussion
        if metrics.circular_discussion:
            reasons.append("Circular discussion detected")
            confidence += 0.35
            recommended_action = EscapeScenarioType.PRODUCTIVE_HANDOFF
            
        # Check duration vs productivity ratio
        if metrics.total_duration > 1800:  # 30 minutes
            productivity_ratio = (
                metrics.action_items_identified / 
                max(1, metrics.total_duration / 300)  # per 5 minutes
            )
            if productivity_ratio < 0.5:
                reasons.append("Low productivity relative to duration")
                confidence += 0.3
                if not recommended_action:
                    recommended_action = EscapeScenarioType.SCHEDULING_CONFLICT
        
        # Determine state
        if confidence >= 0.6:
            state = MeetingState.UNPRODUCTIVE
            urgency_level = "high"
        elif confidence >= 0.4:
            state = MeetingState.STALE
            urgency_level = "medium"
        else:
            state = MeetingState.ACTIVE
            urgency_level = "low"
            
        # Default recommendation if none selected
        if not recommended_action and state != MeetingState.ACTIVE:
            recommended_action = EscapeScenarioType.TECHNICAL_ISSUE
            
        return DetectionResult(
            state=state,
            confidence=min(confidence, 1.0),
            reasons=reasons,
            recommended_action=recommended_action,
            urgency_level=urgency_level
        )


class EngagementTracker:
    """Tracks participant engagement levels."""
    
    def __init__(self):
        self.engagement_data: Dict[str, List[float]] = {}
        
    def update_engagement(
        self, 
        participant_id: str, 
        factors: Dict[str, float]
    ) -> float:
        """
        Update engagement score for a participant.
        
        Factors may include:
        - camera_on: 1.0 if camera is on, 0.0 otherwise
        - screen_sharing: 1.0 if sharing screen
        - chat_activity: 0.0-1.0 based on chat participation
        - response_time: 0.0-1.0 based on how quickly they respond
        - facial_expression_score: 0.0-1.0 from AI analysis
        """
        weights = {
            'camera_on': 0.2,
            'screen_sharing': 0.15,
            'chat_activity': 0.15,
            'response_time': 0.2,
            'facial_expression_score': 0.3
        }
        
        score = sum(
            factors.get(key, 0.0) * weight 
            for key, weight in weights.items()
        )
        
        if participant_id not in self.engagement_data:
            self.engagement_data[participant_id] = []
            
        self.engagement_data[participant_id].append(score)
        
        # Keep only last 20 readings
        if len(self.engagement_data[participant_id]) > 20:
            self.engagement_data[participant_id].pop(0)
            
        # Return rolling average
        return sum(self.engagement_data[participant_id]) / len(
            self.engagement_data[participant_id]
        )
    
    def get_average_engagement(self) -> float:
        """Get average engagement across all participants."""
        if not self.engagement_data:
            return 1.0
            
        all_scores = []
        for scores in self.engagement_data.values():
            if scores:
                all_scores.append(scores[-1])
                
        return sum(all_scores) / len(all_scores) if all_scores else 1.0
