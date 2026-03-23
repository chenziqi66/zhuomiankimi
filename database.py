import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class TaskDatabase:
    def __init__(self, db_path: str = "tasks.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT,
                priority TEXT DEFAULT 'medium',
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_task(self, title: str, description: str = "", due_date: str = "", 
                 priority: str = "medium") -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO tasks (title, description, due_date, priority, status)
            VALUES (?, ?, ?, ?, ?)
        """, (title, description, due_date, priority, "pending"))
        
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id
    
    def update_task(self, task_id: int, title: str = None, description: str = None,
                    due_date: str = None, priority: str = None, status: str = None) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if title is not None:
            updates.append("title = ?")
            params.append(title)
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        if due_date is not None:
            updates.append("due_date = ?")
            params.append(due_date)
        if priority is not None:
            updates.append("priority = ?")
            params.append(priority)
        if status is not None:
            updates.append("status = ?")
            params.append(status)
            if status == "completed":
                updates.append("completed_at = ?")
                params.append(datetime.now().isoformat())
            else:
                updates.append("completed_at = NULL")
        
        if not updates:
            conn.close()
            return False
        
        params.append(task_id)
        query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?"
        
        cursor.execute(query, params)
        conn.commit()
        conn.close()
        return True
    
    def delete_task(self, task_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        
        conn.commit()
        conn.close()
        return True
    
    def get_task(self, task_id: int) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def get_all_tasks(self, priority: str = None, status: str = None, 
                      sort_by: str = "created_at") -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM tasks WHERE 1=1"
        params = []
        
        if priority:
            query += " AND priority = ?"
            params.append(priority)
        if status:
            query += " AND status = ?"
            params.append(status)
        
        # 排序
        if sort_by == "due_date":
            query += " ORDER BY CASE WHEN due_date = '' THEN 1 ELSE 0 END, due_date"
        elif sort_by == "priority":
            priority_order = "CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END"
            query += f" ORDER BY {priority_order}"
        else:
            query += " ORDER BY created_at DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        conn.close()
        
        return [dict(row) for row in rows]
    
    def toggle_task_status(self, task_id: int) -> bool:
        task = self.get_task(task_id)
        if not task:
            return False
        
        new_status = "completed" if task["status"] == "pending" else "pending"
        return self.update_task(task_id, status=new_status)
    
    def export_to_json(self, filepath: str):
        tasks = self.get_all_tasks()
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(tasks, f, ensure_ascii=False, indent=2)
    
    def import_from_json(self, filepath: str):
        with open(filepath, 'r', encoding='utf-8') as f:
            tasks = json.load(f)
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        for task in tasks:
            cursor.execute("""
                INSERT INTO tasks (id, title, description, due_date, priority, status, created_at, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description,
                    due_date = excluded.due_date,
                    priority = excluded.priority,
                    status = excluded.status,
                    completed_at = excluded.completed_at
            """, (task.get("id"), task.get("title"), task.get("description"),
                  task.get("due_date"), task.get("priority", "medium"),
                  task.get("status", "pending"), task.get("created_at"),
                  task.get("completed_at")))
        
        conn.commit()
        conn.close()
    
    def get_statistics(self) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) as total FROM tasks")
        total = cursor.fetchone()["total"]
        
        cursor.execute("SELECT COUNT(*) as pending FROM tasks WHERE status = 'pending'")
        pending = cursor.fetchone()["pending"]
        
        cursor.execute("SELECT COUNT(*) as completed FROM tasks WHERE status = 'completed'")
        completed = cursor.fetchone()["completed"]
        
        cursor.execute("SELECT COUNT(*) as high_priority FROM tasks WHERE priority = 'high' AND status = 'pending'")
        high_priority = cursor.fetchone()["high_priority"]
        
        conn.close()
        
        return {
            "total": total,
            "pending": pending,
            "completed": completed,
            "high_priority": high_priority
        }
