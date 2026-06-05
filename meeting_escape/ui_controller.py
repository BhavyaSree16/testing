"""
Dreaded Meeting Escape Hatch - UI Controller

This module handles the user interface logic, wireframe rendering,
and interaction flow for the escape hatch feature.
"""

from dataclasses import dataclass
from typing import List, Dict, Optional, Callable
from datetime import datetime
from enum import Enum

from detection_engine import (
    StaleMeetingDetector, 
    DetectionResult, 
    MeetingState,
    Participant,
    EscapeScenarioType
)
from scenario_manager import (
    ScenarioManager, 
    ExitPlan, 
    NotificationManager,
    EscapeScenario
)


class UIState(Enum):
    """Possible states of the UI."""
    MONITORING = "monitoring"
    ALERT_VISIBLE = "alert_visible"
    SCENARIO_SELECTION = "scenario_selection"
    CONFIRMING_EXIT = "confirming_exit"
    EXECUTING_EXIT = "executing_exit"
    EXIT_COMPLETE = "exit_complete"


@dataclass
class UIMessage:
    """A message to display in the UI."""
    type: str  # info, warning, error, success
    title: str
    content: str
    timestamp: datetime
    dismissible: bool = True


@dataclass
class WireframeElement:
    """Represents a UI element in the wireframe."""
    element_type: str  # button, label, modal, indicator, etc.
    id: str
    properties: Dict
    visible: bool = True
    children: List['WireframeElement'] = None
    
    def __post_init__(self):
        if self.children is None:
            self.children = []


