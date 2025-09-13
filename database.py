"""
Database models and connection for file tracking with S3 versioning.
"""
import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

from config import settings


class DatabaseManager:
    """Database manager for file tracking."""
    
    def __init__(self, db_path: str = "files.db"):
        """Initialize database connection."""
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create files table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_key TEXT UNIQUE NOT NULL,
                    file_name TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    file_size INTEGER,
                    bucket_name TEXT NOT NULL,
                    s3_version_id TEXT,
                    is_deleted BOOLEAN DEFAULT FALSE,
                    deleted_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_key ON files(file_key)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_is_deleted ON files(is_deleted)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_deleted_at ON files(deleted_at)")
            
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """Get database connection with context manager."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
        finally:
            conn.close()
    
    def create_file_record(
        self, 
        file_key: str, 
        file_name: str, 
        content_type: str, 
        file_size: Optional[int] = None,
        s3_version_id: Optional[str] = None
    ) -> int:
        """Create a new file record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO files (file_key, file_name, content_type, file_size, bucket_name, s3_version_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (file_key, file_name, content_type, file_size, settings.aws_s3_bucket_name, s3_version_id))
            conn.commit()
            return cursor.lastrowid
    
    def get_file_by_key(self, file_key: str) -> Optional[Dict[str, Any]]:
        """Get file record by key."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM files WHERE file_key = ?", (file_key,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def mark_file_deleted(self, file_key: str, s3_version_id: Optional[str] = None) -> bool:
        """Mark file as deleted."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE files 
                SET is_deleted = TRUE, deleted_at = CURRENT_TIMESTAMP, s3_version_id = ?
                WHERE file_key = ?
            """, (s3_version_id, file_key))
            conn.commit()
            return cursor.rowcount > 0
    
    def restore_file(self, file_key: str) -> bool:
        """Mark file as restored."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE files 
                SET is_deleted = FALSE, deleted_at = NULL
                WHERE file_key = ?
            """, (file_key,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_deleted_files(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get list of deleted files."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM files 
                WHERE is_deleted = TRUE 
                ORDER BY deleted_at DESC 
                LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_all_files(self, include_deleted: bool = False, limit: int = 100) -> List[Dict[str, Any]]:
        """Get list of all files."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if include_deleted:
                cursor.execute("""
                    SELECT * FROM files 
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (limit,))
            else:
                cursor.execute("""
                    SELECT * FROM files 
                    WHERE is_deleted = FALSE 
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def delete_file_record(self, file_key: str) -> bool:
        """Permanently delete file record from database."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM files WHERE file_key = ?", (file_key,))
            conn.commit()
            return cursor.rowcount > 0


# Global database instance
db_manager = DatabaseManager()

