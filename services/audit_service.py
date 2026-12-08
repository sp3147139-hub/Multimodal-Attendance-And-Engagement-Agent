from database.db import SessionLocal
from database.models import AuditLog


class AuditService:
    """Persists and queries security and operational audit events in SQLite/SQLAlchemy."""

    @staticmethod
    def log_event(
        event_type,
        actor_id=None,
        actor_username="system",
        actor_role="system",
        target_type=None,
        target_id=None,
        details="",
        ip_address=None,
    ):
        db = SessionLocal()
        try:
            entry = AuditLog(
                event_type=event_type,
                actor_id=actor_id,
                actor_username=actor_username or "system",
                actor_role=actor_role or "system",
                target_type=target_type,
                target_id=target_id,
                details=details or "",
                ip_address=ip_address,
            )
            db.add(entry)
            db.commit()
            return entry.id
        except Exception as e:
            db.rollback()
            print(f"[!] AuditLog write error: {e}")
            return None
        finally:
            db.close()

    @staticmethod
    def get_logs(event_type=None, actor_role=None, limit=200):
        db = SessionLocal()
        try:
            query = db.query(AuditLog)
            if event_type:
                query = query.filter(AuditLog.event_type == event_type)
            if actor_role:
                query = query.filter(AuditLog.actor_role == actor_role)
            rows = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
            return [r.to_dict() for r in rows]
        finally:
            db.close()
