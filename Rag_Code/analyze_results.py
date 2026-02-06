"""
Comprehensive analysis of RAG evaluation results
Analyzes hallucinations, answer quality, patterns, and more
"""

import pandas as pd
import re
from collections import Counter
from datetime import datetime
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False
    print("Warning: reportlab not installed. Install with: pip install reportlab")
from datetime import datetime
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False
    print("Warning: reportlab not installed. Install with: pip install reportlab")

def analyze_results(results_file="rag_evaluation_results_mav.csv"):
    """Comprehensive analysis of RAG evaluation results"""
    
    print("="*70)
    print("COMPREHENSIVE RAG EVALUATION ANALYSIS")
    print("="*70)
    
    df = pd.read_csv(results_file)
    
    # Basic metrics
    total = len(df)
    rag_wins = df["rag_better"].sum()
    non_rag_wins = total - rag_wins
    win_rate = (rag_wins / total) * 100
    
    print(f"\n[1] BASIC METRICS")
    print("-" * 70)
    print(f"Total questions: {total}")
    print(f"RAG wins: {rag_wins} ({win_rate:.1f}%)")
    print(f"Non-RAG wins: {non_rag_wins} ({100-win_rate:.1f}%)")
    
    # Answer length analysis
    df["rag_length"] = df["rag_answer"].str.len()
    df["non_rag_length"] = df["non_rag_answer"].str.len()
    df["length_diff"] = df["rag_length"] - df["non_rag_length"]
    
    print(f"\n[2] ANSWER LENGTH ANALYSIS")
    print("-" * 70)
    print(f"RAG avg length: {df['rag_length'].mean():.0f} characters")
    print(f"Non-RAG avg length: {df['non_rag_length'].mean():.0f} characters")
    print(f"Avg difference: {df['length_diff'].mean():.0f} chars (RAG - Non-RAG)")
    print(f"RAG shorter: {(df['length_diff'] < 0).sum()} questions ({((df['length_diff'] < 0).sum()/total)*100:.1f}%)")
    print(f"RAG longer: {(df['length_diff'] > 0).sum()} questions ({((df['length_diff'] > 0).sum()/total)*100:.1f}%)")
    
    # Source citation analysis (RAG answers should cite sources)
    df["rag_has_source"] = df["rag_answer"].str.contains(r"SOURCE\s+\d+", case=False, regex=True)
    df["rag_source_count"] = df["rag_answer"].str.count(r"SOURCE\s+\d+", flags=re.IGNORECASE)
    
    print(f"\n[3] SOURCE CITATION ANALYSIS (RAG)")
    print("-" * 70)
    print(f"Answers with source citations: {df['rag_has_source'].sum()} ({df['rag_has_source'].mean()*100:.1f}%)")
    print(f"Avg sources cited per answer: {df['rag_source_count'].mean():.2f}")
    print(f"Max sources in one answer: {df['rag_source_count'].max()}")
    
    # Potential hallucination indicators in RAG answers
    hallucination_patterns = [
        r"not\s+(?:provided|available|found|mentioned|stated|specified|given|included)",
        r"cannot\s+(?:be|provide|determine|find)",
        r"unable\s+to",
        r"no\s+(?:information|data|details|evidence)",
        r"the\s+text\s+(?:does\s+not|do\s+not)",
        r"excerpts?\s+(?:do|does)\s+not",
    ]
    
    df["rag_uncertainty"] = df["rag_answer"].str.contains(
        "|".join(hallucination_patterns), 
        case=False, regex=True
    )
    
    print(f"\n[4] POTENTIAL UNCERTAINTY/INCOMPLETE ANSWERS (RAG)")
    print("-" * 70)
    uncertainty_count = df["rag_uncertainty"].sum()
    print(f"Answers with uncertainty phrases: {uncertainty_count} ({uncertainty_count/total*100:.1f}%)")
    print("  (Phrases like 'not provided', 'cannot determine', 'unable to', etc.)")
    
    # Non-RAG hallucination indicators
    df["non_rag_uncertainty"] = df["non_rag_answer"].str.contains(
        "|".join(hallucination_patterns), 
        case=False, regex=True
    )
    non_rag_uncertainty_count = df["non_rag_uncertainty"].sum()
    print(f"\n[5] POTENTIAL UNCERTAINTY (Non-RAG)")
    print("-" * 70)
    print(f"Answers with uncertainty phrases: {non_rag_uncertainty_count} ({non_rag_uncertainty_count/total*100:.1f}%)")
    
    # Analysis of RAG losses - what patterns?
    rag_losses = df[df["rag_better"] == 0]
    
    print(f"\n[6] RAG LOSS ANALYSIS ({len(rag_losses)} cases)")
    print("-" * 70)
    if len(rag_losses) > 0:
        print(f"Avg RAG length when losing: {rag_losses['rag_length'].mean():.0f} chars")
        print(f"Avg Non-RAG length when winning: {rag_losses['non_rag_length'].mean():.0f} chars")
        print(f"RAG had sources in losses: {rag_losses['rag_has_source'].sum()} ({rag_losses['rag_has_source'].mean()*100:.1f}%)")
        print(f"RAG uncertainty phrases in losses: {rag_losses['rag_uncertainty'].sum()} ({rag_losses['rag_uncertainty'].mean()*100:.1f}%)")
        print(f"Non-RAG uncertainty in wins: {rag_losses['non_rag_uncertainty'].sum()} ({rag_losses['non_rag_uncertainty'].mean()*100:.1f}%)")
    
    # Win rate by answer characteristics
    print(f"\n[7] WIN RATE BY CHARACTERISTICS")
    print("-" * 70)
    
    # RAG with sources vs without
    with_sources = df[df["rag_has_source"]]
    without_sources = df[~df["rag_has_source"]]
    if len(with_sources) > 0:
        print(f"RAG win rate WITH sources: {(with_sources['rag_better'].mean()*100):.1f}% ({len(with_sources)} questions)")
    if len(without_sources) > 0:
        print(f"RAG win rate WITHOUT sources: {(without_sources['rag_better'].mean()*100):.1f}% ({len(without_sources)} questions)")
    
    # RAG with uncertainty vs without
    rag_uncertain = df[df["rag_uncertainty"]]
    rag_confident = df[~df["rag_uncertainty"]]
    if len(rag_uncertain) > 0:
        print(f"RAG win rate WITH uncertainty phrases: {(rag_uncertain['rag_better'].mean()*100):.1f}% ({len(rag_uncertain)} questions)")
    if len(rag_confident) > 0:
        print(f"RAG win rate WITHOUT uncertainty phrases: {(rag_confident['rag_better'].mean()*100):.1f}% ({len(rag_confident)} questions)")
    
    # When RAG is shorter vs longer
    rag_shorter = df[df["length_diff"] < 0]
    rag_longer = df[df["length_diff"] > 0]
    if len(rag_shorter) > 0:
        print(f"RAG win rate when SHORTER: {(rag_shorter['rag_better'].mean()*100):.1f}% ({len(rag_shorter)} questions)")
    if len(rag_longer) > 0:
        print(f"RAG win rate when LONGER: {(rag_longer['rag_better'].mean()*100):.1f}% ({len(rag_longer)} questions)")
    
    # Answer completeness indicators
    completeness_indicators = [
        r"\b(?:answer|response|explanation|information)\b",
        r"\b(?:according|based|per|under)\b.*\b(?:act|section|provision|law)\b",
    ]
    
    df["rag_completeness"] = df["rag_answer"].str.contains(
        "|".join(completeness_indicators), 
        case=False, regex=True
    )
    
    print(f"\n[8] COMPLETENESS INDICATORS")
    print("-" * 70)
    print(f"RAG answers with completeness phrases: {df['rag_completeness'].sum()} ({df['rag_completeness'].mean()*100:.1f}%)")
    
    # Key insights
    print(f"\n[9] KEY INSIGHTS")
    print("-" * 70)
    
    insights = []
    if df['rag_has_source'].mean() < 0.8:
        insights.append(f"[!] Only {df['rag_has_source'].mean()*100:.1f}% of RAG answers cite sources - consider improving citation")
    
    if len(rag_losses) > 0 and rag_losses['rag_has_source'].mean() < df['rag_has_source'].mean():
        insights.append(f"[!] RAG loses more when it doesn't cite sources ({(1-rag_losses['rag_has_source'].mean())*100:.1f}% of losses)")
    
    if df['rag_uncertainty'].mean() > 0.3:
        insights.append(f"[!] {df['rag_uncertainty'].mean()*100:.1f}% of RAG answers contain uncertainty phrases - may indicate retrieval issues")
    
    if df['length_diff'].mean() < -100:
        insights.append(f"[+] RAG answers are significantly shorter (avg {abs(df['length_diff'].mean()):.0f} chars) - more concise")
    elif df['length_diff'].mean() > 100:
        insights.append(f"[i] RAG answers are longer (avg {df['length_diff'].mean():.0f} chars) - may be more detailed")
    
    if win_rate > 75:
        insights.append(f"[+] Excellent win rate of {win_rate:.1f}% - RAG is performing very well")
    
    if len(insights) == 0:
        insights.append("[+] All metrics look good!")
    
    for insight in insights:
        print(f"  {insight}")
    
    print("\n" + "="*70)
    
    return df

