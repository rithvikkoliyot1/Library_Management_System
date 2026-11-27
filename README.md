# Library Management & Book Recommendation System

## 1. Project Overview

The **Library Management & Book Recommendation System** is a web-based application designed to automate library operations and improve the book discovery experience.

The system allows students to browse books, search the catalogue, borrow and return books, and view their borrowing history. It also provides personalized book recommendations based on previously borrowed books, categories and authors.

Librarians and administrators can manage books, monitor transactions and maintain library records.

## 2. Project Objectives

- Automate book issuing and returning.
- Maintain book availability and borrowing records.
- Provide secure user authentication and role-based access.
- Allow users to search and browse the book catalogue.
- Generate personalized recommendations using borrowing history.
- Simplify library administration and reduce manual work.

## 3. Main Features

1. **User Management:** Registration, login, logout and role-based access for Students, Librarians and Admins.
2. **Book Management:** Add, edit, delete, search and display books.
3. **Issue and Return Management:** Automate book issuing, due-date calculation and returns.
4. **Borrowing History:** Maintain student borrowing records and staff transaction information.
5. **Book Recommendation:** Recommend books based on frequently borrowed categories and authors.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, Jinja |
| Backend | Python, Flask |
| Database | SQLite |
| Code Editor | Visual Studio Code |
| Version Control | Git and GitHub |
| Project Management | Trello |
| Diagrams | diagrams.net (draw.io) |

## 5. Recommendation Method

The system uses a history-based recommendation algorithm.

- Retrieve the student's borrowing history.
- Identify frequently borrowed categories and authors.
- Match available books against these preferences.
- Exclude already borrowed and unavailable books.
- Calculate recommendation scores using:

  **Score = (2 × Category Count) + (1 × Author Match)**

- Display up to five recommended books with reasons for selection.

## 6. Project Structure

```text
Library-Management-System/
│
├── src/
│   ├── app.py
│   ├── database.py
│   ├── authentication.py
│   ├── books.py
│   ├── transactions.py
│   ├── recommendations.py
│   └── seed.py
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── books.html
│   ├── issue_return.html
│   └── recommendations.html
│
├── static/
│   └── style.css
│
├── tests/
│
├── requirements/
├── planning/
├── diagrams/
├── report/
├── presentation/
│
├── requirements.txt
├── .gitignore
└── README.md
```

## 7. Installation and Execution

### Prerequisites
- Python 3.10 or later
- Visual Studio Code
- Git

### Step 1: Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/library-management-recommendation-system.git
cd library-management-recommendation-system
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

### Step 3: Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

Mac/Linux:

```bash
source .venv/bin/activate
```

### Step 4: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Initialize the database

Run the database initialization or seed script after it has been implemented:

```bash
python src/seed.py
```

### Step 6: Run the application

```bash
python src/app.py
```

Open the following address in your browser:

http://127.0.0.1:5000

## 8. Team Members and Responsibilities

| Member | Responsibility |
|---|---|
| Vedanth | Database design and backend integration |
| Pranav | Book management, issue/return and borrowing history |
| Samrudh | Recommendation algorithm and testing |
| Rithvik | Authentication, frontend and GitHub management |

## 9. Project Management

The project is managed using Trello with a five-day development schedule.

- Day 1: Planning, design and environment setup.
- Day 2: Database, authentication and book management.
- Day 3: Issue/return and borrowing history.
- Day 4: Recommendation system and integration.
- Day 5: Testing, documentation and submission.

## 10. Version Control

GitHub is used for collaborative development and version control.

- Maintain meaningful commit messages.
- Use separate branches for individual features where appropriate.
- Review changes before merging into the main branch.
- Keep the repository updated throughout development.

## 11. Security and Ethical Considerations

- Protect user passwords using secure password hashing.
- Restrict access according to user roles.
- Protect personal and borrowing information.
- Avoid exposing passwords, private information or confidential files.
- Ensure recommendations do not unfairly restrict users to a limited range of books.
- Acknowledge external libraries and resources used.

## 12. Future Enhancements

- Book reservation and waiting lists.
- Email notifications for due dates.
- Fine calculation for overdue books.
- More advanced recommendation techniques.
- Online deployment and multi-library support.

---

**Project:** Library Management & Book Recommendation System  
**Course:** Software Engineering  
**Assessment:** Continuous Comprehensive Assessment (CCA) – Team Project
