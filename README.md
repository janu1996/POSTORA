# POSTORA – Social Media Content Management Studio

POSTORA is a web-based Social Media Content Management Studio developed using **Flask and MySQL**. It provides a centralized platform for creators and businesses to manage their brands, create social media content, organize media files, schedule posts, handle approval workflows, and monitor content activities.

POSTORA simplifies social media content management by bringing essential content planning and management operations together in one application.

---

## Features

### 1. User Authentication & Profile Management
- User registration and login.
- Email verification using a 6-digit OTP.
- OTP expiry, resend cooldown, and verification attempt limits.
- Secure password reset functionality.
- User profile management.
- Profile photo upload, update, and removal.

### 2. Brand Management
- Create and manage brand profiles.
- Edit and delete brand information.
- Upload and manage brand logos.
- Organize content based on brands.

### 3. Content Studio
- Create, edit, delete, and duplicate social media posts.
- Select social media platforms.
- Add captions and hashtags.
- Save posts as drafts.
- Submit posts for reviewer approval.
- Manage content through different statuses.

### 4. Media Library
- Upload and manage media files.
- Preview uploaded images.
- Reuse existing media while creating posts.
- Delete unwanted media files.
- Organize uploaded content in one place.

### 5. Content Calendar
- Organize planned and scheduled content.
- View content based on dates.
- Manage upcoming posts.
- Track content scheduling activities.

### 6. Approval Management
- Assign reviewers to submitted posts.
- Submit posts for approval.
- Allow assigned reviewers to approve or reject posts.
- Provide feedback when rejecting posts.
- View approval status and review history.
- Synchronize post and approval statuses.

### 7. Dashboard & Analytics
- View content statistics.
- Track post statuses.
- Monitor recent activities.
- Analyze content performance.
- Filter analytics by date and platform.

### 8. History Management
- Track content-related activities.
- Maintain records of post operations.
- Review previous approval and rejection activities.

---

## Technology Stack

### Frontend
- HTML5
- CSS3
- JavaScript
- Bootstrap

### Backend
- Python
- Flask
- Flask-SQLAlchemy

### Database
- MySQL
- PyMySQL

### Development Tools
- Visual Studio Code
- Git
- GitHub
- MySQL Workbench

---

## Project Structure

```text
POSTORA/
│
├── app.py
├── models.py
├── create_db.py
├── setup.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── content.html
│   ├── create_post.html
│   ├── approvals.html
│   ├── calendar.html
│   ├── media_library.html
│   └── ...
│
├── static/
│   ├── css/
│   ├── js/
│   ├── images/
│   └── uploads/
│
└── venv/
```

*Note: The structure above illustrates the main project components. Actual folders and filenames may vary.*

---

## Installation and Setup

### Prerequisites

Ensure that the following software is installed:

- Python 3.12 or above
- MySQL Server
- Git
- Visual Studio Code (recommended)

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Navigate to the Project Directory

```bash
cd POSTORA
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 6: Configure Environment Variables

Create a `.env` file in the root directory.

Copy the contents of `.env.example` into `.env` and configure the required values.

Example configuration:

```dotenv
SECRET_KEY=your-secret-key

DB_USER=your-database-username
DB_PASSWORD=your-database-password
DB_HOST=localhost
DB_PORT=3306
DB_NAME=your-database-name

SMTP_HOST=your-smtp-host
SMTP_PORT=587
SMTP_USER=your-email
SMTP_PASSWORD=your-email-app-password
```

Replace the placeholder values with your actual database and email configuration.

**Security Note:** Never upload your actual `.env` file, database password, email password, or secret key to GitHub.

### Step 7: Configure MySQL Database

1. Start the MySQL server.
2. Open MySQL Workbench or another MySQL client.
3. Create the database using the database name specified in `.env`.
4. Configure the database username and password.
5. Ensure the database server is running before starting the application.

### Step 8: Initialize the Database

Use the database initialization script and setup instructions provided in the project source code.

Ensure the required tables are created before running the application.

### Step 9: Run the Flask Application

```bash
python app.py
```

### Step 10: Open POSTORA

Open the local URL displayed in your terminal.

Usually:

```text
http://127.0.0.1:5000
```

Register an account and complete email verification to start using POSTORA.

---

## Environment Variables

| Variable | Description |
|---|---|
| SECRET_KEY | Flask application secret key |
| DB_USER | MySQL username |
| DB_PASSWORD | MySQL password |
| DB_HOST | MySQL server hostname |
| DB_PORT | MySQL server port |
| DB_NAME | Database name |
| SMTP_HOST | SMTP server hostname |
| SMTP_PORT | SMTP server port |
| SMTP_USER | Sender email address |
| SMTP_PASSWORD | Email app password |

---

## Security Practices

POSTORA uses environment-based configuration to keep sensitive credentials outside the application source code.

Recommended practices:

- Keep secret keys and passwords in `.env`.
- Do not commit `.env` to GitHub.
- Use strong passwords.
- Protect authenticated routes.
- Validate user permissions for content and approval operations.
- Validate uploaded files and restrict their size and type.
- Disable Flask debug mode in production.
- Use secure configuration for deployment.

---

## Project Objective

The main objective of POSTORA is to simplify social media content management by bringing brand management, content creation, media organization, content scheduling, approval workflows, and analytics into a single centralized application.

It aims to improve content organization, collaboration, and workflow efficiency for creators and businesses.

---

## Future Enhancements

- AI-powered caption generation.
- Automatic hashtag suggestions.
- Platform-specific content recommendations.
- Social media platform integrations.
- Advanced content performance analytics.

---

## Author

**Developed as a Full Stack Web Development Project.**

**Project Name:** POSTORA  
**Project Type:** Social Media Content Management Studio  
**Backend:** Python Flask  
**Database:** MySQL

---

## Acknowledgement

Special thanks to my guide Mr.Saketh sir  who provided guidance and support throughout the development of this project.