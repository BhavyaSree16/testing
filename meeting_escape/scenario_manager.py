"""
Dreaded Meeting Escape Hatch - Scenario Manager

This module manages escape scenarios, generates appropriate excuses,
and handles the graceful exit workflow.
"""

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable
from enum import Enum

from detection_engine import EscapeScenarioType, DetectionResult


class ExitMethod(Enum):
    """Methods for exiting a meeting."""
    MANUAL = "manual"
    AUTO_WITH_CONFIRMATION = "auto_with_confirmation"
    AUTO_IMMEDIATE = "auto_immediate"


@dataclass
class EscapeScenario:
    """Represents an escape scenario with details."""
    scenario_type: EscapeScenarioType
    title: str
    description: str
    message_template: str
    followup_action: str
    credibility_score: float  # 0.0 to 1.0, how believable it is
    cooldown_minutes: int = 60  # Minimum time before reusing
    last_used: Optional[datetime] = None
    
    def is_available(self) -> bool:
        """Check if this scenario is available to use."""
        if self.last_used is None:
            return True
        elapsed = (datetime.now() - self.last_used).total_seconds() / 60
        return elapsed >= self.cooldown_minutes


@dataclass
class ExitPlan:
    """A complete plan for exiting a meeting."""
    scenario: EscapeScenario
    exit_message: str
    followup_email: str
    exit_time: datetime
    notification_method: str
    auto_actions: List[str] = field(default_factory=list)


