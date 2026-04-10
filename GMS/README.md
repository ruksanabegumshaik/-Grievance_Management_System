# GMS - Grievance Management System

A smart, AI-enhanced Grievance Management System (GMS) built with **Flask** and **Python**. This platform allows students to submit grievances, which are then automatically categorized and analyzed for sentiment and priority using NLP techniques.

## 🚀 Features

### For Students
- **Secure Registration & Login:** Register using your Roll Number, Branch, and Section.
- **Submit Grievances:** Easy-to-use form to submit complaints with titles, detailed descriptions, and image uploads for evidence.
- **Smart Categorization:** Automatically identifies if the grievance is related to **Academic, Hostel, Infrastructure, or Transport**.
- **Automated Analysis:** Uses **TextBlob (NLP)** to detect the sentiment (Angry, Sad, Neutral) and assign a priority level (High, Medium, Low) based on the tone and keywords.
- **Grievance Tracking:** Each grievance is assigned a unique tracking token.
- **Notifications:** Real-time updates on grievance status changes.
- **Password Reset:** Securely reset your password via email.

### For Administrators
- **Department-Specific Dashboards:** Admins are assigned to specific departments (Hostel, Infrastructure, etc.) and only see relevant grievances.
- **Super Admin Control:** A master dashboard to oversee all grievances and manage department admins.
- **Status Management:** Update grievance status from *Pending* to *In Progress* or *Resolved*.
- **Resolution Tracking:** Add detailed resolution notes when a grievance is closed.

## 🛠️ Tech Stack

- **Backend:** Flask (Python)
- **Database:** SQLite (SQLAlchemy ORM)
- **Authentication:** Flask-Login
- **Forms & Validation:** Flask-WTF, WTForms
- **AI/NLP:** TextBlob (Sentiment Analysis & Keyword Extraction)
- **Timezone Support:** PyTZ (IST)

## 📁 Project Structure

```text
GMS/
├── backend/
│   ├── static/           # CSS, JS, and uploaded images
│   ├── templates/        # HTML Jinja2 templates
│   ├── app.py            # App factory and configuration
│   ├── models.py         # Database models (User, Grievance, Notification)
│   ├── routes.py         # Main application logic and AI processing
│   ├── forms.py          # WTForms for registration, login, and grievances
│   └── create_db.py      # Script to initialize database and create admins
├── instance/             # Local database storage (SQLite)
├── run.py                # Entry point to run the application
└── requirements.txt      # List of dependencies
```

## ⚙️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/GMS.git
   cd GMS
   ```

2. **Create a virtual environment (Recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the Database:**
   This script will create the tables and set up default admin accounts.
   ```bash
   python backend/create_db.py
   ```

5. **Run the Application:**
   ```bash
   python run.py
   ```
   The app will be available at `http://127.0.0.1:5000`.

## 🔑 Default Admin Credentials

For testing purposes, the following admin accounts are created by `create_db.py`:

| Role | Email | Password |
|------|-------|----------|
| **Super Admin** | `super@admin.com` | `admin123` |
| **Hostel Admin** | `hostel@admin.com` | `admin123` |
| **Academic Admin** | `academic@admin.com` | `admin123` |
| **Infra Admin** | `infra@admin.com` | `admin123` |
| **Transport Admin** | `transport@admin.com` | `admin123` |

## 🤝 Contributing
Contributions are welcome! Please feel free to submit a Pull Request.

## 📜 License
This project is for educational purposes as part of a final year project.
