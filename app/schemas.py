import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import (
    AnalyticsMetric,
    ContentStatus,
    EventParticipantStatus,
    EventResponseValue,
    ExportEntityType,
    ExportFormat,
    ExportStatus,
    KnowledgeBaseStatus,
    NotificationChannel,
    NotificationType,
    TaskDependencyType,
    TaskPriority,
    TaskStatus,
    UnitMembershipStatus,
    VisibilityType,
)


class GalleryItemResponse(BaseModel):
    """One photo in a gallery."""

    id: uuid.UUID = Field(..., description="ID записи фотографии в базе данных")
    gallery_id: uuid.UUID = Field(..., description="ID галереи, к которой относится фото")
    media_id: uuid.UUID = Field(..., description="ID файла в системе хранения")
    object_name: str = Field(..., description="Имя объекта в MinIO")
    original_filename: str = Field(..., description="Исходное имя файла, загруженного фотографом")
    content_type: str = Field(..., description="MIME-тип файла, например image/jpeg")
    file_size: int = Field(..., description="Размер файла в байтах")
    caption: str | None = Field(None, description="Подпись к фотографии")
    sort_order: int = Field(..., description="Порядок отображения фотографии в галерее")
    uploaded_at: datetime = Field(..., description="Дата и время загрузки фотографии")
    file_url: str = Field(..., description="Публичная ссылка на изображение")

    model_config = ConfigDict(from_attributes=True)


class GalleryItemUploadResponse(BaseModel):
    """Short response after uploading one photo."""

    id: uuid.UUID = Field(..., description="ID записи фотографии в базе данных")
    media_id: uuid.UUID = Field(..., description="ID файла в системе хранения")
    original_filename: str = Field(..., description="Исходное имя файла")
    file_url: str = Field(..., description="Публичная ссылка на изображение")


class GalleryUploadResponse(BaseModel):
    """Response after uploading one or more photos."""

    status: str = Field(..., examples=["success"])
    message: str = Field(..., examples=["Успешно добавлено изображений: 2"])
    uploaded_assets: list[GalleryItemUploadResponse]


class GalleryCreate(BaseModel):
    """Data for creating a gallery."""

    title: str = Field(..., max_length=500, description="Название фотогалереи")
    description: str | None = Field(None, description="Описание мероприятия или отряда")
    unit_id: uuid.UUID | None = Field(None, description="ID отряда, к которому привязана галерея")
    direction_id: uuid.UUID | None = Field(None, description="ID направления")
    event_id: uuid.UUID | None = Field(None, description="ID события")


