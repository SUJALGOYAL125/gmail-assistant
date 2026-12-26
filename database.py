from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///assistant.db")


class Base(DeclarativeBase):
    pass


class Email(Base):
    __tablename__ = "emails"

    message_id: Mapped[str] = mapped_column(primary_key=True)
    sender: Mapped[str]
    subject: Mapped[str]
    date: Mapped[str]
    category: Mapped[str]


class Job(Base):
    __tablename__ = "jobs"

    message_id: Mapped[str] = mapped_column(
        ForeignKey("emails.message_id"), primary_key=True
    )
    recruiter_email: Mapped[str]
    company: Mapped[str]
    position: Mapped[str]
    location: Mapped[str]
    salary: Mapped[str]
    skills: Mapped[str]
    deadline: Mapped[str]

class Draft(Base):
    __tablename__ = "drafts"

    message_id: Mapped[str] = mapped_column(
        ForeignKey("emails.message_id"), primary_key=True
    )
    recipient: Mapped[str]
    subject: Mapped[str]
    body: Mapped[str]
    status: Mapped[str]


def create_tables():
    Base.metadata.create_all(engine)


def is_processed(message_id):
    with Session(engine) as session:
        return session.get(Email, message_id) is not None


def save_email(email, category, job=None):
    with Session(engine) as session, session.begin():
        session.merge(Email(
            message_id=email["id"],
            sender=email["sender"],
            subject=email["subject"],
            date=email["date"],
            category=category,
        ))
        if job:
            session.merge(Job(**job))


if __name__ == "__main__":
    create_tables()
    print("Database ready.")