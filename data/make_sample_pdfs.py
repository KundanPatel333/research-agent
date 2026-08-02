"""
Generates 3 sample company-policy PDFs used as source documents
for demoing the Research Agent (with Citations).

Run once: python make_sample_pdfs.py
"""

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import os

OUT_DIR = os.path.join(os.path.dirname(__file__), "sample_docs")
os.makedirs(OUT_DIR, exist_ok=True)

styles = getSampleStyleSheet()


def make_pdf(filename, title, sections):
    path = os.path.join(OUT_DIR, filename)
    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=1 * inch, bottomMargin=1 * inch)
    story = [Paragraph(title, styles["Title"]), Spacer(1, 0.3 * inch)]
    for heading, body in sections:
        story.append(Paragraph(heading, styles["Heading2"]))
        story.append(Spacer(1, 0.1 * inch))
        story.append(Paragraph(body, styles["BodyText"]))
        story.append(Spacer(1, 0.25 * inch))
    doc.build(story)
    print(f"Created {path}")


make_pdf(
    "remote_work_policy.pdf",
    "Remote Work Policy",
    [
        ("Eligibility", "Employees who have completed at least 6 months of continuous "
         "service are eligible to apply for remote work. Approval is granted by the "
         "employee's direct manager and must be renewed every 12 months."),
        ("Work Hours", "Remote employees must be reachable during core hours of "
         "10:00 AM to 4:00 PM local time, Monday through Friday. Outside of core "
         "hours, employees may set their own schedule as long as weekly deliverables are met."),
        ("Equipment", "The company provides a laptop and a one-time home-office "
         "stipend of INR 15,000 for remote employees. Employees are responsible for "
         "maintaining a stable internet connection of at least 20 Mbps."),
        ("Security", "Remote employees must use the company VPN for all access to "
         "internal systems and must enable full-disk encryption on any device used for work."),
    ],
)

make_pdf(
    "leave_policy.pdf",
    "Employee Leave Policy",
    [
        ("Annual Leave", "Full-time employees accrue 18 days of paid annual leave "
         "per calendar year, credited at 1.5 days per completed month of service."),
        ("Sick Leave", "Employees are entitled to 10 days of paid sick leave per "
         "year. A medical certificate is required for sick leave exceeding 3 "
         "consecutive days."),
        ("Maternity and Paternity Leave", "Maternity leave is granted for 26 weeks "
         "as per the Maternity Benefit Act. Paternity leave is granted for 2 weeks "
         "and must be availed within 3 months of the child's birth."),
        ("Leave Encashment", "Up to 10 unused annual leave days may be carried "
         "forward to the next year. Leave beyond this cap is encashed at the "
         "employee's basic daily wage at the end of the calendar year."),
    ],
)

make_pdf(
    "it_security_policy.pdf",
    "IT Security Policy",
    [
        ("Password Requirements", "All company accounts must use passwords of at "
         "least 12 characters, including uppercase, lowercase, numbers, and a "
         "special character. Passwords must be changed every 90 days."),
        ("Two-Factor Authentication", "Two-factor authentication (2FA) is mandatory "
         "for access to email, VPN, and all internal admin panels. SMS-based 2FA is "
         "discouraged in favor of authenticator apps."),
        ("Data Handling", "Confidential company data may not be stored on personal "
         "devices or personal cloud storage accounts. All confidential files must "
         "be shared only through the approved company drive."),
        ("Incident Reporting", "Any suspected security incident, including phishing "
         "emails or lost devices, must be reported to the IT Security team within "
         "24 hours of discovery."),
    ],
)
