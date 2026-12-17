"""here i have updated the constraint like CheckConstraint over with expired

Revision ID: 4de0db1e5eff
Revises: 225ff1851cd9
Create Date: 2026-11-02 14:53:03.490461

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4de0db1e5eff'
down_revision: Union[str, Sequence[str], None] = '225ff1851cd9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_booking_status",
        "bookings",
        type_="check",
    )

    op.create_check_constraint(
        "ck_booking_status",
        "bookings",
        """
        status IN (
            'pending',
            'confirmed',
            'rejected',
            'cancelled',
            'expired',
            'over',
            'done'
        )
        """,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_booking_status",
        "bookings",
        type_="check",
    )

    op.create_check_constraint(
        "ck_booking_status",
        "bookings",
        """
        status IN (
            'pending',
            'confirmed',
            'rejected',
            'cancelled',
            'expired'
        )
        """,
    )