class MeetingEscapeUI:
    """
    Main UI controller for the Meeting Escape Hatch feature.
    
    This class manages the visual elements, user interactions,
    and coordinates between detection and scenario systems.
    """
    
    def __init__(self):
        self.detector = StaleMeetingDetector()
        self.scenario_manager = ScenarioManager()
        self.notification_manager = NotificationManager()
        
        self.current_state = UIState.MONITORING
        self.current_meeting_id: Optional[str] = None
        self.detection_result: Optional[DetectionResult] = None
        self.selected_scenario: Optional[EscapeScenario] = None
        self.exit_plan: Optional[ExitPlan] = None
        
        self.ui_elements: Dict[str, WireframeElement] = {}
        self.messages: List[UIMessage] = []
        self.callbacks: Dict[str, Callable] = {}
        
        self._initialize_ui_elements()
        
    def _initialize_ui_elements(self) -> None:
        """Initialize all UI elements for the wireframe."""
        
        # Main status indicator (subtle efficiency meter)
        self.ui_elements["efficiency_indicator"] = WireframeElement(
            element_type="indicator",
            id="efficiency_indicator",
            properties={
                "position": "top_right",
                "size": "small",
                "color": "green",  # green, yellow, red
                "icon": "pulse",
                "tooltip": "Meeting efficiency monitoring active"
            },
            visible=True
        )
        
        # Alert panel (hidden by default)
        self.ui_elements["alert_panel"] = WireframeElement(
            element_type="panel",
            id="alert_panel",
            properties={
                "position": "bottom_right",
                "size": "medium",
                "style": "card",
                "animation": "slide_in"
            },
            visible=False,
            children=[
                WireframeElement(
                    element_type="label",
                    id="alert_title",
                    properties={
                        "text": "Meeting Efficiency Low",
                        "font_weight": "bold"
                    }
                ),
                WireframeElement(
                    element_type="label",
                    id="alert_reasons",
                    properties={
                        "text": "",
                        "font_size": "small"
                    }
                ),
                WireframeElement(
                    element_type="button",
                    id="btn_view_options",
                    properties={
                        "text": "View Exit Options",
                        "style": "primary"
                    }
                ),
                WireframeElement(
                    element_type="button",
                    id="btn_dismiss_alert",
                    properties={
                        "text": "Dismiss",
                        "style": "secondary"
                    }
                )
            ]
        )
        
        # Scenario selection modal
        self.ui_elements["scenario_modal"] = WireframeElement(
            element_type="modal",
            id="scenario_modal",
            properties={
                "title": "Select Exit Strategy",
                "size": "large",
                "closable": True
            },
            visible=False,
            children=[
                WireframeElement(
                    element_type="label",
                    id="modal_subtitle",
                    properties={
                        "text": "Choose how you'd like to exit this meeting",
                        "font_size": "small",
                        "color": "gray"
                    }
                ),
                # Scenario cards will be dynamically added here
                WireframeElement(
                    element_type="container",
                    id="scenario_cards_container",
                    properties={
                        "layout": "grid",
                        "columns": 2
                    }
                ),
                WireframeElement(
                    element_type="button",
                    id="btn_cancel_selection",
                    properties={
                        "text": "Cancel",
                        "style": "secondary"
                    }
                )
            ]
        )
        
        # Confirmation dialog
        self.ui_elements["confirmation_dialog"] = WireframeElement(
            element_type="dialog",
            id="confirmation_dialog",
            properties={
                "title": "Confirm Exit",
                "size": "medium"
            },
            visible=False,
            children=[
                WireframeElement(
                    element_type="label",
                    id="exit_preview",
                    properties={
                        "text": "",
                        "background": "light_gray"
                    }
                ),
                WireframeElement(
                    element_type="checkbox",
                    id="chk_send_followup",
                    properties={
                        "text": "Send follow-up email automatically",
                        "checked": True
                    }
                ),
                WireframeElement(
                    element_type="button",
                    id="btn_confirm_exit",
                    properties={
                        "text": "Execute Exit",
                        "style": "danger"
                    }
                ),
                WireframeElement(
                    element_type="button",
                    id="btn_go_back",
                    properties={
                        "text": "Go Back",
                        "style": "secondary"
                    }
                )
            ]
        )
        
        # Settings panel
        self.ui_elements["settings_panel"] = WireframeElement(
            element_type="panel",
            id="settings_panel",
            properties={
                "title": "Escape Hatch Settings",
                "position": "settings_tab"
            },
            visible=False,
            children=[
                WireframeElement(
                    element_type="checkbox",
                    id="chk_enable_monitoring",
                    properties={
                        "text": "Enable meeting efficiency monitoring",
                        "checked": True
                    }
                ),
                WireframeElement(
                    element_type="dropdown",
                    id="ddl_sensitivity",
                    properties={
                        "label": "Detection Sensitivity",
                        "options": ["Low", "Medium", "High"],
                        "selected": "Medium"
                    }
                ),
                WireframeElement(
                    element_type="dropdown",
                    id="ddl_auto_exit",
                    properties={
                        "label": "Auto-Exit Mode",
                        "options": [
                            "Manual Only",
                            "With Confirmation",
                            "Automatic (High Confidence)"
                        ],
                        "selected": "With Confirmation"
                    }
                ),
                WireframeElement(
                    element_type="checkbox",
                    id="chk_preferred_scenarios",
                    properties={
                        "text": "Prefer productive handoff scenarios",
                        "checked": True
                    }
                ),
                WireframeElement(
                    element_type="button",
                    id="btn_save_settings",
                    properties={
                        "text": "Save Settings",
                        "style": "primary"
                    }
                )
            ]
        )
        
    def start_meeting(self, meeting_id: str, participants: List[Participant]) -> None:
        """Start monitoring a new meeting."""
        self.current_meeting_id = meeting_id
        self.detector.start_meeting(participants)
        self.current_state = UIState.MONITORING
        
        # Update UI
        self._update_efficiency_indicator("green")
        self._add_message(
            UIMessage(
                type="info",
                title="Monitoring Started",
                content=f"Efficiency monitoring active for meeting {meeting_id}",
                timestamp=datetime.now()
            )
        )
        
    def add_conversation_segment(
        self, 
        speaker_id: str, 
        text: str, 
        duration: float
    ) -> None:
        """Add a conversation segment and check for staleness."""
        self.detector.add_conversation_segment(speaker_id, text, duration)
        
        # Periodic check (could be throttled in real implementation)
        self._check_meeting_staleness()
        
    def _check_meeting_staleness(self) -> None:
        """Check if the meeting has become stale."""
        result = self.detector.detect_staleness()
        self.detection_result = result
        
        if result.state != MeetingState.ACTIVE:
            self._handle_stale_detection(result)
            
    def _handle_stale_detection(self, result: DetectionResult) -> None:
        """Handle detection of a stale meeting."""
        # Update indicator color
        color_map = {
            MeetingState.STALE: "yellow",
            MeetingState.UNPRODUCTIVE: "red"
        }
        self._update_efficiency_indicator(color_map.get(result.state, "green"))
        
        # Show alert if not already visible
        if self.current_state == UIState.MONITORING:
            self.current_state = UIState.ALERT_VISIBLE
            self._show_alert(result)
            
        # Trigger subtle notification
        self.notification_manager.trigger_subtle_alert(result)
        
        # Auto-exit if configured and high confidence
        if self._should_auto_exit(result):
            self._initiate_auto_exit(result)
            
    def _should_auto_exit(self, result: DetectionResult) -> bool:
        """Determine if auto-exit should be triggered."""
        # In real implementation, check user settings
        return (
            result.confidence >= 0.8 and 
            result.urgency_level == "high"
        )
        
    def _update_efficiency_indicator(self, color: str) -> None:
        """Update the efficiency indicator visual."""
        if "efficiency_indicator" in self.ui_elements:
            self.ui_elements["efficiency_indicator"].properties["color"] = color
            
            tooltip_map = {
                "green": "Meeting running efficiently",
                "yellow": "Meeting efficiency declining",
                "red": "Meeting appears unproductive - consider exiting"
            }
            self.ui_elements["efficiency_indicator"].properties["tooltip"] = (
                tooltip_map.get(color, "")
            )
            
    def _show_alert(self, result: DetectionResult) -> None:
        """Show the stale meeting alert."""
        alert_panel = self.ui_elements.get("alert_panel")
        if alert_panel:
            alert_panel.visible = True
            
            # Update alert content
            reasons_label = self._find_child_element(
                alert_panel, "alert_reasons"
            )
            if reasons_label:
                reasons_label.properties["text"] = (
                    f"Confidence: {result.confidence:.0%}\n"
                    f"Reasons: {'; '.join(result.reasons)}"
                )
                
    def _find_child_element(
        self, 
        parent: WireframeElement, 
        element_id: str
    ) -> Optional[WireframeElement]:
        """Find a child element by ID."""
        for child in parent.children:
            if child.id == element_id:
                return child
        return None
        
    def request_exit_options(self) -> None:
        """User requested to see exit options."""
        if not self.detection_result:
            return
            
        self.current_state = UIState.SCENARIO_SELECTION
        
        # Get recommended scenarios
        context = {
            "meeting_id": self.current_meeting_id,
            "time_of_day": datetime.now().hour,
            "duration_minutes": (
                self.detector.calculate_metrics().total_duration / 60
            )
        }
        
        scenarios = self._get_scenario_cards()
        self._populate_scenario_cards(scenarios)
        
        # Show modal
        modal = self.ui_elements.get("scenario_modal")
        if modal:
            modal.visible = True
            
    def _get_scenario_cards(self) -> List[Dict]:
        """Get scenario cards for display."""
        available = self.scenario_manager.get_available_scenarios()
        
        # Sort by credibility and relevance
        if self.detection_result and self.detection_result.recommended_action:
            # Prioritize recommended type
            recommended_type = self.detection_result.recommended_action
            available.sort(
                key=lambda s: (
                    0 if s.scenario_type == recommended_type else 1,
                    -s.credibility_score
                )
            )
        else:
            available.sort(key=lambda s: -s.credibility_score)
            
        cards = []
        for scenario in available[:6]:  # Show top 6
            cards.append({
                "id": scenario.title.replace(" ", "_").lower(),
                "title": scenario.title,
                "description": scenario.description,
                "credibility": scenario.credibility_score,
                "type": scenario.scenario_type.value
            })
            
        return cards
        
    def _populate_scenario_cards(self, scenarios: List[Dict]) -> None:
        """Populate the scenario cards container."""
        container = self._find_child_element(
            self.ui_elements.get("scenario_modal", WireframeElement("", "", {})),
            "scenario_cards_container"
        )
        
        if container:
            container.children = []
            
            for scenario in scenarios:
                card = WireframeElement(
                    element_type="card",
                    id=f"scenario_{scenario['id']}",
                    properties={
                        "title": scenario["title"],
                        "description": scenario["description"],
                        "credibility_badge": f"{scenario['credibility']:.0%}",
                        "icon": self._get_icon_for_type(scenario["type"])
                    },
                    visible=True
                )
                container.children.append(card)
                
    def _get_icon_for_type(self, scenario_type: str) -> str:
        """Get icon for scenario type."""
        icon_map = {
            "scheduling_conflict": "calendar",
            "technical_issue": "wifi_off",
            "urgent_matter": "emergency",
            "productive_handoff": "check_circle"
        }
        return icon_map.get(scenario_type, "help")
        
    def select_scenario(self, scenario_title: str) -> None:
        """User selected a scenario."""
        # Find the scenario
        for scenario_list in self.scenario_manager.scenarios.values():
            for scenario in scenario_list:
                if scenario.title == scenario_title:
                    self.selected_scenario = scenario
                    break
                    
        if self.selected_scenario:
            self._show_confirmation()
            
    def _show_confirmation(self) -> None:
        """Show exit confirmation dialog."""
        if not self.selected_scenario:
            return
            
        self.current_state = UIState.CONFIRMING_EXIT
        
        # Generate preview exit plan
        context = {"meeting_name": self.current_meeting_id}
        temp_plan = self.scenario_manager.generate_exit_plan(
            self.selected_scenario,
            context
        )
        
        # Update confirmation dialog
        dialog = self.ui_elements.get("confirmation_dialog")
        if dialog:
            dialog.visible = True
            
            preview_label = self._find_child_element(dialog, "exit_preview")
            if preview_label:
                preview_label.properties["text"] = temp_plan.exit_message
                
    def confirm_exit(self, send_followup: bool = True) -> None:
        """User confirmed they want to exit."""
        if not self.selected_scenario:
            return
            
        self.current_state = UIState.EXECUTING_EXIT
        
        # Generate final exit plan
        context = {
            "meeting_name": self.current_meeting_id,
            "user_name": "User"
        }
        
        self.exit_plan = self.scenario_manager.generate_exit_plan(
            self.selected_scenario,
            context
        )
        
        # Execute exit
        self._execute_exit_sequence(send_followup)
        
    def _execute_exit_sequence(self, send_followup: bool) -> None:
        """Execute the exit sequence."""
        # Hide modals
        for element in self.ui_elements.values():
            if element.element_type in ["modal", "dialog", "panel"]:
                element.visible = False
                
        # Send notifications
        self.notification_manager.execute_exit_notification(self.exit_plan)
        
        # Execute auto-actions
        if send_followup and "send_summary_email" in self.exit_plan.auto_actions:
            self._send_followup_email()
            
        # Update state
        self.current_state = UIState.EXIT_COMPLETE
        
        self._add_message(
            UIMessage(
                type="success",
                title="Exit Complete",
                content=f"Successfully exited using: {self.selected_scenario.title}",
                timestamp=datetime.now(),
                dismissible=True
            )
        )
        
    def _send_followup_email(self) -> None:
        """Send the followup email."""
        if not self.exit_plan:
            return
            
        # In real implementation, this would integrate with email service
        print(f"Sending followup email:\n{self.exit_plan.followup_email}")
        
    def cancel_exit(self) -> None:
        """User cancelled the exit process."""
        self.current_state = UIState.ALERT_VISIBLE
        self.selected_scenario = None
        
        # Hide dialogs
        for element in self.ui_elements.values():
            if element.element_type in ["modal", "dialog"]:
                element.visible = False
                
    def dismiss_alert(self) -> None:
        """User dismissed the stale meeting alert."""
        self.current_state = UIState.MONITORING
        
        alert_panel = self.ui_elements.get("alert_panel")
        if alert_panel:
            alert_panel.visible = False
            
    def get_wireframe(self) -> Dict[str, WireframeElement]:
        """Get the current wireframe state."""
        return self.ui_elements
        
    def render_wireframe_ascii(self) -> str:
        """Render an ASCII representation of the wireframe."""
        lines = []
        lines.append("=" * 60)
        lines.append("MEETING ESCAPE HATCH - UI WIREFRAME")
        lines.append("=" * 60)
        lines.append("")
        
        # Status bar
        indicator = self.ui_elements.get("efficiency_indicator")
        if indicator:
            color = indicator.properties.get("color", "green")
            lines.append(f"[Status: {color.upper()}] Meeting Efficiency Monitor")
        lines.append("")
        
        # Main meeting view placeholder
        lines.append("┌" + "─" * 56 + "┐")
        lines.append("│" + " " * 56 + "│")
        lines.append("│" + " " * 20 + "[VIDEO GRID]" + " " * 24 + "│")
        lines.append("│" + " " * 56 + "│")
        lines.append("│" + " " * 56 + "│")
        lines.append("└" + "─" * 56 + "┘")
        lines.append("")
        
        # Active panels
        for element_id, element in self.ui_elements.items():
            if element.visible and element.element_type in ["panel", "modal", "dialog"]:
                lines.append(f"--- {element_id.upper()} ---")
                props = element.properties
                if "title" in props:
                    lines.append(f"Title: {props['title']}")
                for child in element.children:
                    if child.element_type == "label":
                        lines.append(f"  • {child.properties.get('text', '')}")
                    elif child.element_type == "button":
                        lines.append(f"  [BUTTON: {child.properties.get('text', '')}]")
                    elif child.element_type == "checkbox":
                        checked = "✓" if child.properties.get("checked") else "○"
                        lines.append(f"  [{checked}] {child.properties.get('text', '')}")
                lines.append("")
                
        # Messages
        if self.messages:
            lines.append("--- RECENT MESSAGES ---")
            for msg in self.messages[-3:]:
                lines.append(f"[{msg.type.upper()}] {msg.title}: {msg.content}")
            lines.append("")
            
        lines.append("=" * 60)
        return "\n".join(lines)
        
    def _add_message(self, message: UIMessage) -> None:
        """Add a message to the message list."""
        self.messages.append(message)
        # Keep only last 10 messages
        if len(self.messages) > 10:
            self.messages.pop(0)
