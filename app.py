from flask import Flask, render_template, request, flash, send_file
from utils.extractor import extract_info
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from io import BytesIO
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)
UPLOAD_FOLDER, ALLOWED_EXTENSIONS = 'resumes', {'pdf', 'docx', 'doc'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def generate_pdf(data):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    story = []
    
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor('#ff0000'), spaceAfter=20, alignment=1)
    heading_style = ParagraphStyle('CustomHeading', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#ff0000'), spaceAfter=10, spaceBefore=15)
    normal_style = styles['Normal']
    
    story.append(Paragraph("Resume Analysis Report", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    story.append(Paragraph("Contact Information", heading_style))
    story.append(Paragraph(f"<b>Phone:</b> {data.get('phone', 'N/A')}", normal_style))
    story.append(Paragraph(f"<b>Email:</b> {data.get('email', 'N/A')}", normal_style))
    story.append(Spacer(1, 0.15*inch))
    
    if data.get('education'):
        story.append(Paragraph("Educational Qualifications", heading_style))
        for edu in data['education']:
            edu_text = f"<b>{edu.get('degree', 'N/A')}</b>"
            if edu.get('institution'): edu_text += f"<br/>{edu.get('institution')}"
            if edu.get('year'): edu_text += f"<br/>{edu.get('year')}"
            if edu.get('gpa'): edu_text += f"<br/>{edu.get('gpa')}"
            story.append(Paragraph(edu_text, normal_style))
            story.append(Spacer(1, 0.1*inch))
    elif data.get('qualifications'):
        story.append(Paragraph("Educational Qualifications", heading_style))
        for qual in data['qualifications']:
            story.append(Paragraph(qual, normal_style))
            story.append(Spacer(1, 0.05*inch))
    
    if data.get('languages'):
        story.append(Paragraph("Languages", heading_style))
        lang_text = ", ".join(data['languages'])
        story.append(Paragraph(lang_text, normal_style))
        story.append(Spacer(1, 0.15*inch))
    
    if data.get('skills_by_section'):
        story.append(Paragraph(f"Skills & Qualities ({data.get('total_skills', 0)})", heading_style))
        for section_name, skills_list in data['skills_by_section'].items():
            story.append(Paragraph(f"<b>{section_name}</b>", normal_style))
            skills_text = ", ".join(skills_list)
            story.append(Paragraph(skills_text, normal_style))
            story.append(Spacer(1, 0.1*inch))
    elif data.get('skills'):
        story.append(Paragraph(f"Skills ({data.get('total_skills', 0)})", heading_style))
        skills_text = ", ".join(data['skills'])
        story.append(Paragraph(skills_text, normal_style))
        story.append(Spacer(1, 0.15*inch))
    
    if data.get('filter_keywords'):
        if data.get('found_keywords'):
            story.append(Paragraph("Keywords Found", heading_style))
            keywords_text = ", ".join(data['found_keywords'])
            story.append(Paragraph(keywords_text, normal_style))
            story.append(Spacer(1, 0.15*inch))
        if data.get('missing_keywords'):
            story.append(Paragraph("Keywords Not Found", heading_style))
            keywords_text = ", ".join(data['missing_keywords'])
            story.append(Paragraph(keywords_text, normal_style))
            story.append(Spacer(1, 0.15*inch))
        if data.get('filtered_skills'):
            story.append(Paragraph(f"Matching Skills ({len(data['filtered_skills'])})", heading_style))
            skills_text = ", ".join(data['filtered_skills'])
            story.append(Paragraph(skills_text, normal_style))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

@app.route('/', methods=['GET', 'POST'])
def index():
    data = None
    if request.method == 'POST':
        if 'resume' not in request.files:
            flash('No file uploaded')
            return render_template('index.html')
        file = request.files['resume']
        if not file.filename or '.' not in file.filename or file.filename.rsplit('.', 1)[1].lower() not in ALLOWED_EXTENSIONS:
            flash('Please upload a valid document (.pdf, .doc, or .docx)')
            return render_template('index.html')
        try:
            if not os.path.exists(app.config['UPLOAD_FOLDER']): os.makedirs(app.config['UPLOAD_FOLDER'])
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(file_path)
            data = extract_info(file_path, request.form.get('filter', '').strip())
            os.remove(file_path)
        except Exception as e: flash(f'Error processing file: {str(e)}')
    return render_template('index.html', data=data)

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    try:
        import json
        from datetime import datetime
        data = json.loads(request.form.get('data'))
        pdf_buffer = generate_pdf(data)
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'resume_analysis_{timestamp}.pdf'
        return send_file(pdf_buffer, mimetype='application/pdf', as_attachment=True, download_name=filename)
    except Exception as e:
        flash(f'Error generating PDF: {str(e)}')
        return render_template('index.html')

if __name__ == '__main__':
    try: app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
    except KeyboardInterrupt: pass
    except Exception as e: print(f"Error starting server: {e}")
