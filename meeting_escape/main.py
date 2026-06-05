"""
Dreaded Meeting Escape Hatch - Main Application

This is the main entry point that demonstrates the complete workflow
of the meeting escape hatch system.
"""

import time
from datetime import datetime
from typing import List

from detection_engine import (
    Participant, 
    StaleMeetingDetector, 
    MeetingState,
    EngagementTracker
)
from scenario_manager import ScenarioManager, ExitMethod
from ui_controller import MeetingEscapeUI


def create_sample_participants() -> List[Participant]:
    """Create sample participants for testing."""
    return [
        Participant(id="p1", name="Alice Johnson", engagement_score=0.8),
        Participant(id="p2", name="Bob Smith", engagement_score=0.6),
        Participant(id="p3", name="Carol Williams", engagement_score=0.4),
        Participant(id="p4", name="David Brown", engagement_score=0.5),
    ]


def simulate_unproductive_meeting(ui: MeetingEscapeUI) -> None:
    """Simulate an unproductive meeting with circular discussion."""
    print("\n" + "=" * 70)
    print("SIMULATION: Unproductive Meeting with Circular Discussion")
    print("=" * 70)
    
    # Start the meeting
    participants = create_sample_participants()
    ui.start_meeting("Weekly Status Sync", participants)
    print(f"\n✓ Meeting started: 'Weekly Status Sync'")
    print(f"✓ Participants: {len(participants)}")
    print(f"✓ Monitoring active")
    
    # Simulate conversation segments showing unproductive patterns
    unproductive_segments = [
        ("p1", "So as I was saying before, we need to circle back to the budget.", 15.0),
        ("p2", "Right, like I mentioned earlier, the budget is still under review.", 12.0),
        ("p3", "To recap what I said before, we're waiting on finance.", 10.0),
        ("p1", "Again, the main issue is we haven't decided on the approach.", 14.0),
        ("p2", "As I said before, we need more input from the team.", 11.0),
        ("p3", "Still discussing this, but no progress yet.", 8.0),
        ("p1", "Circling back to my original point about the timeline.", 13.0),
        ("p2", "Like I mentioned, the timeline depends on the budget.", 10.0),
        ("p3", "To recap again, we're stuck until we get approval.", 9.0),
        ("p1", "We haven't decided on anything concrete yet.", 11.0),
    ]
    
    print("\n📝 Simulating conversation (unproductive pattern)...")
    for i, (speaker, text, duration) in enumerate(unproductive_segments):
        ui.add_conversation_segment(speaker, text, duration)
        participant_name = next(
            (p.name for p in participants if p.id == speaker), 
            speaker
        )
        print(f"   [{i+1}] {participant_name}: \"{text[:50]}...\"")
        
        # Check state after each segment
        result = ui.detector.detect_staleness()
        if result.state != MeetingState.ACTIVE:
            print(f"\n⚠️  DETECTION: Meeting state = {result.state.value}")
            print(f"   Confidence: {result.confidence:.0%}")
            print(f"   Reasons: {', '.join(result.reasons)}")
            if result.recommended_action:
                print(f"   Recommended: {result.recommended_action.value}")
            break
    
    # Show alert
    print("\n🔔 Alert triggered! User can now view exit options.")
    print(ui.render_wireframe_ascii())


def simulate_productive_exit(ui: MeetingEscapeUI) -> None:
    """Demonstrate a productive handoff exit."""
    print("\n" + "=" * 70)
    print("DEMO: Productive Handoff Exit")
    print("=" * 70)
    
    # User requests exit options
    print("\n👤 User clicks 'View Exit Options'")
    ui.request_exit_options()
    
    # Show available scenarios
    print("\n📋 Available Exit Scenarios:")
    available = ui.scenario_manager.get_available_scenarios()
    for i, scenario in enumerate(available[:4], 1):
        print(f"   {i}. {scenario.title}")
        print(f"      Type: {scenario.scenario_type.value}")
        print(f"      Credibility: {scenario.credibility_score:.0%}")
        print(f"      {scenario.description}")
        print()
    
    # User selects a scenario
    selected_title = "Action Item Summary"
    print(f"👤 User selects: '{selected_title}'")
    ui.select_scenario(selected_title)
    
    # Show confirmation
    print("\n📝 Exit Preview:")
    if ui.exit_plan or ui.selected_scenario:
        context = {"meeting_name": "Weekly Status Sync"}
        preview_plan = ui.scenario_manager.generate_exit_plan(
            ui.selected_scenario,
            context
        )
        print(f"   Message: \"{preview_plan.exit_message[:100]}...\"")
        print(f"   Follow-up: {preview_plan.scenario.followup_action}")
        print(f"   Auto-actions: {', '.join(preview_plan.auto_actions)}")
    
    # User confirms exit
    print("\n👤 User confirms exit with follow-up email")
    ui.confirm_exit(send_followup=True)
    
    print("\n✅ Exit executed successfully!")
    print(ui.render_wireframe_ascii())


