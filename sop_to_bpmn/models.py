"""
Internal data models for representing process elements.

This module defines the intermediate representation (IR) that bridges
the parsed SOP content and BPMN XML generation. The clean separation
allows either component to be modified independently.
"""

from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class ElementType(Enum):
    """Types of BPMN elements we support."""
    START_EVENT = "startEvent"
    END_EVENT = "endEvent"
    TASK = "task"
    EXCLUSIVE_GATEWAY = "exclusiveGateway"
    PARALLEL_GATEWAY = "parallelGateway"  # For future extension


class GatewayDirection(Enum):
    """Direction of gateway - diverging (split) or converging (merge)."""
    DIVERGING = "diverging"
    CONVERGING = "converging"


@dataclass
class ProcessElement:
    """Base class for all process elements."""
    id: str
    name: str
    element_type: ElementType
    
    # Layout coordinates (optional, for BPMN diagram)
    x: int = 0
    y: int = 0
    width: int = 100
    height: int = 80


@dataclass
class StartEvent(ProcessElement):
    """Represents a BPMN Start Event."""
    def __init__(self, id: str, name: str = "Start"):
        super().__init__(
            id=id,
            name=name,
            element_type=ElementType.START_EVENT
        )
        self.width = 36
        self.height = 36


@dataclass
class EndEvent(ProcessElement):
    """Represents a BPMN End Event."""
    def __init__(self, id: str, name: str = "End"):
        super().__init__(
            id=id,
            name=name,
            element_type=ElementType.END_EVENT
        )
        self.width = 36
        self.height = 36


@dataclass
class Task(ProcessElement):
    """Represents a BPMN Task (activity)."""
    def __init__(self, id: str, name: str):
        # Strip trailing periods for cleaner task names
        clean_name = name.rstrip('.')
        super().__init__(
            id=id,
            name=clean_name,
            element_type=ElementType.TASK
        )
        self.width = 100
        self.height = 80


@dataclass
class Gateway(ProcessElement):
    """Represents a BPMN Gateway (decision point)."""
    gateway_type: ElementType = ElementType.EXCLUSIVE_GATEWAY
    direction: GatewayDirection = GatewayDirection.DIVERGING
    
    def __init__(
        self, 
        id: str, 
        name: str,
        gateway_type: ElementType = ElementType.EXCLUSIVE_GATEWAY,
        direction: GatewayDirection = GatewayDirection.DIVERGING
    ):
        super().__init__(
            id=id,
            name=name,
            element_type=gateway_type
        )
        self.gateway_type = gateway_type
        self.direction = direction
        self.width = 50
        self.height = 50


@dataclass
class SequenceFlow:
    """Represents a connection between two elements."""
    id: str
    source_id: str
    target_id: str
    condition_label: Optional[str] = None  # e.g., "Yes", "No"
    
    # Waypoints for the flow line (optional)
    waypoints: List[tuple] = field(default_factory=list)


@dataclass
class ProcessModel:
    """
    Complete process model containing all elements and flows.
    
    This is the main IR that gets passed from the parser/detector
    to the BPMN generator.
    """
    name: str = "Process"
    elements: List[ProcessElement] = field(default_factory=list)
    flows: List[SequenceFlow] = field(default_factory=list)
    
    def add_element(self, element: ProcessElement) -> None:
        """Add an element to the process."""
        self.elements.append(element)
    
    def add_flow(
        self,
        source_id: str,
        target_id: str,
        condition_label: Optional[str] = None
    ) -> SequenceFlow:
        """Create and add a sequence flow between elements."""
        flow_id = f"flow_{len(self.flows) + 1}"
        flow = SequenceFlow(
            id=flow_id,
            source_id=source_id,
            target_id=target_id,
            condition_label=condition_label
        )
        self.flows.append(flow)
        return flow
    
    def get_element_by_id(self, element_id: str) -> Optional[ProcessElement]:
        """Find an element by its ID."""
        for element in self.elements:
            if element.id == element_id:
                return element
        return None
    
    def get_tasks(self) -> List[Task]:
        """Get all tasks in the process."""
        return [e for e in self.elements if isinstance(e, Task)]
    
    def get_gateways(self) -> List[Gateway]:
        """Get all gateways in the process."""
        return [e for e in self.elements if isinstance(e, Gateway)]
