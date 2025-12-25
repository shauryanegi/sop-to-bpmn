"""
BPMN 2.0 XML Generator Module

Generates valid BPMN 2.0 XML from a ProcessModel.
Includes both the process definition and diagram layout (BPMNDiagram).

Extension points:
- Add more element types (subProcess, lanes, pools)
- Improve layout algorithm
- Add condition expressions to sequence flows
"""

import xml.etree.ElementTree as ET
from xml.dom import minidom
from typing import Optional

from .models import (
    ProcessModel, ProcessElement, Task, Gateway,
    StartEvent, EndEvent, SequenceFlow, ElementType
)


class BPMNGenerator:
    """
    Generates BPMN 2.0 XML from a ProcessModel.
    
    Creates both:
    - BPMN process elements (tasks, gateways, events, flows)
    - BPMN diagram elements (shapes, edges with coordinates)
    """
    
    # BPMN 2.0 XML namespaces
    NAMESPACES = {
        'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL',
        'bpmndi': 'http://www.omg.org/spec/BPMN/20100524/DI',
        'dc': 'http://www.omg.org/spec/DD/20100524/DC',
        'di': 'http://www.omg.org/spec/DD/20100524/DI',
        'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
    }
    
    def __init__(self, model: ProcessModel):
        """
        Initialize generator with a process model.
        
        Args:
            model: ProcessModel to convert to BPMN XML
        """
        self.model = model
        self.process_id = "process_1"
        self.diagram_id = "diagram_1"
        self.plane_id = "plane_1"
    
    def generate(self) -> str:
        """
        Generate BPMN 2.0 XML string.
        
        Returns:
            Formatted XML string
        """
        # Register namespaces with prefixes
        for prefix, uri in self.NAMESPACES.items():
            ET.register_namespace(prefix, uri)
        
        # Create root definitions element
        root = ET.Element(
            f"{{{self.NAMESPACES['bpmn']}}}definitions",
            {
                'id': 'definitions_1',
                'targetNamespace': 'http://bpmn.io/schema/bpmn',
                f"{{{self.NAMESPACES['xsi']}}}schemaLocation": (
                    'http://www.omg.org/spec/BPMN/20100524/MODEL '
                    'BPMN20.xsd'
                ),
            }
        )
        
        # Add process element
        process = self._create_process_element(root)
        
        # Add all process contents
        self._add_process_elements(process)
        
        # Add diagram
        self._add_diagram(root)
        
        # Convert to string with pretty printing
        return self._prettify(root)
    
    def _create_process_element(self, root: ET.Element) -> ET.Element:
        """Create the main process element."""
        process = ET.SubElement(
            root,
            f"{{{self.NAMESPACES['bpmn']}}}process",
            {
                'id': self.process_id,
                'name': self.model.name,
                'isExecutable': 'true',
            }
        )
        return process
    
    def _add_process_elements(self, process: ET.Element) -> None:
        """Add all process elements (events, tasks, gateways, flows)."""
        bpmn = self.NAMESPACES['bpmn']
        
        for element in self.model.elements:
            if isinstance(element, StartEvent):
                elem = ET.SubElement(
                    process,
                    f"{{{bpmn}}}startEvent",
                    {'id': element.id, 'name': element.name}
                )
                self._add_outgoing_refs(elem, element.id)
                
            elif isinstance(element, EndEvent):
                elem = ET.SubElement(
                    process,
                    f"{{{bpmn}}}endEvent",
                    {'id': element.id, 'name': element.name}
                )
                self._add_incoming_refs(elem, element.id)
                
            elif isinstance(element, Task):
                elem = ET.SubElement(
                    process,
                    f"{{{bpmn}}}task",
                    {'id': element.id, 'name': element.name}
                )
                self._add_incoming_refs(elem, element.id)
                self._add_outgoing_refs(elem, element.id)
                
            elif isinstance(element, Gateway):
                tag_name = element.element_type.value
                elem = ET.SubElement(
                    process,
                    f"{{{bpmn}}}{tag_name}",
                    {'id': element.id, 'name': element.name}
                )
                self._add_incoming_refs(elem, element.id)
                self._add_outgoing_refs(elem, element.id)
        
        # Add sequence flows
        for flow in self.model.flows:
            attrs = {
                'id': flow.id,
                'sourceRef': flow.source_id,
                'targetRef': flow.target_id,
            }
            if flow.condition_label:
                attrs['name'] = flow.condition_label
            
            ET.SubElement(process, f"{{{bpmn}}}sequenceFlow", attrs)
    
    def _add_incoming_refs(self, elem: ET.Element, element_id: str) -> None:
        """Add incoming flow references to an element."""
        bpmn = self.NAMESPACES['bpmn']
        for flow in self.model.flows:
            if flow.target_id == element_id:
                inc = ET.SubElement(elem, f"{{{bpmn}}}incoming")
                inc.text = flow.id
    
    def _add_outgoing_refs(self, elem: ET.Element, element_id: str) -> None:
        """Add outgoing flow references to an element."""
        bpmn = self.NAMESPACES['bpmn']
        for flow in self.model.flows:
            if flow.source_id == element_id:
                out = ET.SubElement(elem, f"{{{bpmn}}}outgoing")
                out.text = flow.id
    
    def _add_diagram(self, root: ET.Element) -> None:
        """Add BPMN diagram element with shapes and edges."""
        bpmndi = self.NAMESPACES['bpmndi']
        dc = self.NAMESPACES['dc']
        di = self.NAMESPACES['di']
        
        # Create diagram
        diagram = ET.SubElement(
            root,
            f"{{{bpmndi}}}BPMNDiagram",
            {'id': self.diagram_id}
        )
        
        # Create plane
        plane = ET.SubElement(
            diagram,
            f"{{{bpmndi}}}BPMNPlane",
            {'id': self.plane_id, 'bpmnElement': self.process_id}
        )
        
        # Add shapes for each element
        for element in self.model.elements:
            shape = ET.SubElement(
                plane,
                f"{{{bpmndi}}}BPMNShape",
                {
                    'id': f"{element.id}_di",
                    'bpmnElement': element.id,
                }
            )
            
            # Add bounds
            ET.SubElement(
                shape,
                f"{{{dc}}}Bounds",
                {
                    'x': str(element.x),
                    'y': str(element.y),
                    'width': str(element.width),
                    'height': str(element.height),
                }
            )
        
        # Add edges for each flow
        for flow in self.model.flows:
            edge = ET.SubElement(
                plane,
                f"{{{bpmndi}}}BPMNEdge",
                {
                    'id': f"{flow.id}_di",
                    'bpmnElement': flow.id,
                }
            )
            
            # Calculate waypoints
            source = self.model.get_element_by_id(flow.source_id)
            target = self.model.get_element_by_id(flow.target_id)
            
            if source and target:
                # Start point (right side of source)
                start_x = source.x + source.width
                start_y = source.y + source.height // 2
                
                # End point (left side of target)
                end_x = target.x
                end_y = target.y + target.height // 2
                
                # Add waypoints
                ET.SubElement(
                    edge,
                    f"{{{di}}}waypoint",
                    {'x': str(start_x), 'y': str(start_y)}
                )
                ET.SubElement(
                    edge,
                    f"{{{di}}}waypoint",
                    {'x': str(end_x), 'y': str(end_y)}
                )
    
    def _prettify(self, elem: ET.Element) -> str:
        """Return a pretty-printed XML string."""
        rough_string = ET.tostring(elem, encoding='unicode')
        parsed = minidom.parseString(rough_string)
        return parsed.toprettyxml(indent="  ")


def generate_bpmn(model: ProcessModel) -> str:
    """
    Convenience function to generate BPMN XML from a ProcessModel.
    
    Args:
        model: ProcessModel to convert
        
    Returns:
        BPMN 2.0 XML string
    """
    generator = BPMNGenerator(model)
    return generator.generate()