def simulate_technical_issue_exit(ui: MeetingEscapeUI) -> None:
    """Demonstrate a technical issue exit scenario."""
    print("\n" + "=" * 70)
    print("DEMO: Technical Issue Emergency Exit")
    print("=" * 70)
    
    # Reset for new meeting
    participants = create_sample_participants()
    ui.start_meeting("Architecture Review", participants)
    
    # Simulate some normal conversation first
    print("\n📝 Normal meeting conversation...")
    normal_segments = [
        ("p1", "Let's review the proposed architecture changes.", 20.0),
        ("p2", "The main change is moving to microservices.", 15.0),
        ("p3", "What about the database migration strategy?", 12.0),
    ]
    
    for speaker, text, duration in normal_segments:
        ui.add_conversation_segment(speaker, text, duration)
        
    # User manually triggers exit (no detection needed for demo)
    print("\n👤 User manually triggers exit due to real technical issue")
    
    # Select technical issue scenario
    tech_scenario = None
    all_scenarios = []
    for scenario_list in ui.scenario_manager.scenarios.values():
        all_scenarios.extend(scenario_list)
    
    for scenario in all_scenarios:
        if scenario.scenario_type.value == "technical_issue":
            tech_scenario = scenario
            break
            
    if tech_scenario:
        ui.selected_scenario = tech_scenario
        print(f"\n📋 Selected: {tech_scenario.title}")
        print(f"   Description: {tech_scenario.description}")
        
        # Confirm and execute
        ui.confirm_exit(send_followup=False)
        print("\n✅ Technical issue exit executed!")


def demonstrate_detection_capabilities() -> None:
    """Demonstrate the detection engine capabilities."""
    print("\n" + "=" * 70)
    print("DETECTION ENGINE CAPABILITIES DEMO")
    print("=" * 70)
    
    detector = StaleMeetingDetector()
    participants = create_sample_participants()
    detector.start_meeting(participants)
    
    print("\n📊 Detection Thresholds:")
    print(f"   Silence threshold: {detector.SILENCE_THRESHOLD_SECONDS}s")
    print(f"   Low engagement threshold: {detector.LOW_ENGAGEMENT_THRESHOLD}")
    print(f"   Circular discussion turns: {detector.CIRCULAR_DISCUSSION_TURN_THRESHOLD}")
    
    print("\n🔍 Productive Keywords Monitored:")
    print(f"   {', '.join(detector.PRODUCTIVE_KEYWORDS[:5])}...")
    
    print("\n⚠️  Unproductive Keywords Monitored:")
    print(f"   {', '.join(detector.UNPRODUCTIVE_KEYWORDS)}")
    
    # Test detection with various patterns
    print("\n\n🧪 Testing Detection Patterns:")
    
    # Pattern 1: Repetitive discussion
    print("\n1. Testing repetitive discussion pattern...")
    detector.add_conversation_segment("p1", "As I said before, we need to decide.", 10.0)
    detector.add_conversation_segment("p2", "Like I mentioned, still discussing.", 10.0)
    detector.add_conversation_segment("p1", "To recap again, no decision yet.", 10.0)
    
    result = detector.detect_staleness()
    print(f"   State: {result.state.value}")
    print(f"   Confidence: {result.confidence:.0%}")
    print(f"   Reasons: {result.reasons}")
    
    # Pattern 2: Long meeting with low productivity
    print("\n2. Testing long meeting with low productivity...")
    detector2 = StaleMeetingDetector()
    detector2.start_meeting(participants)
    
    # Add many segments without productive keywords
    for i in range(20):
        detector2.add_conversation_segment(
            f"p{(i % 4) + 1}", 
            f"Just discussing item {i} without conclusion.",
            30.0
        )
    
    result2 = detector2.detect_staleness()
    metrics2 = detector2.calculate_metrics()
    print(f"   State: {result2.state.value}")
    print(f"   Confidence: {result2.confidence:.0%}")
    print(f"   Duration: {metrics2.total_duration / 60:.1f} minutes")
    print(f"   Action items: {metrics2.action_items_identified}")


