from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from personal_expense_tracker.adapters.database.base import Base

transaction_tags = Table(
    "transaction_tags",
    Base.metadata,
    Column(
        "transaction_id",
        Uuid(as_uuid=True),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        Uuid(as_uuid=True),
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class UserRecord(Base):
    """Обліковий запис користувача."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    owned_wallets: Mapped[list["WalletRecord"]] = relationship(
        back_populates="owner",
    )
    memberships: Mapped[list["WalletMemberRecord"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class WalletRecord(Base):
    """Гаманець користувача."""

    __tablename__ = "wallets"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    owner_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="UAH",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    owner: Mapped["UserRecord"] = relationship(
        back_populates="owned_wallets",
    )
    members: Mapped[list["WalletMemberRecord"]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
    )
    categories: Mapped[list["CategoryRecord"]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
    )
    transactions: Mapped[list["TransactionRecord"]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
    )
    budgets: Mapped[list["BudgetRecord"]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
    )
    tags: Mapped[list["TagRecord"]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
    )
    import_batches: Mapped[list["ImportBatchRecord"]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
    )


class WalletMemberRecord(Base):
    """Учасник спільного гаманця."""

    __tablename__ = "wallet_members"

    __table_args__ = (
        UniqueConstraint(
            "wallet_id",
            "user_id",
            name="uq_wallet_members_wallet_user",
        ),
        CheckConstraint(
            "role IN ('editor', 'viewer')",
            name="valid_wallet_member_role",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    wallet_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    wallet: Mapped["WalletRecord"] = relationship(
        back_populates="members",
    )
    user: Mapped["UserRecord"] = relationship(
        back_populates="memberships",
    )


class CategoryRecord(Base):
    """Категорія доходів або витрат."""

    __tablename__ = "categories"

    __table_args__ = (
        UniqueConstraint(
            "wallet_id",
            "name",
            name="uq_categories_wallet_name",
        ),
        CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="valid_category_transaction_type",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    wallet_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    transaction_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    wallet: Mapped["WalletRecord"] = relationship(
        back_populates="categories",
    )
    transactions: Mapped[list["TransactionRecord"]] = relationship(
        back_populates="category",
    )
    budgets: Mapped[list["BudgetRecord"]] = relationship(
        back_populates="category",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class TransactionRecord(Base):
    """Фінансова транзакція."""

    __tablename__ = "transactions"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="positive_transaction_amount",
        ),
        CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="valid_transaction_type",
        ),
        UniqueConstraint(
            "wallet_id",
            "external_id",
            name="uq_transactions_wallet_external_id",
        ),
        UniqueConstraint(
            "wallet_id",
            "deduplication_key",
            name="uq_transactions_wallet_deduplication_key",
        ),
        Index(
            "ix_transactions_wallet_occurred_at",
            "wallet_id",
            "occurred_at",
        ),
        Index(
            "ix_transactions_wallet_category",
            "wallet_id",
            "category_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    wallet_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    import_batch_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        nullable=True,
    )
    transaction_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="UAH",
    )
    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        default="",
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    external_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    deduplication_key: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    wallet: Mapped["WalletRecord"] = relationship(
        back_populates="transactions",
    )
    category: Mapped["CategoryRecord"] = relationship(
        back_populates="transactions",
    )
    import_batch: Mapped["ImportBatchRecord | None"] = relationship(
        back_populates="transactions",
    )
    tags: Mapped[list["TagRecord"]] = relationship(
        secondary=transaction_tags,
        back_populates="transactions",
    )


class BudgetRecord(Base):
    """Бюджет для певної категорії та періоду."""

    __tablename__ = "budgets"

    __table_args__ = (
        CheckConstraint(
            "limit_amount > 0",
            name="positive_budget_limit",
        ),
        CheckConstraint(
            "period_start <= period_end",
            name="valid_budget_period",
        ),
        UniqueConstraint(
            "wallet_id",
            "category_id",
            "period_start",
            "period_end",
            name="uq_budgets_wallet_category_period",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    wallet_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    limit_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )
    period_start: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    period_end: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    wallet: Mapped["WalletRecord"] = relationship(
        back_populates="budgets",
    )
    category: Mapped["CategoryRecord"] = relationship(
        back_populates="budgets",
    )


class TagRecord(Base):
    """Тег для класифікації транзакцій."""

    __tablename__ = "tags"

    __table_args__ = (
        UniqueConstraint(
            "wallet_id",
            "name",
            name="uq_tags_wallet_name",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    wallet_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    wallet: Mapped["WalletRecord"] = relationship(
        back_populates="tags",
    )
    transactions: Mapped[list["TransactionRecord"]] = relationship(
        secondary=transaction_tags,
        back_populates="tags",
    )


class ImportBatchRecord(Base):
    """Пакет імпорту банківської виписки."""

    __tablename__ = "import_batches"

    __table_args__ = (
        CheckConstraint(
            "file_format IN ('csv', 'ofx')",
            name="valid_import_file_format",
        ),
        CheckConstraint(
            "status IN "
            "('pending', 'processing', 'completed', "
            "'completed_with_errors', 'failed')",
            name="valid_import_status",
        ),
        CheckConstraint(
            "total_records >= 0",
            name="nonnegative_total_records",
        ),
        CheckConstraint(
            "imported_records >= 0",
            name="nonnegative_imported_records",
        ),
        CheckConstraint(
            "skipped_records >= 0",
            name="nonnegative_skipped_records",
        ),
        CheckConstraint(
            "failed_records >= 0",
            name="nonnegative_failed_records",
        ),
        CheckConstraint(
            "imported_records + skipped_records + failed_records "
            "<= total_records",
            name="valid_import_record_counters",
        ),
        CheckConstraint(
            "length(file_hash) = 64",
            name="valid_import_file_hash_length",
        ),
        UniqueConstraint(
            "wallet_id",
            "file_hash",
            name="uq_import_batches_wallet_file_hash",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    wallet_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
    )
    uploaded_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    file_format: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
    )
    file_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    total_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )
    imported_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )
    skipped_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )
    failed_records: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    wallet: Mapped["WalletRecord"] = relationship(
        back_populates="import_batches",
    )
    transactions: Mapped[list["TransactionRecord"]] = relationship(
        back_populates="import_batch",
    )