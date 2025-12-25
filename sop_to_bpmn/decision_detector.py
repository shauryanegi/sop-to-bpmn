"""
Decision Detector Module

Analyzes parsed steps to identify decision points (gateways) and
their conditional branches. This module transforms RawSteps into
a structured ProcessModel.

Extension points:
- Add more sophisticated NLP for decision detection
- Support parallel gateways ("meanwhile", "at the same time")
- Handle nested conditions
"""

import re
from typing import List, Optional, Tuple

from .models import (
    ProcessModel, ProcessElement, Task, Gateway, 
    StartEvent, EndEvent, SequenceFlow,
    ElementType, GatewayDirection
)
from .parser import RawStep


class DecisionDetector:
    """
    Detects decision points and branches in SOP steps.
    
    Uses pattern matching to identify:
    - Decision questions ("Check if...", "Determine whether...")
    - Conditional branches ("If yes...", "If no...", "If [condition]...")
    - Convergence points (steps after all branches complete)
    """
    
    # Patterns indicating a decision point (gateway)
    DECISION_PATTERNS = [
        r'^check\s+(if|whether)',
        r'^determine\s+(if|whether)',
        r'^verify\s+(if|whether|that)',
        r'^is\s+the\s+',
        r'^does\s+the\s+',
        r'^if\s+.+\?$',
        r'\?$',  # Ends with question mark
    ]
    
    # Patterns indicating a conditional branch
    BRANCH_PATTERNS = [
        (r'^if\s+yes\b', 'Yes'),
        (r'^if\s+no\b', 'No'),
        (r'^if\s+true\b', 'Yes'),
        (r'^if\s+false\b', 'No'),
        (r'^if\s+(.+?),?\s*(?:then\s+)?(.+)$', None),  # Generic "if X, then Y"
        (r'^otherwise\b', 'No'),
        (r'^else\b', 'No'),
    ]
    
    def __init__(self, process_name: str = "Process"):
        """
        Initialize the detector.
        
        Args:
            process_name: Name for the generated process
        """
        self.process_name = process_name
        self._element_counter = 0
    
    def _generate_id(self, prefix: str = "element") -> str:
        """Generate a unique element ID."""
        self._element_counter += 1
        return f"{prefix}_{self._element_counter}"
    
    def detect_and_build(self, steps: List[RawStep]) -> ProcessModel:
        """
        Analyze steps and build a ProcessModel.
        
        Args:
            steps: List of RawStep objects from the parser
            
        Returns:
            ProcessModel with all elements and flows
        """
        model = ProcessModel(name=self.process_name)
        
        if not steps:
            # Empty process - just start and end
            start = StartEvent(self._generate_id("start"), "Start")
            end = EndEvent(self._generate_id("end"), "End")
            model.add_element(start)
            model.add_element(end)
            model.add_flow(start.id, end.id)
            return model
        
        # Add start event
        start = StartEvent(self._generate_id("start"), "Start")
        model.add_element(start)
        
        # Track current element for connecting flows
        current_id = start.id
        
        # Process steps
        i = 0
        while i < len(steps):
            step = steps[i]
            
            # Check if this is a decision point
            if self._is_decision(step.text):
                # Look ahead for branches
                branches = self._collect_branches(steps, i + 1)
                
                if branches:
                    # Create gateway and branches
                    gateway_name = self._extract_decision_name(step.text)
                    diverge_gw = Gateway(
                        self._generate_id("gateway"),
                        gateway_name,
                        direction=GatewayDirection.DIVERGING
                    )
                    model.add_element(diverge_gw)
                    model.add_flow(current_id, diverge_gw.id)
                    
                    # Add branch tasks
                    branch_end_ids = []
                    for branch_label, branch_text in branches:
                        task_name = self._clean_branch_text(branch_text)
                        task = Task(self._generate_id("task"), task_name)
                        model.add_element(task)
                        model.add_flow(diverge_gw.id, task.id, branch_label)
                        branch_end_ids.append(task.id)
                    
                    # Create merge gateway if there are more steps after branches
                    remaining_steps = len(steps) - (i + 1 + len(branches))
                    if remaining_steps > 0:
                        merge_gw = Gateway(
                            self._generate_id("gateway"),
                            "Merge",
                            direction=GatewayDirection.CONVERGING
                        )
                        model.add_element(merge_gw)
                        for branch_id in branch_end_ids:
                            model.add_flow(branch_id, merge_gw.id)
                        current_id = merge_gw.id
                    else:
                        # Branches lead directly to end
                        current_id = None
                        for branch_id in branch_end_ids:
                            # These will connect to end event later
                            pass
                        # Store the branch ends for later connection
                        current_id = branch_end_ids  # type: ignore
                    
                    # Skip the branch steps
                    i += 1 + len(branches)
                    continue
            
            # Regular task
            task = Task(self._generate_id("task"), step.text)
            model.add_element(task)
            
            if isinstance(current_id, list):
                # Connect from multiple branches
                for prev_id in current_id:
                    model.add_flow(prev_id, task.id)
            else:
                model.add_flow(current_id, task.id)
            
            current_id = task.id
            i += 1
        
        # Add end event
        end = EndEvent(self._generate_id("end"), "End")
        model.add_element(end)
        
        if isinstance(current_id, list):
            for prev_id in current_id:
                model.add_flow(prev_id, end.id)
        elif current_id:
            model.add_flow(current_id, end.id)
        
        # Assign layout coordinates
        self._assign_layout(model)
        
        return model
    
    def _is_decision(self, text: str) -> bool:
        """Check if text represents a decision point."""
        text_lower = text.lower()
        for pattern in self.DECISION_PATTERNS:
            if re.search(pattern, text_lower):
                return True
        return False
    
    def _collect_branches(
        self, 
        steps: List[RawStep], 
        start_index: int
    ) -> List[Tuple[str, str]]:
        """
        Collect conditional branch steps following a decision.
        
        Returns:
            List of (condition_label, step_text) tuples
        """
        branches = []
        i = start_index
        
        while i < len(steps):
            step = steps[i]
            branch = self._parse_branch(step.text)
            if branch:
                branches.append(branch)
                i += 1
            else:
                break
        
        return branches
    
    def _parse_branch(self, text: str) -> Optional[Tuple[str, str]]:
        """
        Parse a branch statement.
        
        Returns:
            (condition_label, action_text) or None
        """
        text_lower = text.lower()
        
        for pattern, default_label in self.BRANCH_PATTERNS:
            match = re.match(pattern, text_lower)
            if match:
                if default_label:
                    # Fixed label like "Yes" or "No"
                    # Extract the action part
                    action = text.lower().replace(match.group(0), '').strip()
                    if action.startswith(','):
                        action = action[1:].strip()
                    # Use original text after the branch prefix
                    action = text[len(match.group(0)):].strip()
                    if action.startswith(','):
                        action = action[1:].strip()
                    return (default_label, action if action else text)
                else:
                    # Generic "if X, then Y" pattern
                    condition = match.group(1).strip()
                    action = match.group(2).strip() if len(match.groups()) > 1 else text
                    return (condition.capitalize(), action)
        
        return None
    
    def _extract_decision_name(self, text: str) -> str:
        """Extract a short name for the decision gateway."""
        # Remove common prefixes
        cleaned = re.sub(
            r'^(check|determine|verify)\s+(if|whether|that)\s+',
            '',
            text,
            flags=re.IGNORECASE
        )
        
        # Remove trailing question mark and period
        cleaned = cleaned.rstrip('?.').strip()
        
        # Truncate if too long
        if len(cleaned) > 40:
            cleaned = cleaned[:37] + "..."
        
        # Add question mark for clarity
        if not cleaned.endswith('?'):
            cleaned += "?"
        
        return cleaned
    
    def _clean_branch_text(self, text: str) -> str:
        """Clean up branch text for use as a task name."""
        # Remove leading "then" if present
        cleaned = re.sub(r'^then\s+', '', text, flags=re.IGNORECASE)
        return cleaned.strip()
    
    def _assign_layout(self, model: ProcessModel) -> None:
        """
        Assign x, y coordinates to elements for BPMN diagram.
        
        Uses a simple left-to-right layout with vertical spread for branches.
        """
        x = 100
        y = 200
        x_spacing = 150
        y_spacing = 100
        
        # Build a flow graph
        outgoing: dict = {}  # element_id -> list of target_ids
        for flow in model.flows:
            if flow.source_id not in outgoing:
                outgoing[flow.source_id] = []
            outgoing[flow.source_id].append(flow.target_id)
        
        # Find start element
        start = None
        for elem in model.elements:
            if isinstance(elem, StartEvent):
                start = elem
                break
        
        if not start:
            return
        
        # BFS layout
        visited = set()
        queue = [(start.id, x, y)]
        
        while queue:
            elem_id, curr_x, curr_y = queue.pop(0)
            if elem_id in visited:
                continue
            visited.add(elem_id)
            
            elem = model.get_element_by_id(elem_id)
            if elem:
                elem.x = curr_x
                elem.y = curr_y
            
            targets = outgoing.get(elem_id, [])
            if len(targets) == 1:
                queue.append((targets[0], curr_x + x_spacing, curr_y))
            elif len(targets) > 1:
                # Spread branches vertically
                start_y = curr_y - (len(targets) - 1) * y_spacing // 2
                for i, target_id in enumerate(targets):
                    queue.append((
                        target_id,
                        curr_x + x_spacing,
                        start_y + i * y_spacing
                    ))


def detect_decisions(
    steps: List[RawStep],
    process_name: str = "Process"
) -> ProcessModel:
    """
    Convenience function to detect decisions and build a process model.
    
    Args:
        steps: List of RawStep objects
        process_name: Name for the process
        
    Returns:
        ProcessModel with elements and flows
    """
    detector = DecisionDetector(process_name)
    return detector.detect_and_build(steps)
