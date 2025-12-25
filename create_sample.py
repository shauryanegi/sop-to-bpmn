"""
Script to create a sample SOP document for testing.
Run this to generate examples/input_sop.docx
"""

from docx import Document
from docx.shared import Pt
from docx.enum.style import WD_STYLE_TYPE


def create_sample_sop():
    """Create a sample SOP document with decision points."""
    doc = Document()
    
    # Add title
    title = doc.add_heading('Customer Support Email Triage Process', level=1)
    
    # Add intro paragraph
    doc.add_paragraph(
        'This SOP describes the process for triaging incoming customer support emails.'
    )
    
    # Add numbered steps
    steps = [
        "1. Receive customer support email.",
        "2. Check if the issue is billing-related.",
        "3. If yes, assign to Billing Queue.",
        "4. If no, assign to General Support Queue.",
        "5. Send acknowledgment email to customer.",
        "6. Close the triage step.",
    ]
    
    for step in steps:
        doc.add_paragraph(step)
    
    # Save
    doc.save('examples/input_sop.docx')
    print("Created: examples/input_sop.docx")


if __name__ == '__main__':
    create_sample_sop()
