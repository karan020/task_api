from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import sqlite3
import os

# Configuration
DATABASE_FILE = "database.db"
app = FastAPI(title="Task Management API")

# Database Setup
# Initialize the SQLite database and create the tasks table if it doesn't exist
def init_db():
    
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT CHECK(status IN ('pending', 'completed')) NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Initialize DB on startup
init_db()

# Pydantic Models (Validation)
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, description="Title cannot be empty")
    description: Optional[str] = None
    status: str = Field(default="pending", description="Must be 'pending' or 'completed'")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Buy groceries",
                "description": "Milk, eggs, and bread",
                "status": "pending"
            }
        }
    
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    status: Optional[str] = Field(None, description="Must be 'pending' or 'completed'")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Buy groceries",
                "status": "completed"
            }
        }

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: str
    created_at: str

# Helper Functions
def get_db_connection():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn

def row_to_dict(row):
    return dict(row)

# API Endpoints

@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
#Create a new task
def create_task(task: TaskCreate):
    
    # Validate status manually to ensure strict constraint
    if task.status not in ["pending", "completed"]:
        raise HTTPException(status_code=400, detail="Status must be 'pending' or 'completed'")
    
    created_at = datetime.utcnow().isoformat()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO tasks (title, description, status, created_at) VALUES (?, ?, ?, ?)",
            (task.title, task.description, task.status, created_at)
        )
        conn.commit()
        new_id = cursor.lastrowid
        
        # Fetch the created task to return
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (new_id,))
        row = cursor.fetchone()
        return row_to_dict(row)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/tasks", response_model=List[TaskResponse])
#Retrieve all tasks
def get_all_tasks():
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
    tasks = cursor.fetchall()
    conn.close()
    return [row_to_dict(task) for task in tasks]

@app.get("/tasks/{task_id}", response_model=TaskResponse)
#Retrieve a single task by ID
def get_task(task_id: int):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return row_to_dict(row)

@app.put("/tasks/{task_id}", response_model=TaskResponse)
#Update an existing task
def update_task(task_id: int, updated_task: TaskUpdate):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if task exists
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    existing = cursor.fetchone()
    
    if existing is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Prepare update fields
    data = existing.dict()
    updates = {}
    
    if updated_task.title is not None:
        updates["title"] = updated_task.title
    if updated_task.description is not None:
        updates["description"] = updated_task.description
    if updated_task.status is not None:
        if updated_task.status not in ["pending", "completed"]:
            conn.close()
            raise HTTPException(status_code=400, detail="Status must be 'pending' or 'completed'")
        updates["status"] = updated_task.status
    
    if not updates:
        conn.close()
        return row_to_dict(existing)

    # Build dynamic SQL
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [task_id]
    
    try:
        cursor.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
        conn.commit()
        
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        updated_row = cursor.fetchone()
        return row_to_dict(updated_row)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()
app = FastAPI(title="Task Management API")

# Add this new endpoint
@app.get("/")
def root():
    return {
        "message": "Welcome to the Task Management API",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.delete("/tasks/{task_id}", status_code=status.HTTP_200_OK)
#Delete a task
def delete_task(task_id: int):
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check existence before deleting
    cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    
    return {"message": "Task deleted successfully"}