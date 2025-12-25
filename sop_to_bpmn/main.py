"""
CLI Entry Point for SOP to BPMN Converter

This is a thin wrapper around the pipeline module.
All orchestration logic lives in pipeline.py for reusability.

Usage: python -m sop_to_bpmn.main <input.docx> [-o output.bpmn]
"""

import argparse
import sys
from pathlib import Path

from .pipeline import run_pipeline


def main():
    """CLI entry point - parses args and delegates to pipeline."""
    parser = argparse.ArgumentParser(
        description='Convert SOP documents (.docx) to BPMN 2.0 XML',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m sop_to_bpmn.main input_sop.docx
  python -m sop_to_bpmn.main input_sop.docx -o output.bpmn
  python -m sop_to_bpmn.main input_sop.docx --name "Customer Triage"
        """
    )
    
    parser.add_argument('input', help='Path to input SOP document (.docx)')
    parser.add_argument('-o', '--output', help='Output BPMN file path')
    parser.add_argument('-n', '--name', help='Process name')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Validate input
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    
    if input_path.suffix.lower() != '.docx':
        print(f"Error: Expected .docx file, got: {input_path.suffix}", file=sys.stderr)
        sys.exit(1)
    
    # Determine output path
    output_path = args.output or str(input_path.with_suffix('.bpmn'))
    
    try:
        # Delegate to pipeline
        result = run_pipeline(
            input_path=str(input_path),
            output_path=output_path,
            process_name=args.name,
            verbose=args.verbose
        )
        
        print(f"✓ Generated: {output_path}")
        print(f"  Elements: {result.elements_count}, Flows: {result.flows_count}")
        print(f"\nView at: https://demo.bpmn.io/")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
