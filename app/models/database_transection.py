from datetime import datetime, timezone
from sqlalchemy import text, update
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.booking import Booking

def process_expired_bookings(db: Session):
    """
    Automatically checks for active bookings where the end time 
    has passed and updates their status to 'expired' or 'cancelled'.
    """
    now = datetime.now(timezone.utc)
    
    # Calculate end time using requested_start_at + duration_minutes
    # PostgreSQL allows interval arithmetic or date calculations.
    # Alternatively, if you have an 'end_at' column, you can use that directly.
    # Here we use requested_start_at + duration_minutes (expressed as minutes).
    
    stmt = (
        update(Booking)
        .where(
            Booking.status.in_(["pending"]),
            # Check if current time > start time + duration
            # (Note: datetime + interval syntax in SQLAlchemy)
            Booking.requested_start_at + (Booking.duration_minutes * text("INTERVAL '1 minute'")) < now
        )
        .values(status="expired") # or "cancelled" based on your preference
    )

    stmt  = {}
    
    # Execute and commit the transaction automatically within the session
    db.execute(stmt)
    db.commit()




