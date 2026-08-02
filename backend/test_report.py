#!/usr/bin/env python3
"""
Test script for report generation.
Run this to verify the report system works correctly.
"""
import os
import sys
import json
from datetime import datetime

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from processing.report import ReportGenerator, interpret_vari_score, interpret_cwsi, generate_recommendations

def test_report_generation():
    """Test basic report generation with sample data."""
    
    print("🧪 Testing KOSERO Report Generation System\n")
    
    # Test 1: Check template exists
    print("1. Checking template file...")
    template_path = os.path.join(os.path.dirname(__file__), "templates", "farmer_report.html")
    if os.path.exists(template_path):
        print("   ✓ Template found: farmer_report.html")
    else:
        print(f"   ✗ Template NOT found at: {template_path}")
        return False
    
    # Test 2: Test interpretation functions
    print("\n2. Testing interpretation functions...")
    vari_test_values = [0.5, 0.3, 0.1, -0.1, -0.3]
    for vari in vari_test_values:
        result = interpret_vari_score(vari)
        print(f"   VARI {vari:5.2f} → {result['status']:10s} ({result['color']})")
    
    cwsi_test_values = [0.1, 0.3, 0.5, 0.8]
    for cwsi in cwsi_test_values:
        result = interpret_cwsi(cwsi)
        print(f"   CWSI {cwsi:4.2f} → {result['status']:15s} ({result['color']})")
    
    # Test 3: Create sample data
    print("\n3. Creating sample report data...")
    sample_data = {
        'field_id': 'test-12345',
        'date': datetime.now().strftime("%Y-%m-%d"),
        'vari_summary': {
            'overall_vari_mean': 0.25,
            'overall_vari_std': 0.15,
            'overall_vari_min': -0.1,
            'overall_vari_max': 0.6,
            'avg_vegetation_ratio': 0.75,
            'frame_count': 10,
            'health_assessment': 'Good - Healthy vegetation detected'
        },
        'thermal_data': {
            'metrics': {
                't_mean': 28.5,
                'cwsi': 0.35,
                'mtd': 5.2
            },
            'hotspots_count': 3
        },
        'frame_comparisons': [],
        'vari_heatmap': None,
        'thermal_map': None,
        'frame_count': 10
    }
    print("   ✓ Sample data created")
    
    # Test 4: Test recommendation generation
    print("\n4. Testing recommendation generation...")
    recommendations = generate_recommendations(sample_data['vari_summary'], sample_data['thermal_data'])
    print(f"   Generated {len(recommendations)} recommendations:")
    for rec in recommendations:
        print(f"      [{rec['priority']:6s}] {rec['category']}: {rec['recommendation'][:50]}...")
    
    # Test 5: Check WeasyPrint availability
    print("\n5. Checking PDF generation capability...")
    try:
        import weasyprint
        print("   ✓ WeasyPrint installed - PDF generation available")
        can_generate_pdf = True
    except ImportError:
        print("   ⚠ WeasyPrint NOT installed - will generate HTML instead")
        print("   Install with: pip install weasyprint")
        can_generate_pdf = False
    
    # Test 6: Generate actual report
    print("\n6. Generating test report...")
    try:
        output_dir = os.path.join(os.path.dirname(__file__), "test_output")
        os.makedirs(output_dir, exist_ok=True)
        
        report_path = os.path.join(output_dir, "test_report.pdf")
        generator = ReportGenerator(template_dir=os.path.join(os.path.dirname(__file__), "templates"))
        
        result = generator.generate(sample_data, report_path)
        
        if result:
            print(f"   ✓ Report generated successfully!")
            print(f"   Location: {report_path}")
            
            # Check file size
            if os.path.exists(report_path):
                file_size = os.path.getsize(report_path) / 1024  # KB
                print(f"   File size: {file_size:.1f} KB")
                
                # Determine type
                with open(report_path, 'rb') as f:
                    first_bytes = f.read(20)
                if first_bytes.startswith(b'<!DOCTYPE') or first_bytes.startswith(b'<html'):
                    print(f"   Format: HTML (open in browser)")
                elif first_bytes.startswith(b'%PDF'):
                    print(f"   Format: PDF (open with PDF viewer)")
                
                print(f"\n   Open the report with:")
                print(f"   xdg-open {report_path}")
            else:
                print("   ✗ Report file not created")
                return False
        else:
            print("   ✗ Report generation failed")
            return False
            
    except Exception as e:
        print(f"   ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "="*60)
    print("✅ All tests passed! Report generation system is working.")
    print("="*60)
    return True

if __name__ == "__main__":
    success = test_report_generation()
    sys.exit(0 if success else 1)
