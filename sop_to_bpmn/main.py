"""
CLI Entry Point for SOP to BPMN Converter

Provides a command-line interface to convert SOP documents to BPMN XML.
Usage: python -m sop_to_bpmn.main <input.docx> [-o output.bpmn]
"""

import argparse
import sys
from pathlib import Path

from .parser import DocxParser
from .decision_detector import DecisionDetector
from .bpmn_generator import BPMNGenerator


def main():
    """Main entry point for the converter CLI."""
    parser = argparse.ArgumentParser(
        description='Convert SOP documents (.docx) to BPMN 2.0 XML',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m sop_to_bpmn.main input_sop.docx
  python -m sop_to_bpmn.main input_sop.docx -o output.bpmn
  python -m sop_to_bpmn.main input_sop.docx --name "Customer Triage Process"
        """
    )
    
    parser.add_argument(
        'input',
        help='Path to input SOP document (.docx)'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Path for output BPMN file (default: <input_name>.bpmn)'
    )
    
    parser.add_argument(
        '-n', '--name',
        help='Process name (default: extracted from document or filename)'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Print detailed processing information'
    )
    
    args = parser.parse_args()
    
    # Validate input file
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    
    if not input_path.suffix.lower() == '.docx':
        print(f"Error: Expected .docx file, got: {input_path.suffix}", file=sys.stderr)
        sys.exit(1)
    
    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_suffix('.bpmn')
    
    try:
        # Step 1: Parse the document
        if args.verbose:
            print(f"Parsing: {input_path}")
        
        doc_parser = DocxParser(str(input_path))
        steps = doc_parser.parse()
        
        if args.verbose:
            print(f"  Found {len(steps)} steps")
            for step in steps:
                print(f"    {step}")
        
        # Determine process name
        process_name = args.name
        if not process_name:
            process_name = doc_parser.get_document_title()
        
        # Step 2: Detect decisions and build model
        if args.verbose:
            print(f"Building process model: {process_name}")
        
        detector = DecisionDetector(process_name)
        model = detector.detect_and_build(steps)
        
        if args.verbose:
            print(f"  Created {len(model.elements)} elements")
            print(f"  Created {len(model.flows)} flows")
            for elem in model.elements:
                print(f"    {elem.element_type.value}: {elem.name}")
        
        # Step 3: Generate BPMN XML
        if args.verbose:
            print(f"Generating BPMN XML...")
        
        generator = BPMNGenerator(model)
        bpmn_xml = generator.generate()
        
        # Write output
        output_path.write_text(bpmn_xml, encoding='utf-8')
        
        print(f"✓ Generated: {output_path}")
        print(f"  Elements: {len(model.elements)}, Flows: {len(model.flows)}")
        print(f"\nView at: https://demo.bpmn.io/")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