def create_pdf_report(results_file="rag_evaluation_results_mav.csv", output_pdf="rag_analysis_report_mav.pdf"):
    """Create a PDF report from the analysis results"""
    if not HAS_REPORTLAB:
        print("Error: reportlab is required for PDF generation. Install with: pip install reportlab")
        return None
    
    # Run analysis and capture results
    df = pd.read_csv(results_file)
    
    # Calculate all metrics
    total = len(df)
    rag_wins = df["rag_better"].sum()
    non_rag_wins = total - rag_wins
    win_rate = (rag_wins / total) * 100
    
    df["rag_length"] = df["rag_answer"].str.len()
    df["non_rag_length"] = df["non_rag_answer"].str.len()
    df["length_diff"] = df["rag_length"] - df["non_rag_length"]
    df["rag_has_source"] = df["rag_answer"].str.contains(r"SOURCE\s+\d+", case=False, regex=True)
    df["rag_source_count"] = df["rag_answer"].str.count(r"SOURCE\s+\d+", flags=re.IGNORECASE)
    
    hallucination_patterns = [
        r"not\s+(?:provided|available|found|mentioned|stated|specified|given|included)",
        r"cannot\s+(?:be|provide|determine|find)",
        r"unable\s+to",
        r"no\s+(?:information|data|details|evidence)",
        r"the\s+text\s+(?:does\s+not|do\s+not)",
        r"excerpts?\s+(?:do|does)\s+not",
    ]
    
    df["rag_uncertainty"] = df["rag_answer"].str.contains("|".join(hallucination_patterns), case=False, regex=True)
    df["non_rag_uncertainty"] = df["non_rag_answer"].str.contains("|".join(hallucination_patterns), case=False, regex=True)
    rag_losses = df[df["rag_better"] == 0]
    
    # Create PDF
    doc = SimpleDocTemplate(output_pdf, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    story = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=1  # Center alignment
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    # Title
    story.append(Paragraph("RAG Evaluation Analysis Report", title_style))
    story.append(Spacer(1, 0.2*inch))
    story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    story.append(Paragraph(f"Results File: {results_file}", styles['Normal']))
    story.append(Spacer(1, 0.3*inch))
    
    # Section 1: Basic Metrics
    story.append(Paragraph("[1] BASIC METRICS", heading_style))
    basic_data = [
        ['Metric', 'Value'],
        ['Total Questions', str(total)],
        ['RAG Wins', f"{rag_wins} ({win_rate:.1f}%)"],
        ['Non-RAG Wins', f"{non_rag_wins} ({100-win_rate:.1f}%)"],
    ]
    basic_table = Table(basic_data, colWidths=[3*inch, 2*inch])
    basic_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(basic_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Section 2: Answer Length
    story.append(Paragraph("[2] ANSWER LENGTH ANALYSIS", heading_style))
    length_data = [
        ['Metric', 'Value'],
        ['RAG Avg Length', f"{df['rag_length'].mean():.0f} characters"],
        ['Non-RAG Avg Length', f"{df['non_rag_length'].mean():.0f} characters"],
        ['Avg Difference', f"{df['length_diff'].mean():.0f} chars (RAG - Non-RAG)"],
        ['RAG Shorter', f"{(df['length_diff'] < 0).sum()} questions ({((df['length_diff'] < 0).sum()/total)*100:.1f}%)"],
        ['RAG Longer', f"{(df['length_diff'] > 0).sum()} questions ({((df['length_diff'] > 0).sum()/total)*100:.1f}%)"],
    ]
    length_table = Table(length_data, colWidths=[3*inch, 2*inch])
    length_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(length_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Section 3: Source Citation
    story.append(Paragraph("[3] SOURCE CITATION ANALYSIS (RAG)", heading_style))
    source_data = [
        ['Metric', 'Value'],
        ['Answers with Citations', f"{df['rag_has_source'].sum()} ({df['rag_has_source'].mean()*100:.1f}%)"],
        ['Avg Sources per Answer', f"{df['rag_source_count'].mean():.2f}"],
        ['Max Sources in One Answer', str(df['rag_source_count'].max())],
    ]
    source_table = Table(source_data, colWidths=[3*inch, 2*inch])
    source_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(source_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Section 4: Uncertainty Analysis
    story.append(Paragraph("[4] UNCERTAINTY/INCOMPLETE ANSWER ANALYSIS", heading_style))
    uncertainty_count = df["rag_uncertainty"].sum()
    non_rag_uncertainty_count = df["non_rag_uncertainty"].sum()
    uncertainty_data = [
        ['Model', 'Answers with Uncertainty Phrases', 'Percentage'],
        ['RAG', f"{uncertainty_count}", f"{uncertainty_count/total*100:.1f}%"],
        ['Non-RAG', f"{non_rag_uncertainty_count}", f"{non_rag_uncertainty_count/total*100:.1f}%"],
    ]
    uncertainty_table = Table(uncertainty_data, colWidths=[2*inch, 2.5*inch, 1.5*inch])
    uncertainty_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(uncertainty_table)
    story.append(Spacer(1, 0.2*inch))
    story.append(Paragraph("<i>Note: Uncertainty phrases include 'not provided', 'cannot determine', 'unable to', etc.</i>", styles['Normal']))
    story.append(Spacer(1, 0.3*inch))
    
    # Section 5: RAG Loss Analysis
    if len(rag_losses) > 0:
        story.append(Paragraph("[5] RAG LOSS ANALYSIS", heading_style))
        loss_data = [
            ['Metric', 'Value'],
            ['Number of Losses', str(len(rag_losses))],
            ['Avg RAG Length (when losing)', f"{rag_losses['rag_length'].mean():.0f} chars"],
            ['Avg Non-RAG Length (when winning)', f"{rag_losses['non_rag_length'].mean():.0f} chars"],
            ['RAG Had Sources', f"{rag_losses['rag_has_source'].sum()} ({rag_losses['rag_has_source'].mean()*100:.1f}%)"],
            ['RAG Uncertainty in Losses', f"{rag_losses['rag_uncertainty'].sum()} ({rag_losses['rag_uncertainty'].mean()*100:.1f}%)"],
        ]
        loss_table = Table(loss_data, colWidths=[3*inch, 2*inch])
        loss_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(loss_table)
        story.append(Spacer(1, 0.3*inch))
    
    # Section 6: Win Rate by Characteristics
    story.append(Paragraph("[6] WIN RATE BY CHARACTERISTICS", heading_style))
    with_sources = df[df["rag_has_source"]]
    without_sources = df[~df["rag_has_source"]]
    rag_uncertain = df[df["rag_uncertainty"]]
    rag_confident = df[~df["rag_uncertainty"]]
    rag_shorter = df[df["length_diff"] < 0]
    rag_longer = df[df["length_diff"] > 0]
    
    winrate_data = [
        ['Characteristic', 'Win Rate', 'Questions'],
        ['WITH sources', f"{(with_sources['rag_better'].mean()*100):.1f}%", str(len(with_sources))],
        ['WITHOUT sources', f"{(without_sources['rag_better'].mean()*100):.1f}%", str(len(without_sources))],
        ['WITH uncertainty phrases', f"{(rag_uncertain['rag_better'].mean()*100):.1f}%", str(len(rag_uncertain))],
        ['WITHOUT uncertainty phrases', f"{(rag_confident['rag_better'].mean()*100):.1f}%", str(len(rag_confident))],
        ['When SHORTER', f"{(rag_shorter['rag_better'].mean()*100):.1f}%", str(len(rag_shorter))],
        ['When LONGER', f"{(rag_longer['rag_better'].mean()*100):.1f}%", str(len(rag_longer))],
    ]
    winrate_table = Table(winrate_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
    winrate_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(winrate_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Section 7: Key Insights
    story.append(Paragraph("[7] KEY INSIGHTS", heading_style))
    insights = []
    if df['rag_has_source'].mean() < 0.8:
        insights.append(f"• Only {df['rag_has_source'].mean()*100:.1f}% of RAG answers cite sources - consider improving citation")
    
    if len(rag_losses) > 0 and rag_losses['rag_has_source'].mean() < df['rag_has_source'].mean():
        insights.append(f"• RAG loses more when it doesn't cite sources ({(1-rag_losses['rag_has_source'].mean())*100:.1f}% of losses)")
    
    if df['rag_uncertainty'].mean() > 0.3:
        insights.append(f"• {df['rag_uncertainty'].mean()*100:.1f}% of RAG answers contain uncertainty phrases - may indicate retrieval issues")
    
    if df['length_diff'].mean() < -100:
        insights.append(f"• RAG answers are significantly shorter (avg {abs(df['length_diff'].mean()):.0f} chars) - more concise")
    elif df['length_diff'].mean() > 100:
        insights.append(f"• RAG answers are longer (avg {df['length_diff'].mean():.0f} chars) - may be more detailed")
    
    if win_rate > 75:
        insights.append(f"• Excellent win rate of {win_rate:.1f}% - RAG is performing very well")
    
    if len(insights) == 0:
        insights.append("• All metrics look good!")
    
    for insight in insights:
        story.append(Paragraph(insight, styles['Normal']))
        story.append(Spacer(1, 0.1*inch))
    
    # Build PDF
    doc.build(story)
    print(f"\nPDF report saved to: {output_pdf}")
    return output_pdf

if __name__ == "__main__":
    import sys
    results_file = sys.argv[1] if len(sys.argv) > 1 else "rag_evaluation_results_mav.csv"
    output_pdf = sys.argv[2] if len(sys.argv) > 2 else "rag_guard.pdf"
    
    # Run console analysis
    df = analyze_results(results_file)
    
    # Create PDF report
    if HAS_REPORTLAB:
        create_pdf_report(results_file, output_pdf)
    else:
        print("\nSkipping PDF generation (reportlab not installed)")

