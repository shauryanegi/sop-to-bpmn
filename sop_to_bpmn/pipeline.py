"""
Pipeline Module - Core Orchestration Logic

This module contains the main conversion pipeline that transforms
SOP documents into BPMN XML. It's decoupled from the CLI to enable
reuse in web services, APIs, or other interfaces.
"""

from pathlib import Path
from typing import Optional

from .parser import DocxParser, RawStep
from .decision_detector import DecisionDetector
from .bpmn_generator import BPMNGenerator
from .models import ProcessModel


class ConversionResult:
    """Result of a SOP to BPMN conversion."""
    
    def __init__(
        self,
        model: ProcessModel,
        bpmn_xml: str,
        steps_count: int,
        elements_count: int,
        flows_count: int
    ):
        self.model = model
        self.bpmn_xml = bpmn_xml
        self.steps_count = steps_count
        self.elements_count = elements_count
        self.flows_count = flows_count


def run_pipeline(
    input_path: str,
    output_path: Optional[str] = None,
    process_name: Optional[str] = None,
    verbose: bool = False
) -> ConversionResult:
    """
    Execute the full SOP to BPMN conversion pipeline.
    
    This function orchestrates the three main stages:
    1. Parse: Extract steps from DOCX
    2. Detect: Identify decisions and build process model
    3. Generate: Create BPMN 2.0 XML
    
    Args:
        input_path: Path to input SOP document (.docx)
        output_path: Optional path for output BPMN file
        process_name: Optional name for the process (extracted from doc if not provided)
        verbose: If True, print progress information
        
    Returns:
        ConversionResult with the model, XML, and statistics
        
    Example:
        # Basic usage
        result = run_pipeline("sop.docx", "output.bpmn")
        
        # Programmatic usage (no file output)
        result = run_pipeline("sop.docx")
        xml = result.bpmn_xml
    """
    input_file = Path(input_path)
    
    # Stage 1: Parse
    if verbose:
        print(f"Parsing: {input_file}")
    
    parser = DocxParser(str(input_file))
    steps = parser.parse()
    
    if verbose:
        print(f"  Found {len(steps)} steps")
        for step in steps:
            print(f"    {step}")
    
    # Determine process name
    if not process_name:
        process_name = parser.get_document_title()
    
    # Stage 2: Detect decisions and build model
    if verbose:
        print(f"Building process model: {process_name}")
    
    detector = DecisionDetector(process_name)
    model = detector.detect_and_build(steps)
    
    if verbose:
        print(f"  Created {len(model.elements)} elements")
        print(f"  Created {len(model.flows)} flows")
        for elem in model.elements:
            print(f"    {elem.element_type.value}: {elem.name}")
    
    # Stage 3: Generate BPMN XML
    if verbose:
        print("Generating BPMN XML...")
    
    generator = BPMNGenerator(model)
    bpmn_xml = generator.generate()
    
    # Write output if path provided
    if output_path:
        output_file = Path(output_path)
        output_file.write_text(bpmn_xml, encoding='utf-8')
        if verbose:
            print(f"✓ Generated: {output_file}")
    
    return ConversionResult(
        model=model,
        bpmn_xml=bpmn_xml,
        steps_count=len(steps),
        elements_count=len(model.elements),
        flows_count=len(model.flows)
    )


def convert_text_to_bpmn(
    text: str,
    process_name: str = "Process"
) -> str:
    """
    Convert raw SOP text directly to BPMN XML.
    
    Useful for API endpoints or testing without file I/O.
    
    Args:
        text: SOP text with numbered steps
        process_name: Name for the process
        
    Returns:
        BPMN 2.0 XML string
    """
    import re
    
    # Parse text into steps
    steps = []
    for line in text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        
        # Try to match numbered step
        match = re.match(r'^(\d+)\.\s*(.+)$', line)
        if match:
            steps.append(RawStep(
                number=int(match.group(1)),
                text=match.group(2).strip()
            ))
    
    # Build model and generate BPMN
    detector = DecisionDetector(process_name)
    model = detector.detect_and_build(steps)
    generator = BPMNGenerator(model)
    
    return generator.generate()
