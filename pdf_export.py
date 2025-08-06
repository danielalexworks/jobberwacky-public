# pdf_export.py

from weasyprint import HTML
import os
from jinja2 import Template
import re
import pathlib
from datetime import datetime
from config import NAME,EMAIL,PHONE

os.environ["G_MESSAGES_DEBUG"] = "none"

def sanitize_filepath(name, replacement='_'):
    try:
        parts = name.split('generated')
        name = parts.pop()
        # Remove invalid characters for most filesystems
        name = re.sub(r'[<>:"/\\|?*]', replacement, name)
        # Remove control characters
        name = re.sub(r'[\x00-\x1F\x7F]', '', name)
        # Strip leading/trailing whitespace and dots
        name = name.strip().strip('.')
        name = name.strip("_")
        clean_path = name.encode().decode('unicode_escape')
        normalized_path = os.path.normpath(clean_path)
        safeName = pathlib.Path(normalized_path)
        print(parts)
        print(safeName)

        safe_path = parts[0] + "generated\\" + str(safeName)

    
        return safe_path
    except:
        return name

def export_cover_letter_html_to_pdf(letter_text: str, output_path: str):
    today = datetime.today()
    todayFormatted = f"{today.month}/{today.day}/{today.year}"
    template = Template("""
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; font-size: 14px; line-height:16px;
            letter-spacing:.2px}
            h1, h2, h3, h4 { margin: 0; padding: 0; }

            #namestuff{
                font-size:12px;
                text-align:right;
            }
            #namestuff h3{

            }
            #namestuff h4{
                font-weight:normal;
            }
        </style>
    </head>
    <body>
        <div id='namestuff'>
            <h3>{{ NAME }}</h3>
            <h4>{{ EMAIIL }}</h4>
            <h4>{{ PHONE }}</h4>
            <h4>{{ date }}</h4>
        </div>
        {% for line in letter.splitlines() %}
        <p>{{ line }}</p>
        {% endfor %}
    </body>
    </html>
    """)
    html = template.render(letter=letter_text, date=todayFormatted)
    HTML(string=html).write_pdf(sanitize_filepath(output_path))

def export_cv_json_to_pdf(cv_data: dict, output_path: str):
    template = Template("""
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; font-size: 14px; line-height:16px;
            letter-spacing:.2px}
            h1, h2, h3, h4 { margin: 0; padding: 0; }
            .section { margin-top: 30px; }
            .item { margin-bottom: 15px; }
            ul { margin: 0; padding-left: 20px; }
            #namestuff{
                font-size:12px;
                text-align:right;
            }
            #namestuff h3{

            }
            #namestuff h4{
                font-weight:normal;
            }
            h2{
                text-transform:uppercase;
                font-size:12px;
                color:#555;
            }
            table, td, tr{
            margin:0;
            padding:0;
            padding-right:10px;
            border:none;
            }
            li{
            margin:2px 0;
            }
        </style>
    </head>
    <body>
        <div id='namestuff'>
            <h3>{{ header.name }} - CV</h3>
            <h4>{{ header.email }}</h4>
            <h4>{{ header.phone }}</h4>
            <h4>{{ header.date }}</h4>
        </div>

        <div class="section">
            <h2>Summary</h2>
            <p>{{ summary }}</p>
        </div>

        <div class="section">
            <h2>Education</h2>
            <table>
            {% for e in education %}
            <tr>
                {% if e.degree %}
                    <td><strong>{{ e.degree }}</strong> {{ e.field }}</td><td> {{ e.institution }}</td>
                    
                {% else %}
                    <td></td><td>{{ e.institution }}</td>
                {% endif %}
            </tr>
            
            {% endfor %}
            </table
        </div>

        <div class="section">
            <h2>Experience</h2>
            {% for job in work_experience %}
            <div class="item">
                <strong>{{ job.position }}</strong> at <strong>{{ job.company }}</strong> {{ job.dates }}<br/>
                <ul>
                {% for r in job.responsibilities %}
                    <li>{{ r }}</li>
                {% endfor %}
                </ul>
            </div>
            {% endfor %}
        </div>
        
        
        
    </body>
    </html>
    """)

    html = template.render(
        header=cv_data.get("header", {}),
        summary=cv_data.get("summary", ""),
        work_experience=cv_data.get("work_experience", []),
        education=cv_data.get("education", []),
        cv_data=cv_data
    )
    HTML(string=html).write_pdf(sanitize_filepath(output_path))



'''
{% for label in ["projects", "exhibitions", "publications"] %}
            {% if cv_data[label] %}
            <div class="section">
                <h2>{{ label.title() }}</h2>
                <ul>
                {% for entry in cv_data[label] %}
                    <li><strong>{{ entry.name }}</strong>: {{ entry.description }}</li>
                {% endfor %}
                </ul>
            </div>
            {% endif %}
        {% endfor %}
'''