class ScenarioManager:
    """
    Manages escape scenarios and selects appropriate ones based on context.
    """
    
    def __init__(self):
        self.scenarios: Dict[EscapeScenarioType, List[EscapeScenario]] = {}
        self._initialize_scenarios()
        self.usage_history: List[Dict] = []
        
    def _initialize_scenarios(self) -> None:
        """Initialize the library of escape scenarios."""
        
        # Scheduling Conflict Scenarios
        self.scenarios[EscapeScenarioType.SCHEDULING_CONFLICT] = [
            EscapeScenario(
                scenario_type=EscapeScenarioType.SCHEDULING_CONFLICT,
                title="Double-Booked Meeting",
                description="Another meeting was scheduled at the same time",
                message_template=(
                    "I apologize, but I've just been alerted to a scheduling "
                    "conflict with another meeting that requires my attendance. "
                    "I need to drop off now."
                ),
                followup_action="Send calendar invite for reschedule",
                credibility_score=0.85,
                cooldown_minutes=120
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.SCHEDULING_CONFLICT,
                title="Executive Escalation",
                description="Urgent meeting called by leadership",
                message_template=(
                    "I'm sorry to interrupt, but I've been pulled into an "
                    "urgent leadership meeting that requires immediate attention. "
                    "Let's continue this asynchronously."
                ),
                followup_action="Send summary email with action items",
                credibility_score=0.9,
                cooldown_minutes=240
            ),
        ]
        
        # Technical Issue Scenarios
        self.scenarios[EscapeScenarioType.TECHNICAL_ISSUE] = [
            EscapeScenario(
                scenario_type=EscapeScenarioType.TECHNICAL_ISSUE,
                title="Connection Problems",
                description="Internet or connection issues",
                message_template=(
                    "My connection seems to be unstable. I'm experiencing "
                    "significant lag and audio issues. Let me reconnect or "
                    "we can continue via chat."
                ),
                followup_action="Send meeting notes via email",
                credibility_score=0.75,
                cooldown_minutes=30
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.TECHNICAL_ISSUE,
                title="System Update Required",
                description="Critical system update forcing restart",
                message_template=(
                    "I'm getting a critical system update notification that "
                    "requires an immediate restart. I'll need to drop off now."
                ),
                followup_action="Follow up on key discussion points",
                credibility_score=0.7,
                cooldown_minutes=180
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.TECHNICAL_ISSUE,
                title="Power/Battery Emergency",
                description="Low battery or power outage",
                message_template=(
                    "My battery is critically low and I don't have access to "
                    "a charger at the moment. I need to disconnect to preserve "
                    "my device for other urgent work."
                ),
                followup_action="Resume when charged",
                credibility_score=0.8,
                cooldown_minutes=90
            ),
        ]
        
        # Urgent Matter Scenarios
        self.scenarios[EscapeScenarioType.URGENT_MATTER] = [
            EscapeScenario(
                scenario_type=EscapeScenarioType.URGENT_MATTER,
                title="Client Emergency",
                description="Urgent client issue requiring attention",
                message_template=(
                    "I apologize, but I've just been notified of an urgent "
                    "client matter that requires my immediate attention. "
                    "I need to step away now."
                ),
                followup_action="Delegate followup tasks",
                credibility_score=0.9,
                cooldown_minutes=180
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.URGENT_MATTER,
                title="Production Issue",
                description="Critical production/system incident",
                message_template=(
                    "I'm being alerted to a production incident that needs "
                    "immediate triage. I have to drop and join the incident call."
                ),
                followup_action="Share incident updates later",
                credibility_score=0.95,
                cooldown_minutes=240
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.URGENT_MATTER,
                title="Personal Emergency",
                description="Unexpected personal situation",
                message_template=(
                    "I apologize for the abrupt exit, but I have a personal "
                    "matter that requires my immediate attention. Thank you "
                    "for understanding."
                ),
                followup_action="Minimal - respect privacy",
                credibility_score=0.85,
                cooldown_minutes=480
            ),
        ]
        
        # Productive Handoff Scenarios
        self.scenarios[EscapeScenarioType.PRODUCTIVE_HANDOFF] = [
            EscapeScenario(
                scenario_type=EscapeScenarioType.PRODUCTIVE_HANDOFF,
                title="Action Item Summary",
                description="Summarize and delegate remaining work",
                message_template=(
                    "I think we've covered the key points. Let me summarize "
                    "the action items and we can continue the rest async to "
                    "respect everyone's time."
                ),
                followup_action="Send detailed summary with owners",
                credibility_score=0.95,
                cooldown_minutes=0
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.PRODUCTIVE_HANDOFF,
                title="Decision Made - Execute",
                description="Key decision reached, time to execute",
                message_template=(
                    "Great, we've made the key decision. I should get started "
                    "on implementation right away. Let's sync up once there's "
                    "progress to report."
                ),
                followup_action="Begin execution immediately",
                credibility_score=0.9,
                cooldown_minutes=0
            ),
            EscapeScenario(
                scenario_type=EscapeScenarioType.PRODUCTIVE_HANDOFF,
                title="Diminishing Returns",
                description="Meeting past point of productivity",
                message_template=(
                    "I want to be respectful of everyone's time. I think we've "
                    "extracted the key value from this discussion. Shall we "
                    "wrap up and continue any remaining items via email?"
                ),
                followup_action="Document decisions and next steps",
                credibility_score=0.8,
                cooldown_minutes=60
            ),
        ]
        
    def get_available_scenarios(
        self, 
        scenario_type: Optional[EscapeScenarioType] = None
    ) -> List[EscapeScenario]:
        """Get all available scenarios, optionally filtered by type."""
        if scenario_type:
            scenarios = self.scenarios.get(scenario_type, [])
        else:
            scenarios = []
            for scenario_list in self.scenarios.values():
                scenarios.extend(scenario_list)
                
        return [s for s in scenarios if s.is_available()]
    
    def select_best_scenario(
        self, 
        detection_result: DetectionResult,
        context: Dict
    ) -> EscapeScenario:
        """
        Select the best scenario based on detection results and context.
        
        Args:
            detection_result: Result from staleness detection
            context: Additional context (time of day, meeting type, etc.)
            
        Returns:
            The best EscapeScenario for the situation
        """
        # If detection recommends a specific type, prioritize it
        if detection_result.recommended_action:
            available = self.get_available_scenarios(
                detection_result.recommended_action
            )
            if available:
                # Select highest credibility scenario
                return max(available, key=lambda s: s.credibility_score)
        
        # Fallback: select based on urgency level
        urgency = detection_result.urgency_level
        
        if urgency == "high":
            # Prefer urgent matters or technical issues
            priority_types = [
                EscapeScenarioType.URGENT_MATTER,
                EscapeScenarioType.TECHNICAL_ISSUE
            ]
        elif urgency == "medium":
            # Prefer scheduling conflicts or productive handoffs
            priority_types = [
                EscapeScenarioType.PRODUCTIVE_HANDOFF,
                EscapeScenarioType.SCHEDULING_CONFLICT
            ]
        else:
            # Low urgency - prefer productive handoffs
            priority_types = [EscapeScenarioType.PRODUCTIVE_HANDOFF]
            
        for scenario_type in priority_types:
            available = self.get_available_scenarios(scenario_type)
            if available:
                return max(available, key=lambda s: s.credibility_score)
                
        # Last resort: return any available scenario
        all_available = self.get_available_scenarios()
        if all_available:
            return max(all_available, key=lambda s: s.credibility_score)
            
        # No scenarios available - create a generic one
        return self._create_generic_scenario()
    
    def _create_generic_scenario(self) -> EscapeScenario:
        """Create a generic fallback scenario."""
        return EscapeScenario(
            scenario_type=EscapeScenarioType.TECHNICAL_ISSUE,
            title="Generic Issue",
            description="Unspecified technical difficulty",
            message_template=(
                "I'm experiencing some technical difficulties and need to "
                "step away briefly. Please continue without me."
            ),
            followup_action="Follow up as soon as possible",
            credibility_score=0.5,
            cooldown_minutes=30
        )
    
    def generate_exit_plan(
        self, 
        scenario: EscapeScenario,
        meeting_context: Dict
    ) -> ExitPlan:
        """
        Generate a complete exit plan based on the selected scenario.
        
        Args:
            scenario: The selected escape scenario
            meeting_context: Context about the current meeting
            
        Returns:
            Complete ExitPlan with all necessary details
        """
        # Customize the exit message based on context
        exit_message = scenario.message_template
        
        # Add personalized elements if available
        if meeting_context.get("meeting_name"):
            exit_message += f" Regarding '{meeting_context['meeting_name']}', "
            exit_message += "I'll review the recording and follow up."
            
        # Generate followup email
        followup_email = self._generate_followup_email(
            scenario, 
            meeting_context
        )
        
        # Determine auto-actions
        auto_actions = []
        if "calendar" in scenario.followup_action.lower():
            auto_actions.append("schedule_followup")
        if "email" in scenario.followup_action.lower():
            auto_actions.append("send_summary_email")
        if "delegate" in scenario.followup_action.lower():
            auto_actions.append("assign_action_items")
            
        # Mark scenario as used
        scenario.last_used = datetime.now()
        
        # Record usage
        self.usage_history.append({
            "scenario": scenario.title,
            "timestamp": datetime.now(),
            "meeting_context": meeting_context.get("meeting_id", "unknown")
        })
        
        return ExitPlan(
            scenario=scenario,
            exit_message=exit_message,
            followup_email=followup_email,
            exit_time=datetime.now(),
            notification_method="chat_and_audio",
            auto_actions=auto_actions
        )
    
    def _generate_followup_email(
        self, 
        scenario: EscapeScenario,
        context: Dict
    ) -> str:
        """Generate a followup email based on the scenario."""
        subject = f"Follow-up: {context.get('meeting_name', 'Our Meeting')}"
        
        body = f"""
Dear Team,

Thank you for the productive discussion today. As mentioned, I had to step away 
due to {scenario.description.lower()}.

{scenario.followup_action}.

Key takeaways from my perspective:
- [To be filled based on meeting content]

Please let me know if there are any action items for me.

Best regards,
{context.get('user_name', 'Team Member')}
        """.strip()
        
        return f"Subject: {subject}\n\n{body}"
    
    def record_usage(self, scenario: EscapeScenario, success: bool) -> None:
        """Record the usage of a scenario for analytics."""
        # Could be extended to track success rates and adjust credibility
        pass