class GalleryResponse(BaseModel):
    """Gallery with all photos inside it."""

    id: uuid.UUID
    unit_id: uuid.UUID | None
    direction_id: uuid.UUID | None
    event_id: uuid.UUID | None
    title: str
    slug: str
    description: str | None
    cover_media_id: uuid.UUID | None
    status: ContentStatus
    created_by_user_id: uuid.UUID
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    items: list[GalleryItemResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class GalleryListResponse(BaseModel):
    """List of galleries."""

    total: int = Field(..., description="Количество найденных галерей")
    items: list[GalleryResponse]


class GalleryPhotoListResponse(BaseModel):
    """List of photos for one gallery."""

    gallery_id: uuid.UUID
    total: int
    items: list[GalleryItemResponse]


class DocumentCreate(BaseModel):
    """Data for creating a document."""

    title: str = Field(..., max_length=500)
    description: str | None = None
    category: str | None = Field(None, max_length=100)
    unit_id: uuid.UUID | None = None
    direction_id: uuid.UUID | None = None


class DocumentResponse(BaseModel):
    """Document response."""

    id: uuid.UUID
    title: str
    category: str | None
    description: str | None
    media_id: uuid.UUID
    file_url: str = Field(..., description="Ссылка на скачивание файла документа из MinIO")
    status: ContentStatus
    visibility: VisibilityType
    created_by_user_id: uuid.UUID
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UnitMembershipCreate(BaseModel):
    """Data for adding a user to a unit."""

    user_id: uuid.UUID = Field(..., description="ID пользователя")
    status: UnitMembershipStatus = Field(
        UnitMembershipStatus.pending,
        description="Статус членства пользователя в отряде",
    )


class UnitMembershipUpdate(BaseModel):
    """Data for changing membership status."""

    status: UnitMembershipStatus = Field(..., description="Новый статус членства")


class UnitMembershipResponse(BaseModel):
    """User membership in a unit."""

    id: uuid.UUID
    unit_id: uuid.UUID
    user_id: uuid.UUID
    status: UnitMembershipStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UnitMembershipListResponse(BaseModel):
    """List of unit memberships."""

    total: int = Field(..., description="Количество найденных членств")
    items: list[UnitMembershipResponse]


class EventParticipantCreate(BaseModel):
    """Data for adding a participant to an event."""

    user_id: uuid.UUID = Field(..., description="ID участника мероприятия")
    status: EventParticipantStatus = Field(
        EventParticipantStatus.registered,
        description="Статус участника мероприятия",
    )
    registered_by_user_id: uuid.UUID | None = Field(None, description="ID пользователя, добавившего участника")
    note: str | None = Field(None, description="Заметка по участнику")


class EventParticipantUpdate(BaseModel):
    """Data for updating an event participant."""

    status: EventParticipantStatus | None = Field(None, description="Новый статус участника")
    note: str | None = Field(None, description="Новая заметка по участнику")


class EventParticipantResponse(BaseModel):
    """Event participant."""

    id: uuid.UUID
    event_id: uuid.UUID
    user_id: uuid.UUID
    status: EventParticipantStatus
    registered_by_user_id: uuid.UUID | None
    note: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventParticipantListResponse(BaseModel):
    """List of event participants."""

    total: int = Field(..., description="Количество найденных участников мероприятия")
    items: list[EventParticipantResponse]


class EventResponseCreate(BaseModel):
    """Data for creating an event response."""

    user_id: uuid.UUID = Field(..., description="ID пользователя, ответившего на мероприятие")
    response: EventResponseValue = Field(EventResponseValue.going, description="Ответ пользователя на мероприятие")
    comment: str | None = Field(None, description="Комментарий к ответу")


class EventResponseUpdate(BaseModel):
    """Data for updating an event response."""

    response: EventResponseValue | None = Field(None, description="Новый ответ пользователя")
    comment: str | None = Field(None, description="Новый комментарий к ответу")


class EventResponseResponse(BaseModel):
    """User response to an event."""

    id: uuid.UUID
    event_id: uuid.UUID
    user_id: uuid.UUID
    response: EventResponseValue
    comment: str | None
    responded_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventResponseListResponse(BaseModel):
    """List of event responses."""

    total: int = Field(..., description="Количество найденных ответов на мероприятие")
    items: list[EventResponseResponse]


class NotificationCreate(BaseModel):
    """Data for creating a notification."""

    title: str = Field(..., max_length=500, description="Заголовок уведомления")
    message: str = Field(..., min_length=1, description="Текст уведомления")
    notification_type: NotificationType = Field(NotificationType.system, description="Тип уведомления")
    channel: NotificationChannel = Field(NotificationChannel.in_app, description="Канал уведомления")
    related_entity_type: str | None = Field(None, max_length=100, description="Тип связанной сущности")
    related_entity_id: uuid.UUID | None = Field(None, description="ID связанной сущности")
    data: dict | None = Field(None, description="Дополнительные данные уведомления")


class NotificationUpdate(BaseModel):
    """Data for updating notification read state."""

    is_read: bool | None = Field(None, description="Признак прочитанности уведомления")


class NotificationResponse(BaseModel):
    """Notification response."""

    id: uuid.UUID
    user_id: uuid.UUID
    notification_type: NotificationType
    channel: NotificationChannel
    title: str
    message: str
    related_entity_type: str | None
    related_entity_id: uuid.UUID | None
    data: dict | None
    read_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationListResponse(BaseModel):
    """List of notifications."""

    total: int = Field(..., description="Количество найденных уведомлений")
    unread_total: int = Field(..., description="Количество непрочитанных уведомлений")
    items: list[NotificationResponse]


class NotificationSettingCreate(BaseModel):
    """Data for creating or updating notification setting."""

    notification_type: NotificationType = Field(..., description="Тип уведомления")
    channel: NotificationChannel = Field(..., description="Канал уведомления")
    is_enabled: bool = Field(True, description="Включены ли уведомления")


class NotificationSettingUpdate(BaseModel):
    """Data for updating notification setting."""

    is_enabled: bool = Field(..., description="Включены ли уведомления")


class NotificationSettingResponse(BaseModel):
    """Notification setting response."""

    id: uuid.UUID
    user_id: uuid.UUID
    notification_type: NotificationType
    channel: NotificationChannel
    is_enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationSettingListResponse(BaseModel):
    """List of notification settings."""

    total: int = Field(..., description="Количество настроек уведомлений")
    items: list[NotificationSettingResponse]


class KnowledgeBaseArticleCreate(BaseModel):
    """Data for creating a knowledge base article."""

    title: str = Field(..., max_length=500, description="Заголовок статьи")
    summary: str | None = Field(None, description="Краткое описание статьи")
    content: str = Field(..., min_length=1, description="Содержимое статьи")
    category: str | None = Field(None, max_length=100, description="Категория статьи")
    status: KnowledgeBaseStatus = Field(KnowledgeBaseStatus.draft, description="Статус статьи")
    created_by_user_id: uuid.UUID = Field(..., description="ID автора статьи")


class KnowledgeBaseArticleUpdate(BaseModel):
    """Data for updating a knowledge base article."""

    title: str | None = Field(None, max_length=500, description="Заголовок статьи")
    summary: str | None = Field(None, description="Краткое описание статьи")
    content: str | None = Field(None, min_length=1, description="Содержимое статьи")
    category: str | None = Field(None, max_length=100, description="Категория статьи")
    status: KnowledgeBaseStatus | None = Field(None, description="Статус статьи")


class KnowledgeBaseArticleResponse(BaseModel):
    """Knowledge base article."""

    id: uuid.UUID
    title: str
    slug: str
    summary: str | None
    content: str
    category: str | None
    status: KnowledgeBaseStatus
    created_by_user_id: uuid.UUID
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeBaseArticleListResponse(BaseModel):
    """List of knowledge base articles."""

    total: int = Field(..., description="Количество найденных статей")
    items: list[KnowledgeBaseArticleResponse]


class DataExportCreate(BaseModel):
    """Data for requesting export."""

    entity_type: ExportEntityType = Field(..., description="Какие данные нужно экспортировать")
    export_format: ExportFormat = Field(ExportFormat.json, description="Формат экспорта")
    requested_by_user_id: uuid.UUID = Field(..., description="ID пользователя, запросившего экспорт")
    filters: dict | None = Field(None, description="Фильтры экспорта")


class DataExportUpdate(BaseModel):
    """Data for updating export job status."""

    status: ExportStatus | None = Field(None, description="Новый статус экспорта")
    file_object_name: str | None = Field(None, max_length=500, description="Имя файла экспорта в хранилище")
    error_message: str | None = Field(None, description="Текст ошибки экспорта")


class DataExportResponse(BaseModel):
    """Data export job."""

    id: uuid.UUID
    entity_type: ExportEntityType
    export_format: ExportFormat
    status: ExportStatus
    requested_by_user_id: uuid.UUID
    filters: dict | None
    file_object_name: str | None
    file_url: str | None = Field(None, description="Публичная ссылка на файл экспорта")
    error_message: str | None
    requested_at: datetime
    completed_at: datetime | None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DataExportListResponse(BaseModel):
    """List of data export jobs."""

    total: int = Field(..., description="Количество найденных экспортов")
    items: list[DataExportResponse]


class AnalyticsSliceCreate(BaseModel):
    """Data for creating an analytics slice."""

    name: str = Field(..., max_length=500, description="Название аналитического среза")
    metric: AnalyticsMetric = Field(..., description="Метрика аналитического среза")
    filters: dict | None = Field(None, description="Фильтры среза")
    generated_by_user_id: uuid.UUID | None = Field(None, description="ID пользователя, создавшего срез")


class AnalyticsSliceResponse(BaseModel):
    """Analytics slice response."""

    id: uuid.UUID
    name: str
    metric: AnalyticsMetric
    filters: dict | None
    result: dict
    generated_by_user_id: uuid.UUID | None
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalyticsSliceListResponse(BaseModel):
    """List of analytics slices."""

    total: int = Field(..., description="Количество найденных аналитических срезов")
    items: list[AnalyticsSliceResponse]


class TaskAssigneeCreate(BaseModel):
    """Data for assigning a user to a task."""

    user_id: uuid.UUID = Field(..., description="ID исполнителя задачи")
    assigned_by_user_id: uuid.UUID | None = Field(None, description="ID пользователя, назначившего исполнителя")


class TaskAssigneeResponse(BaseModel):
    """Task assignee."""

    id: uuid.UUID
    task_id: uuid.UUID
    user_id: uuid.UUID
    assigned_by_user_id: uuid.UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskWatcherCreate(BaseModel):
    """Data for adding a task watcher."""

    user_id: uuid.UUID = Field(..., description="ID наблюдателя задачи")


class TaskWatcherResponse(BaseModel):
    """Task watcher."""

    id: uuid.UUID
    task_id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskDependencyCreate(BaseModel):
    """Data for adding a task dependency."""

    depends_on_task_id: uuid.UUID = Field(..., description="ID задачи, от которой зависит текущая")
    dependency_type: TaskDependencyType = Field(
        TaskDependencyType.blocks,
        description="Тип зависимости между задачами",
    )


class TaskDependencyResponse(BaseModel):
    """Dependency between two tasks."""

    id: uuid.UUID
    task_id: uuid.UUID
    depends_on_task_id: uuid.UUID
    dependency_type: TaskDependencyType
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskChecklistItemCreate(BaseModel):
    """Data for creating a checklist item."""

    title: str = Field(..., max_length=500, description="Текст пункта чек-листа")
    sort_order: int = Field(0, description="Порядок отображения пункта")
    created_by_user_id: uuid.UUID | None = Field(None, description="ID автора пункта")


class TaskChecklistItemUpdate(BaseModel):
    """Data for updating a checklist item."""

    title: str | None = Field(None, max_length=500, description="Новый текст пункта")
    is_completed: bool | None = Field(None, description="Отметка выполнения")
    sort_order: int | None = Field(None, description="Новый порядок отображения")
    completed_by_user_id: uuid.UUID | None = Field(None, description="ID пользователя, отметившего выполнение")


class TaskChecklistItemResponse(BaseModel):
    """Task checklist item."""

    id: uuid.UUID
    task_id: uuid.UUID
    title: str
    is_completed: bool
    sort_order: int
    created_by_user_id: uuid.UUID | None
    completed_by_user_id: uuid.UUID | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskCommentCreate(BaseModel):
    """Data for creating a task comment."""

    author_user_id: uuid.UUID = Field(..., description="ID автора комментария")
    text: str = Field(..., min_length=1, description="Текст комментария")


class TaskCommentResponse(BaseModel):
    """Task comment."""

    id: uuid.UUID
    task_id: uuid.UUID
    author_user_id: uuid.UUID
    text: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskAttachmentResponse(BaseModel):
    """Task attachment metadata."""

    id: uuid.UUID
    task_id: uuid.UUID
    media_id: uuid.UUID
    object_name: str
    original_filename: str
    content_type: str
    file_size: int
    uploaded_by_user_id: uuid.UUID | None
    uploaded_at: datetime
    file_url: str = Field(..., description="Публичная ссылка на файл")


class TaskStatusHistoryResponse(BaseModel):
    """One task status change."""

    id: uuid.UUID
    task_id: uuid.UUID
    old_status: TaskStatus | None
    new_status: TaskStatus
    changed_by_user_id: uuid.UUID | None
    changed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskCreate(BaseModel):
    """Data for creating a task."""

    title: str = Field(..., max_length=500, description="Название задачи")
    description: str | None = Field(None, description="Описание задачи")
    unit_id: uuid.UUID | None = Field(None, description="ID отряда")
    direction_id: uuid.UUID | None = Field(None, description="ID направления")
    event_id: uuid.UUID | None = Field(None, description="ID события")
    status: TaskStatus = Field(TaskStatus.todo, description="Начальный статус задачи")
    priority: TaskPriority = Field(TaskPriority.normal, description="Приоритет задачи")
    created_by_user_id: uuid.UUID = Field(..., description="ID автора задачи")
    due_at: datetime | None = Field(None, description="Дедлайн задачи")


class TaskUpdate(BaseModel):
    """Data for updating a task."""

    title: str | None = Field(None, max_length=500, description="Название задачи")
    description: str | None = Field(None, description="Описание задачи")
    unit_id: uuid.UUID | None = Field(None, description="ID отряда")
    direction_id: uuid.UUID | None = Field(None, description="ID направления")
    event_id: uuid.UUID | None = Field(None, description="ID события")
    status: TaskStatus | None = Field(None, description="Новый статус задачи")
    priority: TaskPriority | None = Field(None, description="Новый приоритет задачи")
    due_at: datetime | None = Field(None, description="Дедлайн задачи")
    changed_by_user_id: uuid.UUID | None = Field(None, description="ID пользователя, изменившего задачу")


class TaskResponse(BaseModel):
    """Task with related data."""

    id: uuid.UUID
    unit_id: uuid.UUID | None
    direction_id: uuid.UUID | None
    event_id: uuid.UUID | None
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    created_by_user_id: uuid.UUID
    due_at: datetime | None
    created_at: datetime
    updated_at: datetime
    assignees: list[TaskAssigneeResponse] = Field(default_factory=list)
    watchers: list[TaskWatcherResponse] = Field(default_factory=list)
    dependencies: list[TaskDependencyResponse] = Field(default_factory=list)
    checklist_items: list[TaskChecklistItemResponse] = Field(default_factory=list)
    comments: list[TaskCommentResponse] = Field(default_factory=list)
    attachments: list[TaskAttachmentResponse] = Field(default_factory=list)
    status_history: list[TaskStatusHistoryResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class TaskListResponse(BaseModel):
    """List of tasks."""

    total: int = Field(..., description="Количество найденных задач")
    items: list[TaskResponse]
