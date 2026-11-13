from sqlalchemy import select

from database import SessionLocal
from models import Task


with SessionLocal() as session:

    statement = select(Task).order_by(Task.id)

    tasks = session.scalars(statement).all()

    for task in tasks:
        print(task.id, task.title, task.status)