class NotificationManager:
    """
    Handles different notification methods for alerting the user
    about detected stale meetings and executing exits.
    """
    
    def __init__(self):
        self.callbacks: Dict[str, Callable] = {}
        
    def register_callback(self, method: str, callback: Callable) -> None:
        """Register a callback for a notification method."""
        self.callbacks[method] = callback
        
    def send_notification(
        self, 
        method: str, 
        message: str, 
        urgency: str = "low"
    ) -> bool:
        """Send a notification using the specified method."""
        if method in self.callbacks:
            try:
                self.callbacks[method](message, urgency)
                return True
            except Exception:
                return False
        return False
    
    def trigger_subtle_alert(self, detection_result: DetectionResult) -> None:
        """Trigger a subtle alert for the user about a detected stale meeting."""
        if detection_result.state.value == "active":
            return
            
        urgency_map = {
            "low": "subtle",
            "medium": "noticeable", 
            "high": "prominent"
        }
        
        message = (
            f"Meeting appears {detection_result.state.value} "
            f"({detection_result.confidence:.0%} confidence). "
            f"Reasons: {', '.join(detection_result.reasons)}"
        )
        
        # Try multiple notification methods
        for method in ["visual", "haptic", "keyboard_shortcut"]:
            self.send_notification(method, message, urgency_map.get(
                detection_result.urgency_level, "low"
            ))
    
    def execute_exit_notification(self, exit_plan: ExitPlan) -> None:
        """Execute the notification for leaving the meeting."""
        message = exit_plan.exit_message
        
        # Send via chat if available
        self.send_notification("chat", message, "medium")
        
        # Optionally announce via audio
        if exit_plan.notification_method == "chat_and_audio":
            self.send_notification("audio", message, "medium")
