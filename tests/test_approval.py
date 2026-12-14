
from uuid import uuid4

from backend.agents.approval import (
    save_task,
    get_task,
    review_task
)

def test_approval_workflow():

    task_id = str(uuid4())

    save_task(
        task_id=task_id,
        user_request="Explain synthetic report",
        explanation_draft="Synthetic explanation",
        status="pending_review"
    )

    task = get_task(task_id)

    assert task is not None
    assert task["status"] == "pending_review"

    updated = review_task(
        task_id,
        "approved"
    )

    assert updated is True

    task = get_task(task_id)

    assert task is not None
    assert task["status"] == "approved"
    assert task["clinician_decision"] == "approved"

def test_duplicate_review():

    task_id = str(uuid4())

    save_task(
        task_id,
        "Test task",
        "Test draft",
        "pending_review"
    )

    assert review_task(
        task_id,
        "rejected"
    ) is True

    assert review_task(
        task_id,
        "approved"
    ) is False