def demonstrate_engagement_tracking() -> None:
    """Demonstrate the engagement tracking system."""
    print("\n" + "=" * 70)
    print("ENGAGEMENT TRACKING DEMO")
    print("=" * 70)
    
    from detection_engine import EngagementTracker
    
    tracker = EngagementTracker()
    
    print("\n📈 Tracking participant engagement factors:")
    print("   • Camera status")
    print("   • Screen sharing")
    print("   • Chat activity")
    print("   • Response time")
    print("   • Facial expression score")
    
    # Simulate engagement updates
    print("\n📊 Simulating engagement updates for participant 'p1':")
    
    factors_sequence = [
        {"camera_on": 1.0, "screen_sharing": 0.0, "chat_activity": 0.5, 
         "response_time": 0.8, "facial_expression_score": 0.7},
        {"camera_on": 0.0, "screen_sharing": 0.0, "chat_activity": 0.2, 
         "response_time": 0.4, "facial_expression_score": 0.3},
        {"camera_on": 0.0, "screen_sharing": 0.0, "chat_activity": 0.1, 
         "response_time": 0.3, "facial_expression_score": 0.2},
    ]
    
    for i, factors in enumerate(factors_sequence, 1):
        score = tracker.update_engagement("p1", factors)
        print(f"   Update {i}: Engagement score = {score:.2f}")
        
    print(f"\n📊 Average engagement across all participants: {tracker.get_average_engagement():.2f}")


def main():
    """Main function to run all demonstrations."""
    print("\n" + "█" * 70)
    print("█" + " " * 68 + "█")
    print("█" + "     DREADED MEETING ESCAPE HATCH - SYSTEM DEMONSTRATION     ".center(68) + "█")
    print("█" + " " * 68 + "█")
    print("█" * 70)
    
    print("\nThis demonstration showcases the complete Meeting Escape Hatch system:")
    print("  1. AI-powered stale meeting detection")
    print("  2. Engagement tracking")
    print("  3. Scenario selection and management")
    print("  4. Graceful exit execution")
    print("  5. Automated follow-up actions")
    
    # Create main UI controller
    ui = MeetingEscapeUI()
    
    # Run demonstrations
    demonstrate_detection_capabilities()
    demonstrate_engagement_tracking()
    simulate_unproductive_meeting(ui)
    simulate_productive_exit(ui)
    simulate_technical_issue_exit(ui)
    
    # Final summary
    print("\n" + "=" * 70)
    print("SYSTEM SUMMARY")
    print("=" * 70)
    print("""
The Meeting Escape Hatch system provides:

✓ DETECTION: AI-powered analysis of meeting productivity
  - Conversation pattern analysis
  - Engagement tracking
  - Circular discussion detection
  - Productivity metrics

✓ SCENARIOS: Library of credible exit strategies
  - Scheduling conflicts
  - Technical issues
  - Urgent matters
  - Productive handoffs

✓ UI/UX: Subtle, professional interface
  - Efficiency indicator
  - Discreet alerts
  - Scenario selection modal
  - Confirmation workflow

✓ AUTOMATION: Post-exit actions
  - Follow-up emails
  - Action item assignment
  - Calendar rescheduling
  - Meeting summaries

This enables remote workers to protect their time for deep work
while maintaining professional courtesy and relationships.
""")
    
    print("\n" + "█" * 70)
    print("█" + "                    DEMONSTRATION COMPLETE                       ".center(68) + "█")
    print("█" * 70 + "\n")


if __name__ == "__main__":
    main()
