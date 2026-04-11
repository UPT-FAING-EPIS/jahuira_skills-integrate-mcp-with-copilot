"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import os
from pathlib import Path
import secrets
from typing import Optional

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")


class LoginRequest(BaseModel):
    username: str
    password: str


class StudentProfileUpsert(BaseModel):
    name: str
    grade_level: str
    semester: str
    section: str
    branch: str
    medium: str
    faculty_advisor: str

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}

# In-memory users with explicit roles for RBAC
users = {
    "admin": {"password": "admin123", "role": "admin"},
    "faculty1": {"password": "faculty123", "role": "faculty"},
    "student1": {"password": "student123", "role": "student"}
}

# Simple token store for demo purposes
active_tokens = {}


# In-memory student profiles keyed by email
students = {
    "michael@mergington.edu": {
        "email": "michael@mergington.edu",
        "name": "Michael",
        "grade_level": "10",
        "semester": "2026-1",
        "section": "A",
        "branch": "Science",
        "medium": "English",
        "faculty_advisor": "faculty1"
    },
    "emma@mergington.edu": {
        "email": "emma@mergington.edu",
        "name": "Emma",
        "grade_level": "11",
        "semester": "2026-1",
        "section": "B",
        "branch": "Technology",
        "medium": "English",
        "faculty_advisor": "faculty1"
    },
    "john@mergington.edu": {
        "email": "john@mergington.edu",
        "name": "John",
        "grade_level": "9",
        "semester": "2026-1",
        "section": "A",
        "branch": "Arts",
        "medium": "Spanish",
        "faculty_advisor": "faculty1"
    }
}


def _get_session_from_token(x_auth_token: str | None):
    if not x_auth_token:
        raise HTTPException(status_code=401, detail="Missing authentication token")

    session = active_tokens.get(x_auth_token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token")

    return session


def _authorize(x_auth_token: str | None, allowed_roles: set[str]):
    session = _get_session_from_token(x_auth_token)
    if session["role"] not in allowed_roles:
        raise HTTPException(status_code=403, detail="Forbidden: insufficient permissions")
    return session


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.post("/auth/login")
def login(credentials: LoginRequest):
    user = users.get(credentials.username)

    if not user or user["password"] != credentials.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = secrets.token_urlsafe(24)
    active_tokens[token] = {
        "username": credentials.username,
        "role": user["role"]
    }
    return {
        "token": token,
        "username": credentials.username,
        "role": user["role"]
    }


@app.get("/auth/me")
def me(x_auth_token: str | None = Header(default=None, alias="X-Auth-Token")):
    session = _get_session_from_token(x_auth_token)
    return session


@app.get("/activities")
def get_activities():
    return activities


@app.get("/students")
def search_students(
    semester: Optional[str] = None,
    section: Optional[str] = None,
    branch: Optional[str] = None,
    medium: Optional[str] = None,
    faculty_advisor: Optional[str] = None
):
    results = list(students.values())

    if semester:
        results = [s for s in results if s["semester"].lower() == semester.lower()]
    if section:
        results = [s for s in results if s["section"].lower() == section.lower()]
    if branch:
        results = [s for s in results if s["branch"].lower() == branch.lower()]
    if medium:
        results = [s for s in results if s["medium"].lower() == medium.lower()]
    if faculty_advisor:
        results = [
            s for s in results
            if s["faculty_advisor"].lower() == faculty_advisor.lower()
        ]

    return {"items": results, "count": len(results)}


@app.get("/students/{email}")
def get_student_profile(email: str):
    student = students.get(email)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@app.put("/students/{email}")
def upsert_student_profile(
    email: str,
    payload: StudentProfileUpsert,
    x_auth_token: str | None = Header(default=None, alias="X-Auth-Token")
):
    _authorize(x_auth_token, {"admin", "faculty"})

    students[email] = {
        "email": email,
        "name": payload.name,
        "grade_level": payload.grade_level,
        "semester": payload.semester,
        "section": payload.section,
        "branch": payload.branch,
        "medium": payload.medium,
        "faculty_advisor": payload.faculty_advisor
    }

    return students[email]


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    x_auth_token: str | None = Header(default=None, alias="X-Auth-Token")
):
    """Sign up a student for an activity"""
    _authorize(x_auth_token, {"admin", "faculty"})

    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    x_auth_token: str | None = Header(default=None, alias="X-Auth-Token")
):
    """Unregister a student from an activity"""
    _authorize(x_auth_token, {"admin", "faculty"})

    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
