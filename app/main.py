import io
import json
import re
import uuid
from datetime import datetime
from pathlib import PurePath

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import BUCKET_NAME, PUBLIC_MINIO_URL, Base, engine, get_db, minio_client
from app.models import (
    AnalyticsMetric,
    AnalyticsSlice,
    ContentStatus,
    DataExport,
    EventParticipant,
    EventParticipantStatus,
    EventResponse,
    EventResponseValue,
    ExportEntityType,
    ExportStatus,
    Gallery,
    GalleryItem,
    KnowledgeBaseArticle,
    KnowledgeBaseStatus,
    Notification,
    NotificationChannel,
    NotificationSetting,
    NotificationType,
    Task,
    TaskAssignee,
    TaskAttachment,
    TaskChecklistItem,
    TaskComment,
    TaskDependency,
    TaskDependencyType,
    TaskPriority,
    TaskStatus,
    TaskStatusHistory,
    TaskWatcher,
    UnitMembership,
    UnitMembershipStatus,
)
from app import schemas

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Press Gallery API",
    description=(
        "API для галерей отрядов. "
        "PostgreSQL хранит данные о галереях и фотографиях, MinIO хранит сами файлы."
    ),
    version="1.0.0",
)


def slugify(text: str) -> str:
    """Create a URL-friendly slug from a gallery title."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return slug or f"gallery-{uuid.uuid4().hex[:8]}"


def get_file_extension(file: UploadFile) -> str:
    """Get a safe file extension from the uploaded filename or content type."""
    suffix = PurePath(file.filename or "").suffix.lower().replace(".", "")
    if suffix:
        return suffix

    content_type_to_extension = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
        "image/gif": "gif",
        "application/pdf": "pdf",
        "text/plain": "txt",
        "application/zip": "zip",
    }
    return content_type_to_extension.get(file.content_type, "bin")


def build_file_url(object_name: str) -> str:
    return f"{PUBLIC_MINIO_URL}/{BUCKET_NAME}/{object_name}"


def ensure_storage_bucket_exists() -> None:
    """Create MinIO bucket and allow public read for local development."""
    if not minio_client.bucket_exists(BUCKET_NAME):
        minio_client.make_bucket(BUCKET_NAME)

    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"AWS": ["*"]},
                "Action": ["s3:GetObject"],
                "Resource": [f"arn:aws:s3:::{BUCKET_NAME}/*"],
            }
        ],
    }
    minio_client.set_bucket_policy(BUCKET_NAME, json.dumps(policy))


def build_gallery_item_response(item: GalleryItem) -> schemas.GalleryItemResponse:
    return schemas.GalleryItemResponse(
        id=item.id,
        gallery_id=item.gallery_id,
        media_id=item.media_id,
        object_name=item.object_name,
        original_filename=item.original_filename,
        content_type=item.content_type,
        file_size=item.file_size,
        caption=item.caption,
        sort_order=item.sort_order,
        uploaded_at=item.uploaded_at,
        file_url=build_file_url(item.object_name),
    )


def build_gallery_response(gallery: Gallery, db: Session) -> schemas.GalleryResponse:
    items = (
        db.query(GalleryItem)
        .filter(GalleryItem.gallery_id == gallery.id)
        .order_by(GalleryItem.sort_order)
        .all()
    )

    return schemas.GalleryResponse(
        id=gallery.id,
        unit_id=gallery.unit_id,
        direction_id=gallery.direction_id,
        event_id=gallery.event_id,
        title=gallery.title,
        slug=gallery.slug,
        description=gallery.description,
        cover_media_id=gallery.cover_media_id,
        status=gallery.status,
        created_by_user_id=gallery.created_by_user_id,
        published_at=gallery.published_at,
        created_at=gallery.created_at,
        updated_at=gallery.updated_at,
        items=[build_gallery_item_response(item) for item in items],
    )


def get_unit_membership_or_404(membership_id: uuid.UUID, db: Session) -> UnitMembership:
    membership = db.query(UnitMembership).filter(UnitMembership.id == membership_id).first()
    if not membership:
        raise HTTPException(status_code=404, detail="Членство не найдено")

    return membership


def get_event_participant_or_404(participant_id: uuid.UUID, db: Session) -> EventParticipant:
    participant = db.query(EventParticipant).filter(EventParticipant.id == participant_id).first()
    if not participant:
        raise HTTPException(status_code=404, detail="Участник мероприятия не найден")

    return participant


def get_event_response_or_404(response_id: uuid.UUID, db: Session) -> EventResponse:
    event_response = db.query(EventResponse).filter(EventResponse.id == response_id).first()
    if not event_response:
        raise HTTPException(status_code=404, detail="Ответ на мероприятие не найден")

    return event_response


def get_notification_or_404(notification_id: uuid.UUID, db: Session) -> Notification:
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")

    return notification


def get_notification_setting_or_404(setting_id: uuid.UUID, db: Session) -> NotificationSetting:
    setting = db.query(NotificationSetting).filter(NotificationSetting.id == setting_id).first()
    if not setting:
        raise HTTPException(status_code=404, detail="Настройка уведомлений не найдена")

    return setting


def get_knowledge_base_article_or_404(article_id: uuid.UUID, db: Session) -> KnowledgeBaseArticle:
    article = db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Статья базы знаний не найдена")

    return article


def get_data_export_or_404(export_id: uuid.UUID, db: Session) -> DataExport:
    data_export = db.query(DataExport).filter(DataExport.id == export_id).first()
    if not data_export:
        raise HTTPException(status_code=404, detail="Экспорт данных не найден")

    return data_export


def get_analytics_slice_or_404(slice_id: uuid.UUID, db: Session) -> AnalyticsSlice:
    analytics_slice = db.query(AnalyticsSlice).filter(AnalyticsSlice.id == slice_id).first()
    if not analytics_slice:
        raise HTTPException(status_code=404, detail="Аналитический срез не найден")

    return analytics_slice


def build_data_export_response(data_export: DataExport) -> schemas.DataExportResponse:
    file_url = build_file_url(data_export.file_object_name) if data_export.file_object_name else None
    return schemas.DataExportResponse(
        id=data_export.id,
        entity_type=data_export.entity_type,
        export_format=data_export.export_format,
        status=data_export.status,
        requested_by_user_id=data_export.requested_by_user_id,
        filters=data_export.filters,
        file_object_name=data_export.file_object_name,
        file_url=file_url,
        error_message=data_export.error_message,
        requested_at=data_export.requested_at,
        completed_at=data_export.completed_at,
        updated_at=data_export.updated_at,
    )


def calculate_count_by_enum(
    model,
    enum_column,
    enum_values: list,
    filters: dict | None,
    db: Session,
) -> dict:
    query = db.query(enum_column, func.count(model.id)).group_by(enum_column)

    if filters:
        for field_name in ["unit_id", "event_id", "user_id"]:
            if field_name in filters and hasattr(model, field_name):
                filter_value = filters[field_name]
                if isinstance(filter_value, str):
                    try:
                        filter_value = uuid.UUID(filter_value)
                    except ValueError:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Фильтр {field_name} должен быть UUID",
                        )
                query = query.filter(getattr(model, field_name) == filter_value)

    counts = {value.value: 0 for value in enum_values}
    for enum_value, count in query.all():
        counts[enum_value.value if hasattr(enum_value, "value") else enum_value] = count

    return {"counts": counts}


def calculate_analytics_result(metric: AnalyticsMetric, filters: dict | None, db: Session) -> dict:
    if metric == AnalyticsMetric.tasks_by_status:
        return calculate_count_by_enum(Task, Task.status, list(TaskStatus), filters, db)
    if metric == AnalyticsMetric.unit_memberships_by_status:
        return calculate_count_by_enum(UnitMembership, UnitMembership.status, list(UnitMembershipStatus), filters, db)
    if metric == AnalyticsMetric.event_participants_by_status:
        return calculate_count_by_enum(EventParticipant, EventParticipant.status, list(EventParticipantStatus), filters, db)
    if metric == AnalyticsMetric.event_responses_by_value:
        return calculate_count_by_enum(EventResponse, EventResponse.response, list(EventResponseValue), filters, db)

    raise HTTPException(status_code=400, detail="Неизвестная метрика аналитического среза")


def get_task_or_404(task_id: uuid.UUID, db: Session) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    return task


def build_task_attachment_response(attachment: TaskAttachment) -> schemas.TaskAttachmentResponse:
    return schemas.TaskAttachmentResponse(
        id=attachment.id,
        task_id=attachment.task_id,
        media_id=attachment.media_id,
        object_name=attachment.object_name,
        original_filename=attachment.original_filename,
        content_type=attachment.content_type,
        file_size=attachment.file_size,
        uploaded_by_user_id=attachment.uploaded_by_user_id,
        uploaded_at=attachment.uploaded_at,
        file_url=build_file_url(attachment.object_name),
    )


def build_task_response(task: Task, db: Session) -> schemas.TaskResponse:
    assignees = (
        db.query(TaskAssignee)
        .filter(TaskAssignee.task_id == task.id)
        .order_by(TaskAssignee.created_at)
        .all()
    )
    watchers = (
        db.query(TaskWatcher)
        .filter(TaskWatcher.task_id == task.id)
        .order_by(TaskWatcher.created_at)
        .all()
    )
    dependencies = (
        db.query(TaskDependency)
        .filter(TaskDependency.task_id == task.id)
        .order_by(TaskDependency.created_at)
        .all()
    )
    checklist_items = (
        db.query(TaskChecklistItem)
        .filter(TaskChecklistItem.task_id == task.id)
        .order_by(TaskChecklistItem.sort_order, TaskChecklistItem.created_at)
        .all()
    )
    comments = (
        db.query(TaskComment)
        .filter(TaskComment.task_id == task.id)
        .order_by(TaskComment.created_at)
        .all()
    )
    attachments = (
        db.query(TaskAttachment)
        .filter(TaskAttachment.task_id == task.id)
        .order_by(TaskAttachment.uploaded_at)
        .all()
    )
    status_history = (
        db.query(TaskStatusHistory)
        .filter(TaskStatusHistory.task_id == task.id)
        .order_by(TaskStatusHistory.changed_at)
        .all()
    )

    return schemas.TaskResponse(
        id=task.id,
        unit_id=task.unit_id,
        direction_id=task.direction_id,
        event_id=task.event_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        created_by_user_id=task.created_by_user_id,
        due_at=task.due_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
        assignees=assignees,
        watchers=watchers,
        dependencies=dependencies,
        checklist_items=checklist_items,
        comments=comments,
        attachments=[build_task_attachment_response(attachment) for attachment in attachments],
        status_history=status_history,
    )


def add_task_status_history(
    task_id: uuid.UUID,
    old_status: TaskStatus | None,
    new_status: TaskStatus,
    changed_by_user_id: uuid.UUID | None,
    db: Session,
) -> TaskStatusHistory:
    history_item = TaskStatusHistory(
        id=uuid.uuid4(),
        task_id=task_id,
        old_status=old_status,
        new_status=new_status,
        changed_by_user_id=changed_by_user_id,
    )
    db.add(history_item)
    return history_item


@app.post(
    "/api/v1/galleries",
    response_model=schemas.GalleryResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Galleries"],
    summary="Создать новую галерею",
    description=(
        "Создаёт галерею в PostgreSQL. "
        "Если указан unit_id, галерея считается привязанной к конкретному отряду."
    ),
)
def create_gallery(payload: schemas.GalleryCreate, db: Session = Depends(get_db)):
    generated_slug = slugify(payload.title)

    existing = db.query(Gallery).filter(Gallery.slug == generated_slug).first()
    if existing:
        generated_slug = f"{generated_slug}-{uuid.uuid4().hex[:6]}"

    gallery = Gallery(
        id=uuid.uuid4(),
        title=payload.title,
        slug=generated_slug,
        description=payload.description,
        unit_id=payload.unit_id,
        direction_id=payload.direction_id,
        event_id=payload.event_id,
        status=ContentStatus.draft,
        created_by_user_id=uuid.uuid4(),
    )

    db.add(gallery)
    db.commit()
    db.refresh(gallery)

    return build_gallery_response(gallery, db)


@app.post(
    "/api/v1/units/{unit_id}/gallery",
    response_model=schemas.GalleryResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Units", "Galleries"],
    summary="Создать галерею для отряда",
    description="Создаёт галерею и автоматически привязывает её к отряду через поле unit_id.",
)
def create_gallery_for_unit(
    unit_id: uuid.UUID,
    payload: schemas.GalleryCreate,
    db: Session = Depends(get_db),
):
    payload.unit_id = unit_id
    return create_gallery(payload=payload, db=db)


@app.post(
    "/api/v1/units/{unit_id}/memberships",
    response_model=schemas.UnitMembershipResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Unit memberships"],
    summary="Добавить пользователя в отряд",
    description="Создаёт запись членства пользователя в отряде с выбранным статусом.",
    responses={409: {"description": "Пользователь уже связан с этим отрядом"}},
)
def create_unit_membership(
    unit_id: uuid.UUID,
    payload: schemas.UnitMembershipCreate,
    db: Session = Depends(get_db),
):
    existing = (
        db.query(UnitMembership)
        .filter(
            UnitMembership.unit_id == unit_id,
            UnitMembership.user_id == payload.user_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Пользователь уже связан с этим отрядом",
        )

    membership = UnitMembership(
        id=uuid.uuid4(),
        unit_id=unit_id,
        user_id=payload.user_id,
        status=payload.status,
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership


@app.get(
    "/api/v1/units/{unit_id}/memberships",
    response_model=schemas.UnitMembershipListResponse,
    tags=["Unit memberships"],
    summary="Получить членства отряда",
    description="Возвращает пользователей, связанных с отрядом. Можно отфильтровать по статусу.",
)
def get_unit_memberships(
    unit_id: uuid.UUID,
    membership_status: UnitMembershipStatus | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(UnitMembership).filter(UnitMembership.unit_id == unit_id)
    if membership_status:
        query = query.filter(UnitMembership.status == membership_status)

    memberships = query.order_by(UnitMembership.created_at.desc()).all()

    return schemas.UnitMembershipListResponse(
        total=len(memberships),
        items=memberships,
    )


@app.get(
    "/api/v1/users/{user_id}/memberships",
    response_model=schemas.UnitMembershipListResponse,
    tags=["Unit memberships"],
    summary="Получить членства пользователя",
    description="Возвращает отряды, с которыми связан пользователь. Можно отфильтровать по статусу.",
)
def get_user_memberships(
    user_id: uuid.UUID,
    membership_status: UnitMembershipStatus | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(UnitMembership).filter(UnitMembership.user_id == user_id)
    if membership_status:
        query = query.filter(UnitMembership.status == membership_status)

    memberships = query.order_by(UnitMembership.created_at.desc()).all()

    return schemas.UnitMembershipListResponse(
        total=len(memberships),
        items=memberships,
    )


@app.get(
    "/api/v1/unit-memberships/{membership_id}",
    response_model=schemas.UnitMembershipResponse,
    tags=["Unit memberships"],
    summary="Получить членство по ID",
    description="Возвращает одну запись членства пользователя в отряде.",
    responses={404: {"description": "Членство не найдено"}},
)
def get_unit_membership(membership_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_unit_membership_or_404(membership_id, db)


@app.patch(
    "/api/v1/unit-memberships/{membership_id}",
    response_model=schemas.UnitMembershipResponse,
    tags=["Unit memberships"],
    summary="Изменить статус членства",
    description="Обновляет статус членства пользователя в отряде.",
    responses={404: {"description": "Членство не найдено"}},
)
def update_unit_membership(
    membership_id: uuid.UUID,
    payload: schemas.UnitMembershipUpdate,
    db: Session = Depends(get_db),
):
    membership = get_unit_membership_or_404(membership_id, db)
    membership.status = payload.status

    db.commit()
    db.refresh(membership)

    return membership


@app.post(
    "/api/v1/events/{event_id}/participants",
    response_model=schemas.EventParticipantResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Event participants"],
    summary="Добавить участника мероприятия",
    description="Создаёт запись участника мероприятия с выбранным статусом.",
    responses={409: {"description": "Пользователь уже добавлен в участники мероприятия"}},
)
def create_event_participant(
    event_id: uuid.UUID,
    payload: schemas.EventParticipantCreate,
    db: Session = Depends(get_db),
):
    existing = (
        db.query(EventParticipant)
        .filter(EventParticipant.event_id == event_id, EventParticipant.user_id == payload.user_id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Пользователь уже добавлен в участники мероприятия",
        )

    participant = EventParticipant(
        id=uuid.uuid4(),
        event_id=event_id,
        user_id=payload.user_id,
        status=payload.status,
        registered_by_user_id=payload.registered_by_user_id,
        note=payload.note,
    )
    db.add(participant)
    db.commit()
    db.refresh(participant)

    return participant


@app.get(
    "/api/v1/events/{event_id}/participants",
    response_model=schemas.EventParticipantListResponse,
    tags=["Event participants"],
    summary="Получить участников мероприятия",
    description="Возвращает участников мероприятия. Можно отфильтровать по статусу.",
)
def get_event_participants(
    event_id: uuid.UUID,
    participant_status: EventParticipantStatus | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(EventParticipant).filter(EventParticipant.event_id == event_id)
    if participant_status:
        query = query.filter(EventParticipant.status == participant_status)

    participants = query.order_by(EventParticipant.created_at.desc()).all()

    return schemas.EventParticipantListResponse(
        total=len(participants),
        items=participants,
    )


@app.get(
    "/api/v1/users/{user_id}/event-participations",
    response_model=schemas.EventParticipantListResponse,
    tags=["Event participants"],
    summary="Получить мероприятия пользователя как участника",
    description="Возвращает мероприятия, где пользователь добавлен как участник. Можно отфильтровать по статусу.",
)
def get_user_event_participations(
    user_id: uuid.UUID,
    participant_status: EventParticipantStatus | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(EventParticipant).filter(EventParticipant.user_id == user_id)
    if participant_status:
        query = query.filter(EventParticipant.status == participant_status)

    participants = query.order_by(EventParticipant.created_at.desc()).all()

    return schemas.EventParticipantListResponse(
        total=len(participants),
        items=participants,
    )


@app.get(
    "/api/v1/event-participants/{participant_id}",
    response_model=schemas.EventParticipantResponse,
    tags=["Event participants"],
    summary="Получить участника мероприятия по ID",
    responses={404: {"description": "Участник мероприятия не найден"}},
)
def get_event_participant(participant_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_event_participant_or_404(participant_id, db)


@app.patch(
    "/api/v1/event-participants/{participant_id}",
    response_model=schemas.EventParticipantResponse,
    tags=["Event participants"],
    summary="Обновить участника мероприятия",
    responses={404: {"description": "Участник мероприятия не найден"}},
)
def update_event_participant(
    participant_id: uuid.UUID,
    payload: schemas.EventParticipantUpdate,
    db: Session = Depends(get_db),
):
    participant = get_event_participant_or_404(participant_id, db)
    changed_fields = payload.model_fields_set
    if "status" in changed_fields:
        if payload.status is None:
            raise HTTPException(status_code=400, detail="Статус участника не может быть пустым")
        participant.status = payload.status
    if "note" in changed_fields:
        participant.note = payload.note

    db.commit()
    db.refresh(participant)

    return participant


@app.post(
    "/api/v1/events/{event_id}/responses",
    response_model=schemas.EventResponseResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Event responses"],
    summary="Добавить ответ на мероприятие",
    description="Создаёт ответ пользователя на мероприятие.",
    responses={409: {"description": "Пользователь уже ответил на это мероприятие"}},
)
def create_event_response(
    event_id: uuid.UUID,
    payload: schemas.EventResponseCreate,
    db: Session = Depends(get_db),
):
    existing = (
        db.query(EventResponse)
        .filter(EventResponse.event_id == event_id, EventResponse.user_id == payload.user_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Пользователь уже ответил на это мероприятие")

    event_response = EventResponse(
        id=uuid.uuid4(),
        event_id=event_id,
        user_id=payload.user_id,
        response=payload.response,
        comment=payload.comment,
    )
    db.add(event_response)
    db.commit()
    db.refresh(event_response)

    return event_response


@app.get(
    "/api/v1/events/{event_id}/responses",
    response_model=schemas.EventResponseListResponse,
    tags=["Event responses"],
    summary="Получить ответы на мероприятие",
    description="Возвращает ответы пользователей на мероприятие. Можно отфильтровать по значению ответа.",
)
def get_event_responses(
    event_id: uuid.UUID,
    response_value: EventResponseValue | None = Query(None, alias="response"),
    db: Session = Depends(get_db),
):
    query = db.query(EventResponse).filter(EventResponse.event_id == event_id)
    if response_value:
        query = query.filter(EventResponse.response == response_value)

    responses = query.order_by(EventResponse.responded_at.desc()).all()

    return schemas.EventResponseListResponse(
        total=len(responses),
        items=responses,
    )


@app.get(
    "/api/v1/users/{user_id}/event-responses",
    response_model=schemas.EventResponseListResponse,
    tags=["Event responses"],
    summary="Получить ответы пользователя на мероприятия",
    description="Возвращает ответы пользователя на мероприятия. Можно отфильтровать по значению ответа.",
)
def get_user_event_responses(
    user_id: uuid.UUID,
    response_value: EventResponseValue | None = Query(None, alias="response"),
    db: Session = Depends(get_db),
):
    query = db.query(EventResponse).filter(EventResponse.user_id == user_id)
    if response_value:
        query = query.filter(EventResponse.response == response_value)

    responses = query.order_by(EventResponse.responded_at.desc()).all()

    return schemas.EventResponseListResponse(
        total=len(responses),
        items=responses,
    )


@app.get(
    "/api/v1/event-responses/{response_id}",
    response_model=schemas.EventResponseResponse,
    tags=["Event responses"],
    summary="Получить ответ на мероприятие по ID",
    responses={404: {"description": "Ответ на мероприятие не найден"}},
)
def get_event_response(response_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_event_response_or_404(response_id, db)


@app.patch(
    "/api/v1/event-responses/{response_id}",
    response_model=schemas.EventResponseResponse,
    tags=["Event responses"],
    summary="Обновить ответ на мероприятие",
    responses={404: {"description": "Ответ на мероприятие не найден"}},
)
def update_event_response(
    response_id: uuid.UUID,
    payload: schemas.EventResponseUpdate,
    db: Session = Depends(get_db),
):
    event_response = get_event_response_or_404(response_id, db)
    changed_fields = payload.model_fields_set
    if "response" in changed_fields:
        if payload.response is None:
            raise HTTPException(status_code=400, detail="Ответ на мероприятие не может быть пустым")
        event_response.response = payload.response
        event_response.responded_at = datetime.utcnow()
    if "comment" in changed_fields:
        event_response.comment = payload.comment

    db.commit()
    db.refresh(event_response)

    return event_response


@app.post(
    "/api/v1/users/{user_id}/notifications",
    response_model=schemas.NotificationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Notifications"],
    summary="Создать уведомление пользователя",
)
def create_notification(
    user_id: uuid.UUID,
    payload: schemas.NotificationCreate,
    db: Session = Depends(get_db),
):
    notification = Notification(
        id=uuid.uuid4(),
        user_id=user_id,
        notification_type=payload.notification_type,
        channel=payload.channel,
        title=payload.title,
        message=payload.message,
        related_entity_type=payload.related_entity_type,
        related_entity_id=payload.related_entity_id,
        data=payload.data,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    return notification


@app.get(
    "/api/v1/users/{user_id}/notifications",
    response_model=schemas.NotificationListResponse,
    tags=["Notifications"],
    summary="Получить уведомления пользователя",
)
def get_user_notifications(
    user_id: uuid.UUID,
    notification_type: NotificationType | None = Query(None, alias="type"),
    channel: NotificationChannel | None = None,
    is_read: bool | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Notification).filter(Notification.user_id == user_id)
    if notification_type:
        query = query.filter(Notification.notification_type == notification_type)
    if channel:
        query = query.filter(Notification.channel == channel)

    unread_total = query.filter(Notification.read_at.is_(None)).count()

    if is_read is True:
        query = query.filter(Notification.read_at.is_not(None))
    elif is_read is False:
        query = query.filter(Notification.read_at.is_(None))

    notifications = query.order_by(Notification.created_at.desc()).all()

    return schemas.NotificationListResponse(
        total=len(notifications),
        unread_total=unread_total,
        items=notifications,
    )


@app.get(
    "/api/v1/notifications/{notification_id}",
    response_model=schemas.NotificationResponse,
    tags=["Notifications"],
    summary="Получить уведомление по ID",
    responses={404: {"description": "Уведомление не найдено"}},
)
def get_notification(notification_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_notification_or_404(notification_id, db)


@app.patch(
    "/api/v1/notifications/{notification_id}",
    response_model=schemas.NotificationResponse,
    tags=["Notifications"],
    summary="Обновить состояние уведомления",
    responses={404: {"description": "Уведомление не найдено"}},
)
def update_notification(
    notification_id: uuid.UUID,
    payload: schemas.NotificationUpdate,
    db: Session = Depends(get_db),
):
    notification = get_notification_or_404(notification_id, db)
    if payload.is_read is True:
        notification.read_at = datetime.utcnow()
    elif payload.is_read is False:
        notification.read_at = None

    db.commit()
    db.refresh(notification)

    return notification


@app.put(
    "/api/v1/users/{user_id}/notification-settings",
    response_model=schemas.NotificationSettingResponse,
    tags=["Notification settings"],
    summary="Создать или обновить настройку уведомлений",
)
def upsert_notification_setting(
    user_id: uuid.UUID,
    payload: schemas.NotificationSettingCreate,
    db: Session = Depends(get_db),
):
    setting = (
        db.query(NotificationSetting)
        .filter(
            NotificationSetting.user_id == user_id,
            NotificationSetting.notification_type == payload.notification_type,
            NotificationSetting.channel == payload.channel,
        )
        .first()
    )
    if setting:
        setting.is_enabled = payload.is_enabled
    else:
        setting = NotificationSetting(
            id=uuid.uuid4(),
            user_id=user_id,
            notification_type=payload.notification_type,
            channel=payload.channel,
            is_enabled=payload.is_enabled,
        )
        db.add(setting)

    db.commit()
    db.refresh(setting)

    return setting


@app.get(
    "/api/v1/users/{user_id}/notification-settings",
    response_model=schemas.NotificationSettingListResponse,
    tags=["Notification settings"],
    summary="Получить настройки уведомлений пользователя",
)
def get_user_notification_settings(
    user_id: uuid.UUID,
    notification_type: NotificationType | None = Query(None, alias="type"),
    channel: NotificationChannel | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(NotificationSetting).filter(NotificationSetting.user_id == user_id)
    if notification_type:
        query = query.filter(NotificationSetting.notification_type == notification_type)
    if channel:
        query = query.filter(NotificationSetting.channel == channel)

    settings = query.order_by(NotificationSetting.created_at.desc()).all()

    return schemas.NotificationSettingListResponse(
        total=len(settings),
        items=settings,
    )


@app.patch(
    "/api/v1/notification-settings/{setting_id}",
    response_model=schemas.NotificationSettingResponse,
    tags=["Notification settings"],
    summary="Обновить настройку уведомлений",
    responses={404: {"description": "Настройка уведомлений не найдена"}},
)
def update_notification_setting(
    setting_id: uuid.UUID,
    payload: schemas.NotificationSettingUpdate,
    db: Session = Depends(get_db),
):
    setting = get_notification_setting_or_404(setting_id, db)
    setting.is_enabled = payload.is_enabled

    db.commit()
    db.refresh(setting)

    return setting


@app.post(
    "/api/v1/knowledge-base/articles",
    response_model=schemas.KnowledgeBaseArticleResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Knowledge base"],
    summary="Создать статью базы знаний",
)
def create_knowledge_base_article(
    payload: schemas.KnowledgeBaseArticleCreate,
    db: Session = Depends(get_db),
):
    generated_slug = slugify(payload.title)
    existing = db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.slug == generated_slug).first()
    if existing:
        generated_slug = f"{generated_slug}-{uuid.uuid4().hex[:6]}"

    article = KnowledgeBaseArticle(
        id=uuid.uuid4(),
        title=payload.title,
        slug=generated_slug,
        summary=payload.summary,
        content=payload.content,
        category=payload.category,
        status=payload.status,
        created_by_user_id=payload.created_by_user_id,
        published_at=datetime.utcnow() if payload.status == KnowledgeBaseStatus.published else None,
    )
    db.add(article)
    db.commit()
    db.refresh(article)

    return article


@app.get(
    "/api/v1/knowledge-base/articles",
    response_model=schemas.KnowledgeBaseArticleListResponse,
    tags=["Knowledge base"],
    summary="Получить статьи базы знаний",
)
def get_knowledge_base_articles(
    article_status: KnowledgeBaseStatus | None = Query(None, alias="status"),
    category: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(KnowledgeBaseArticle)
    if article_status:
        query = query.filter(KnowledgeBaseArticle.status == article_status)
    if category:
        query = query.filter(KnowledgeBaseArticle.category == category)

    articles = query.order_by(KnowledgeBaseArticle.created_at.desc()).all()

    return schemas.KnowledgeBaseArticleListResponse(
        total=len(articles),
        items=articles,
    )


@app.get(
    "/api/v1/knowledge-base/articles/by-slug/{slug}",
    response_model=schemas.KnowledgeBaseArticleResponse,
    tags=["Knowledge base"],
    summary="Получить статью базы знаний по slug",
    responses={404: {"description": "Статья базы знаний не найдена"}},
)
def get_knowledge_base_article_by_slug(slug: str, db: Session = Depends(get_db)):
    article = db.query(KnowledgeBaseArticle).filter(KnowledgeBaseArticle.slug == slug).first()
    if not article:
        raise HTTPException(status_code=404, detail="Статья базы знаний не найдена")

    return article


@app.get(
    "/api/v1/knowledge-base/articles/{article_id}",
    response_model=schemas.KnowledgeBaseArticleResponse,
    tags=["Knowledge base"],
    summary="Получить статью базы знаний по ID",
    responses={404: {"description": "Статья базы знаний не найдена"}},
)
def get_knowledge_base_article(article_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_knowledge_base_article_or_404(article_id, db)


@app.patch(
    "/api/v1/knowledge-base/articles/{article_id}",
    response_model=schemas.KnowledgeBaseArticleResponse,
    tags=["Knowledge base"],
    summary="Обновить статью базы знаний",
    responses={404: {"description": "Статья базы знаний не найдена"}},
)
def update_knowledge_base_article(
    article_id: uuid.UUID,
    payload: schemas.KnowledgeBaseArticleUpdate,
    db: Session = Depends(get_db),
):
    article = get_knowledge_base_article_or_404(article_id, db)
    changed_fields = payload.model_fields_set

    for field_name in ["title", "summary", "content", "category"]:
        if field_name in changed_fields:
            setattr(article, field_name, getattr(payload, field_name))

    if "status" in changed_fields:
        if payload.status is None:
            raise HTTPException(status_code=400, detail="Статус статьи не может быть пустым")
        article.status = payload.status
        if payload.status == KnowledgeBaseStatus.published and article.published_at is None:
            article.published_at = datetime.utcnow()

    db.commit()
    db.refresh(article)

    return article


@app.post(
    "/api/v1/exports",
    response_model=schemas.DataExportResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Data exports"],
    summary="Запросить экспорт данных",
)
def create_data_export(payload: schemas.DataExportCreate, db: Session = Depends(get_db)):
    data_export = DataExport(
        id=uuid.uuid4(),
        entity_type=payload.entity_type,
        export_format=payload.export_format,
        status=ExportStatus.pending,
        requested_by_user_id=payload.requested_by_user_id,
        filters=payload.filters,
    )
    db.add(data_export)
    db.commit()
    db.refresh(data_export)

    return build_data_export_response(data_export)


@app.get(
    "/api/v1/exports",
    response_model=schemas.DataExportListResponse,
    tags=["Data exports"],
    summary="Получить список экспортов данных",
)
def get_data_exports(
    entity_type: ExportEntityType | None = None,
    export_status: ExportStatus | None = Query(None, alias="status"),
    requested_by_user_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(DataExport)
    if entity_type:
        query = query.filter(DataExport.entity_type == entity_type)
    if export_status:
        query = query.filter(DataExport.status == export_status)
    if requested_by_user_id:
        query = query.filter(DataExport.requested_by_user_id == requested_by_user_id)

    exports = query.order_by(DataExport.requested_at.desc()).all()

    return schemas.DataExportListResponse(
        total=len(exports),
        items=[build_data_export_response(data_export) for data_export in exports],
    )


@app.get(
    "/api/v1/exports/{export_id}",
    response_model=schemas.DataExportResponse,
    tags=["Data exports"],
    summary="Получить экспорт данных по ID",
    responses={404: {"description": "Экспорт данных не найден"}},
)
def get_data_export(export_id: uuid.UUID, db: Session = Depends(get_db)):
    data_export = get_data_export_or_404(export_id, db)
    return build_data_export_response(data_export)


@app.patch(
    "/api/v1/exports/{export_id}",
    response_model=schemas.DataExportResponse,
    tags=["Data exports"],
    summary="Обновить экспорт данных",
    responses={404: {"description": "Экспорт данных не найден"}},
)
def update_data_export(
    export_id: uuid.UUID,
    payload: schemas.DataExportUpdate,
    db: Session = Depends(get_db),
):
    data_export = get_data_export_or_404(export_id, db)
    changed_fields = payload.model_fields_set

    if "status" in changed_fields:
        if payload.status is None:
            raise HTTPException(status_code=400, detail="Статус экспорта не может быть пустым")
        data_export.status = payload.status
        if payload.status in [ExportStatus.completed, ExportStatus.failed]:
            data_export.completed_at = datetime.utcnow()
    if "file_object_name" in changed_fields:
        data_export.file_object_name = payload.file_object_name
    if "error_message" in changed_fields:
        data_export.error_message = payload.error_message

    db.commit()
    db.refresh(data_export)

    return build_data_export_response(data_export)


@app.post(
    "/api/v1/analytics/slices",
    response_model=schemas.AnalyticsSliceResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Analytics"],
    summary="Создать аналитический срез",
    description="Считает выбранную метрику и сохраняет результат среза.",
)
def create_analytics_slice(
    payload: schemas.AnalyticsSliceCreate,
    db: Session = Depends(get_db),
):
    result = calculate_analytics_result(payload.metric, payload.filters, db)
    analytics_slice = AnalyticsSlice(
        id=uuid.uuid4(),
        name=payload.name,
        metric=payload.metric,
        filters=payload.filters,
        result=result,
        generated_by_user_id=payload.generated_by_user_id,
    )
    db.add(analytics_slice)
    db.commit()
    db.refresh(analytics_slice)

    return analytics_slice


@app.get(
    "/api/v1/analytics/slices",
    response_model=schemas.AnalyticsSliceListResponse,
    tags=["Analytics"],
    summary="Получить аналитические срезы",
)
def get_analytics_slices(
    metric: AnalyticsMetric | None = None,
    generated_by_user_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(AnalyticsSlice)
    if metric:
        query = query.filter(AnalyticsSlice.metric == metric)
    if generated_by_user_id:
        query = query.filter(AnalyticsSlice.generated_by_user_id == generated_by_user_id)

    slices = query.order_by(AnalyticsSlice.generated_at.desc()).all()

    return schemas.AnalyticsSliceListResponse(
        total=len(slices),
        items=slices,
    )


@app.get(
    "/api/v1/analytics/slices/{slice_id}",
    response_model=schemas.AnalyticsSliceResponse,
    tags=["Analytics"],
    summary="Получить аналитический срез по ID",
    responses={404: {"description": "Аналитический срез не найден"}},
)
def get_analytics_slice(slice_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_analytics_slice_or_404(slice_id, db)


@app.post(
    "/api/v1/tasks",
    response_model=schemas.TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tasks"],
    summary="Создать задачу",
    description="Создаёт задачу и добавляет первую запись в историю статусов.",
)
def create_task(payload: schemas.TaskCreate, db: Session = Depends(get_db)):
    task = Task(
        id=uuid.uuid4(),
        title=payload.title,
        description=payload.description,
        unit_id=payload.unit_id,
        direction_id=payload.direction_id,
        event_id=payload.event_id,
        status=payload.status,
        priority=payload.priority,
        created_by_user_id=payload.created_by_user_id,
        due_at=payload.due_at,
    )

    db.add(task)
    db.flush()
    add_task_status_history(
        task_id=task.id,
        old_status=None,
        new_status=task.status,
        changed_by_user_id=payload.created_by_user_id,
        db=db,
    )
    db.commit()
    db.refresh(task)

    return build_task_response(task, db)


@app.get(
    "/api/v1/tasks",
    response_model=schemas.TaskListResponse,
    tags=["Tasks"],
    summary="Получить список задач",
    description="Возвращает задачи с фильтрами по статусу, приоритету, отряду, исполнителю и наблюдателю.",
)
def get_tasks(
    task_status: TaskStatus | None = Query(None, alias="status"),
    priority: TaskPriority | None = None,
    unit_id: uuid.UUID | None = None,
    assignee_user_id: uuid.UUID | None = None,
    watcher_user_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Task)
    if task_status:
        query = query.filter(Task.status == task_status)
    if priority:
        query = query.filter(Task.priority == priority)
    if unit_id:
        query = query.filter(Task.unit_id == unit_id)
    if assignee_user_id:
        query = query.join(TaskAssignee, TaskAssignee.task_id == Task.id).filter(
            TaskAssignee.user_id == assignee_user_id
        )
    if watcher_user_id:
        query = query.join(TaskWatcher, TaskWatcher.task_id == Task.id).filter(
            TaskWatcher.user_id == watcher_user_id
        )

    tasks = query.distinct().order_by(Task.created_at.desc()).all()

    return schemas.TaskListResponse(
        total=len(tasks),
        items=[build_task_response(task, db) for task in tasks],
    )


@app.get(
    "/api/v1/tasks/{task_id}",
    response_model=schemas.TaskResponse,
    tags=["Tasks"],
    summary="Получить задачу по ID",
    description="Возвращает задачу со связанными исполнителями, наблюдателями, чек-листом, комментариями, вложениями и историей.",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task(task_id: uuid.UUID, db: Session = Depends(get_db)):
    task = get_task_or_404(task_id, db)
    return build_task_response(task, db)


@app.patch(
    "/api/v1/tasks/{task_id}",
    response_model=schemas.TaskResponse,
    tags=["Tasks"],
    summary="Обновить задачу",
    description="Обновляет поля задачи. Если меняется статус, создаёт запись в истории статусов.",
    responses={404: {"description": "Задача не найдена"}},
)
def update_task(
    task_id: uuid.UUID,
    payload: schemas.TaskUpdate,
    db: Session = Depends(get_db),
):
    task = get_task_or_404(task_id, db)
    changed_fields = payload.model_fields_set

    if "status" in changed_fields and payload.status is not None and payload.status != task.status:
        old_status = task.status
        task.status = payload.status
        add_task_status_history(
            task_id=task.id,
            old_status=old_status,
            new_status=payload.status,
            changed_by_user_id=payload.changed_by_user_id,
            db=db,
        )

    for field_name in [
        "title",
        "description",
        "unit_id",
        "direction_id",
        "event_id",
        "priority",
        "due_at",
    ]:
        if field_name in changed_fields:
            setattr(task, field_name, getattr(payload, field_name))

    db.commit()
    db.refresh(task)

    return build_task_response(task, db)


@app.post(
    "/api/v1/tasks/{task_id}/assignees",
    response_model=schemas.TaskAssigneeResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Task assignees"],
    summary="Назначить исполнителя задачи",
    responses={
        404: {"description": "Задача не найдена"},
        409: {"description": "Исполнитель уже назначен на задачу"},
    },
)
def add_task_assignee(
    task_id: uuid.UUID,
    payload: schemas.TaskAssigneeCreate,
    db: Session = Depends(get_db),
):
    get_task_or_404(task_id, db)
    existing = (
        db.query(TaskAssignee)
        .filter(TaskAssignee.task_id == task_id, TaskAssignee.user_id == payload.user_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Исполнитель уже назначен на задачу")

    assignee = TaskAssignee(
        id=uuid.uuid4(),
        task_id=task_id,
        user_id=payload.user_id,
        assigned_by_user_id=payload.assigned_by_user_id,
    )
    db.add(assignee)
    db.commit()
    db.refresh(assignee)

    return assignee


@app.get(
    "/api/v1/tasks/{task_id}/assignees",
    response_model=list[schemas.TaskAssigneeResponse],
    tags=["Task assignees"],
    summary="Получить исполнителей задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_assignees(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    return (
        db.query(TaskAssignee)
        .filter(TaskAssignee.task_id == task_id)
        .order_by(TaskAssignee.created_at)
        .all()
    )


@app.delete(
    "/api/v1/task-assignees/{assignee_id}",
    tags=["Task assignees"],
    summary="Снять исполнителя с задачи",
    responses={404: {"description": "Исполнитель задачи не найден"}},
)
def delete_task_assignee(assignee_id: uuid.UUID, db: Session = Depends(get_db)):
    assignee = db.query(TaskAssignee).filter(TaskAssignee.id == assignee_id).first()
    if not assignee:
        raise HTTPException(status_code=404, detail="Исполнитель задачи не найден")

    db.delete(assignee)
    db.commit()

    return {"status": "success", "message": "Исполнитель снят с задачи"}


@app.post(
    "/api/v1/tasks/{task_id}/watchers",
    response_model=schemas.TaskWatcherResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Task watchers"],
    summary="Добавить наблюдателя задачи",
    responses={
        404: {"description": "Задача не найдена"},
        409: {"description": "Наблюдатель уже добавлен к задаче"},
    },
)
def add_task_watcher(
    task_id: uuid.UUID,
    payload: schemas.TaskWatcherCreate,
    db: Session = Depends(get_db),
):
    get_task_or_404(task_id, db)
    existing = (
        db.query(TaskWatcher)
        .filter(TaskWatcher.task_id == task_id, TaskWatcher.user_id == payload.user_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Наблюдатель уже добавлен к задаче")

    watcher = TaskWatcher(id=uuid.uuid4(), task_id=task_id, user_id=payload.user_id)
    db.add(watcher)
    db.commit()
    db.refresh(watcher)

    return watcher


@app.get(
    "/api/v1/tasks/{task_id}/watchers",
    response_model=list[schemas.TaskWatcherResponse],
    tags=["Task watchers"],
    summary="Получить наблюдателей задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_watchers(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    return (
        db.query(TaskWatcher)
        .filter(TaskWatcher.task_id == task_id)
        .order_by(TaskWatcher.created_at)
        .all()
    )


@app.delete(
    "/api/v1/task-watchers/{watcher_id}",
    tags=["Task watchers"],
    summary="Удалить наблюдателя задачи",
    responses={404: {"description": "Наблюдатель задачи не найден"}},
)
def delete_task_watcher(watcher_id: uuid.UUID, db: Session = Depends(get_db)):
    watcher = db.query(TaskWatcher).filter(TaskWatcher.id == watcher_id).first()
    if not watcher:
        raise HTTPException(status_code=404, detail="Наблюдатель задачи не найден")

    db.delete(watcher)
    db.commit()

    return {"status": "success", "message": "Наблюдатель удалён из задачи"}


@app.post(
    "/api/v1/tasks/{task_id}/dependencies",
    response_model=schemas.TaskDependencyResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Task dependencies"],
    summary="Добавить зависимость между задачами",
    responses={
        400: {"description": "Задача не может зависеть от самой себя"},
        404: {"description": "Задача не найдена"},
        409: {"description": "Зависимость уже добавлена"},
    },
)
def add_task_dependency(
    task_id: uuid.UUID,
    payload: schemas.TaskDependencyCreate,
    db: Session = Depends(get_db),
):
    get_task_or_404(task_id, db)
    get_task_or_404(payload.depends_on_task_id, db)
    if payload.depends_on_task_id == task_id:
        raise HTTPException(status_code=400, detail="Задача не может зависеть от самой себя")

    existing = (
        db.query(TaskDependency)
        .filter(
            TaskDependency.task_id == task_id,
            TaskDependency.depends_on_task_id == payload.depends_on_task_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Зависимость уже добавлена")

    dependency = TaskDependency(
        id=uuid.uuid4(),
        task_id=task_id,
        depends_on_task_id=payload.depends_on_task_id,
        dependency_type=payload.dependency_type,
    )
    db.add(dependency)
    db.commit()
    db.refresh(dependency)

    return dependency


@app.get(
    "/api/v1/tasks/{task_id}/dependencies",
    response_model=list[schemas.TaskDependencyResponse],
    tags=["Task dependencies"],
    summary="Получить зависимости задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_dependencies(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    return (
        db.query(TaskDependency)
        .filter(TaskDependency.task_id == task_id)
        .order_by(TaskDependency.created_at)
        .all()
    )


@app.delete(
    "/api/v1/task-dependencies/{dependency_id}",
    tags=["Task dependencies"],
    summary="Удалить зависимость задачи",
    responses={404: {"description": "Зависимость задачи не найдена"}},
)
def delete_task_dependency(dependency_id: uuid.UUID, db: Session = Depends(get_db)):
    dependency = db.query(TaskDependency).filter(TaskDependency.id == dependency_id).first()
    if not dependency:
        raise HTTPException(status_code=404, detail="Зависимость задачи не найдена")

    db.delete(dependency)
    db.commit()

    return {"status": "success", "message": "Зависимость задачи удалена"}


@app.post(
    "/api/v1/tasks/{task_id}/checklist-items",
    response_model=schemas.TaskChecklistItemResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Task checklist"],
    summary="Добавить пункт чек-листа задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def add_task_checklist_item(
    task_id: uuid.UUID,
    payload: schemas.TaskChecklistItemCreate,
    db: Session = Depends(get_db),
):
    get_task_or_404(task_id, db)
    checklist_item = TaskChecklistItem(
        id=uuid.uuid4(),
        task_id=task_id,
        title=payload.title,
        sort_order=payload.sort_order,
        created_by_user_id=payload.created_by_user_id,
    )
    db.add(checklist_item)
    db.commit()
    db.refresh(checklist_item)

    return checklist_item


@app.get(
    "/api/v1/tasks/{task_id}/checklist-items",
    response_model=list[schemas.TaskChecklistItemResponse],
    tags=["Task checklist"],
    summary="Получить чек-лист задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_checklist_items(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    return (
        db.query(TaskChecklistItem)
        .filter(TaskChecklistItem.task_id == task_id)
        .order_by(TaskChecklistItem.sort_order, TaskChecklistItem.created_at)
        .all()
    )


@app.patch(
    "/api/v1/task-checklist-items/{item_id}",
    response_model=schemas.TaskChecklistItemResponse,
    tags=["Task checklist"],
    summary="Обновить пункт чек-листа задачи",
    responses={404: {"description": "Пункт чек-листа не найден"}},
)
def update_task_checklist_item(
    item_id: uuid.UUID,
    payload: schemas.TaskChecklistItemUpdate,
    db: Session = Depends(get_db),
):
    checklist_item = db.query(TaskChecklistItem).filter(TaskChecklistItem.id == item_id).first()
    if not checklist_item:
        raise HTTPException(status_code=404, detail="Пункт чек-листа не найден")

    changed_fields = payload.model_fields_set
    if "title" in changed_fields:
        checklist_item.title = payload.title
    if "sort_order" in changed_fields:
        checklist_item.sort_order = payload.sort_order
    if "is_completed" in changed_fields:
        checklist_item.is_completed = payload.is_completed
        if payload.is_completed:
            checklist_item.completed_at = datetime.utcnow()
            checklist_item.completed_by_user_id = payload.completed_by_user_id
        else:
            checklist_item.completed_at = None
            checklist_item.completed_by_user_id = None
    elif "completed_by_user_id" in changed_fields and checklist_item.is_completed:
        checklist_item.completed_by_user_id = payload.completed_by_user_id

    db.commit()
    db.refresh(checklist_item)

    return checklist_item


@app.delete(
    "/api/v1/task-checklist-items/{item_id}",
    tags=["Task checklist"],
    summary="Удалить пункт чек-листа задачи",
    responses={404: {"description": "Пункт чек-листа не найден"}},
)
def delete_task_checklist_item(item_id: uuid.UUID, db: Session = Depends(get_db)):
    checklist_item = db.query(TaskChecklistItem).filter(TaskChecklistItem.id == item_id).first()
    if not checklist_item:
        raise HTTPException(status_code=404, detail="Пункт чек-листа не найден")

    db.delete(checklist_item)
    db.commit()

    return {"status": "success", "message": "Пункт чек-листа удалён"}


@app.post(
    "/api/v1/tasks/{task_id}/comments",
    response_model=schemas.TaskCommentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Task comments"],
    summary="Добавить комментарий к задаче",
    responses={404: {"description": "Задача не найдена"}},
)
def add_task_comment(
    task_id: uuid.UUID,
    payload: schemas.TaskCommentCreate,
    db: Session = Depends(get_db),
):
    get_task_or_404(task_id, db)
    comment = TaskComment(
        id=uuid.uuid4(),
        task_id=task_id,
        author_user_id=payload.author_user_id,
        text=payload.text,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    return comment


@app.get(
    "/api/v1/tasks/{task_id}/comments",
    response_model=list[schemas.TaskCommentResponse],
    tags=["Task comments"],
    summary="Получить комментарии задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_comments(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    return (
        db.query(TaskComment)
        .filter(TaskComment.task_id == task_id)
        .order_by(TaskComment.created_at)
        .all()
    )


@app.post(
    "/api/v1/tasks/{task_id}/attachments",
    response_model=schemas.TaskAttachmentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Task attachments"],
    summary="Загрузить вложение к задаче",
    description="Сохраняет файл в MinIO, а метаданные вложения в PostgreSQL.",
    responses={404: {"description": "Задача не найдена"}},
)
async def upload_task_attachment(
    task_id: uuid.UUID,
    uploaded_file: UploadFile = File(..., description="Файл вложения"),
    uploaded_by_user_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    get_task_or_404(task_id, db)
    ensure_storage_bucket_exists()

    file_bytes = await uploaded_file.read()
    file_size = len(file_bytes)
    media_id = uuid.uuid4()
    file_extension = get_file_extension(uploaded_file)
    object_name = f"tasks/{task_id}/{media_id}.{file_extension}"
    content_type = uploaded_file.content_type or "application/octet-stream"

    minio_client.put_object(
        bucket_name=BUCKET_NAME,
        object_name=object_name,
        data=io.BytesIO(file_bytes),
        length=file_size,
        content_type=content_type,
    )

    attachment = TaskAttachment(
        id=uuid.uuid4(),
        task_id=task_id,
        media_id=media_id,
        object_name=object_name,
        original_filename=uploaded_file.filename or object_name,
        content_type=content_type,
        file_size=file_size,
        uploaded_by_user_id=uploaded_by_user_id,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)

    return build_task_attachment_response(attachment)


@app.get(
    "/api/v1/tasks/{task_id}/attachments",
    response_model=list[schemas.TaskAttachmentResponse],
    tags=["Task attachments"],
    summary="Получить вложения задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_attachments(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    attachments = (
        db.query(TaskAttachment)
        .filter(TaskAttachment.task_id == task_id)
        .order_by(TaskAttachment.uploaded_at)
        .all()
    )

    return [build_task_attachment_response(attachment) for attachment in attachments]


@app.get(
    "/api/v1/tasks/{task_id}/status-history",
    response_model=list[schemas.TaskStatusHistoryResponse],
    tags=["Task status history"],
    summary="Получить историю статусов задачи",
    responses={404: {"description": "Задача не найдена"}},
)
def get_task_status_history(task_id: uuid.UUID, db: Session = Depends(get_db)):
    get_task_or_404(task_id, db)
    return (
        db.query(TaskStatusHistory)
        .filter(TaskStatusHistory.task_id == task_id)
        .order_by(TaskStatusHistory.changed_at)
        .all()
    )


@app.post(
    "/api/v1/galleries/{gallery_id}/items",
    response_model=schemas.GalleryUploadResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Gallery photos"],
    summary="Загрузить фотографии в галерею",
    description=(
        "Принимает один или несколько файлов изображений. "
        "Файлы сохраняются в MinIO, а метаданные сохраняются в PostgreSQL."
    ),
    responses={
        404: {"description": "Галерея не найдена"},
        400: {"description": "Передан файл, который не является изображением"},
    },
)
async def upload_gallery_photos(
    gallery_id: uuid.UUID,
    uploaded_files: list[UploadFile] = File(..., description="Файлы изображений JPG/PNG/WebP/GIF"),
    db: Session = Depends(get_db),
):
    gallery = db.query(Gallery).filter(Gallery.id == gallery_id).first()
    if not gallery:
        raise HTTPException(status_code=404, detail="Галерея не найдена")

    ensure_storage_bucket_exists()

    max_sort_order = (
        db.query(func.max(GalleryItem.sort_order))
        .filter(GalleryItem.gallery_id == gallery_id)
        .scalar()
    )
    next_sort_order = (max_sort_order if max_sort_order is not None else -1) + 1

    uploaded_assets = []

    for file in uploaded_files:
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail=f"Файл {file.filename} не является изображением",
            )

        file_bytes = await file.read()
        file_size = len(file_bytes)
        media_id = uuid.uuid4()
        file_extension = get_file_extension(file)
        object_name = f"{media_id}.{file_extension}"

        minio_client.put_object(
            bucket_name=BUCKET_NAME,
            object_name=object_name,
            data=io.BytesIO(file_bytes),
            length=file_size,
            content_type=file.content_type,
        )

        gallery_item = GalleryItem(
            id=uuid.uuid4(),
            gallery_id=gallery_id,
            media_id=media_id,
            object_name=object_name,
            original_filename=file.filename or object_name,
            content_type=file.content_type,
            file_size=file_size,
            caption=file.filename,
            sort_order=next_sort_order,
        )
        db.add(gallery_item)
        db.flush()

        uploaded_assets.append(
            schemas.GalleryItemUploadResponse(
                id=gallery_item.id,
                media_id=gallery_item.media_id,
                original_filename=gallery_item.original_filename,
                file_url=build_file_url(gallery_item.object_name),
            )
        )
        next_sort_order += 1

    db.commit()

    return schemas.GalleryUploadResponse(
        status="success",
        message=f"Успешно добавлено изображений: {len(uploaded_assets)}",
        uploaded_assets=uploaded_assets,
    )


@app.get(
    "/api/v1/galleries",
    response_model=schemas.GalleryListResponse,
    tags=["Galleries"],
    summary="Получить список галерей",
    description="Возвращает все галереи вместе со списком фотографий внутри каждой галереи.",
)
def get_galleries(db: Session = Depends(get_db)):
    galleries = db.query(Gallery).order_by(Gallery.created_at.desc()).all()

    return schemas.GalleryListResponse(
        total=len(galleries),
        items=[build_gallery_response(gallery, db) for gallery in galleries],
    )


@app.get(
    "/api/v1/galleries/{gallery_id}/items",
    response_model=schemas.GalleryPhotoListResponse,
    tags=["Gallery photos"],
    summary="Получить фотографии галереи",
    description="Возвращает только фотографии выбранной галереи.",
    responses={404: {"description": "Галерея не найдена"}},
)
def get_gallery_items(gallery_id: uuid.UUID, db: Session = Depends(get_db)):
    gallery = db.query(Gallery).filter(Gallery.id == gallery_id).first()
    if not gallery:
        raise HTTPException(status_code=404, detail="Галерея не найдена")

    items = (
        db.query(GalleryItem)
        .filter(GalleryItem.gallery_id == gallery_id)
        .order_by(GalleryItem.sort_order)
        .all()
    )

    return schemas.GalleryPhotoListResponse(
        gallery_id=gallery_id,
        total=len(items),
        items=[build_gallery_item_response(item) for item in items],
    )


@app.get(
    "/api/v1/gallery-items/{item_id}",
    response_model=schemas.GalleryItemResponse,
    tags=["Gallery photos"],
    summary="Получить одно фото по ID",
    description="Возвращает метаданные одной фотографии и ссылку на файл в MinIO.",
    responses={404: {"description": "Фотография не найдена"}},
)
def get_gallery_item(item_id: uuid.UUID, db: Session = Depends(get_db)):
    item = db.query(GalleryItem).filter(GalleryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Фотография не найдена")

    return build_gallery_item_response(item)


@app.get(
    "/api/v1/galleries/{slug}",
    response_model=schemas.GalleryResponse,
    tags=["Galleries"],
    summary="Получить галерею по slug",
    description="Возвращает одну галерею вместе со всеми фотографиями.",
    responses={404: {"description": "Галерея не найдена"}},
)
def get_gallery_by_slug(slug: str, db: Session = Depends(get_db)):
    gallery = db.query(Gallery).filter(Gallery.slug == slug).first()
    if not gallery:
        raise HTTPException(status_code=404, detail="Галерея не найдена")

    return build_gallery_response(gallery, db)


@app.get(
    "/api/v1/units/{unit_id}/gallery",
    response_model=schemas.GalleryResponse,
    tags=["Units", "Galleries"],
    summary="Получить галерею отряда",
    description="Ищет галерею, у которой поле unit_id равно ID выбранного отряда.",
    responses={404: {"description": "Галерея для отряда не найдена"}},
)
def get_unit_gallery(unit_id: uuid.UUID, db: Session = Depends(get_db)):
    gallery = db.query(Gallery).filter(Gallery.unit_id == unit_id).first()
    if not gallery:
        raise HTTPException(status_code=404, detail="Галерея для отряда не найдена")

    return build_gallery_response(gallery, db)
