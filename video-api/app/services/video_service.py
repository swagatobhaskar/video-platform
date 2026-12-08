from uuid import UUID
from datetime import datetime, UTC
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from app.domain.video_manager import VideoManager
from app.repositories.video_repository import VideoRepository
from app.repositories.series_repository import SeriesRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.video_transcript_repository import VideoTranscriptRepository
from app.models import Video, VideoPublicationStatusEnum
from app.exceptions.video import VideoPublishError, VideoNotFound, VideoArchiveFailed, DuplicateEntryError
from app.exceptions.series import SeriesNotFound
from app.exceptions.category import CategoryNotFound
from app.exceptions.video_transcript import VideoTranscriptNotFound
from app.core.database import AsyncSession
from app.storage.r2_video_storage import R2VideoStorage
from app.storage.image_storage import ImageStorage
from app.schemas.video_schema import (
    PublishReadinessResponse, VideoUploadHistoryRead, VideoMetadataUpdate, 
    VideoSEOUpdate, AutoSaveFormData, VideoPlayerViewSchema
)

from app.core.config import get_settings
settings = get_settings()

class VideoService:
    def __init__(
        self,
        session: AsyncSession,
        video_repository: VideoRepository,
        storage: R2VideoStorage,
        series_repository: SeriesRepository,
        category_repository: CategoryRepository,
        video_transcript_repository: VideoTranscriptRepository,
        # manager: VideoManager should probably not be injected because the VideoManager is created for a particular Video
        # So you don't have a reusable manager instance to inject.
        # manager: VideoManager
    ):
        self.session = session
        self.video_repository = video_repository
        self.storage = storage
        self.series_repository = series_repository
        self.category_repository = category_repository
        self.video_transcript_repository = video_transcript_repository
        # self.manager = manager


    async def get_publish_readiness(self, video_id: UUID) -> PublishReadinessResponse:
        video_stage = await self.video_repository.get_publication_stage(video_id)
        
        if video_stage is None:
            raise VideoNotFound()

        if video_stage == VideoPublicationStatusEnum.PUBLISHED:
            # return { "published": True, "can_publish": True, "errors": None }
            return PublishReadinessResponse(published=True, can_publish=True, errors=None)
        
        if video_stage == VideoPublicationStatusEnum.DRAFT:
            video = await self.video_repository.get_unpublished_video(video_id)
            
            if not video:
                raise VideoNotFound()

            manager = VideoManager(video)
            
            # return { "published": False, "can_publish": manager.can_publish, "errors": manager.publish_errors }
            return PublishReadinessResponse(
                published=False,
                can_publish=manager.can_publish,
                errors=manager.publish_errors if not manager.can_publish else None
            )

        raise VideoNotFound()  # This should not happen if the video exists, but it's a safeguard.            


    async def publish(self, video_id: UUID) -> Video:
        video = await self.video_repository.get_unpublished_video(video_id)

        if not video:
            raise VideoNotFound()

        manager = VideoManager(video)

        if not manager.can_publish:
            # raise ValueError(f"Video cannot be published: {self.publish_errors}")
            raise VideoPublishError(manager.publish_errors)

        # It can be done also, because you already have the entity. and let the service commit.:
        # video.publication_status = VideoPublicationStatusEnum.PUBLISHED
        # video.published_at = datetime.now(UTC)

        await self.video_repository.update(
            video_id,
            publication_status = VideoPublicationStatusEnum.PUBLISHED,
            published_at = datetime.now(UTC),
        )

        try:
            await self.session.commit()
        except SQLAlchemyError:
            await self.session.rollback()
            # logger.exception("Database Error. Video publish failed!")
            raise

        # Fetch a fresh instance with relationships loaded

        # Another important improvement: Set expire_on_commit=False
        # This prevents SQLAlchemy from automatically expiring ORM attributes after a commit.
        # It is generally a useful configuration for FastAPI applications using SQLAlchemy's async ORM.
        video = await self.video_repository.get_by_id(video_id)

        if not video:
            raise VideoNotFound()

        return video
        # A bare `raise` is correct. What does bare raise mean?
        #
        # Inside:
        # except SQLAlchemyError:
        #     await self.session.rollback()
        #     raise
        # bare raise means: Re-raise the exact exception that was caught.
        # So if SQLAlchemy throws: IntegrityError
        # you rollback and then propagate that same IntegrityError.
        #
        # It's equivalent conceptually to:
        # except SQLAlchemyError as exc:
        #     await self.session.rollback()
        #     raise exc
        # but bare raise is preferable because it preserves the original traceback more cleanly.

    async def get_detail(self, id: UUID):
        video = await self.video_repository.get_video_detail(id)

        if not video:
            raise VideoNotFound()

        return video

    async def delete(self, id:UUID):
        video = await self.video_repository.get(id)

        if video is None:
            raise VideoNotFound()

        # Save these BEFORE deleting the ORM object.
        object_key = video.object_key
        thumbnail_key = video.thumbnail_object_key

        try:
            await self.video_repository.delete(video)
            # delete UploadSession and TranscodeTask records are handled by cascade delete in the ORM model.
            await self.session.commit()

        except SQLAlchemyError:
            await self.session.rollback()
            raise

        # Delete storage objects only after DB deletion succeeds.
        if object_key:
            self.storage.delete_video(str(object_key))

        if thumbnail_key:
            image_storage = ImageStorage()
            image_storage.delete(thumbnail_key, settings.thumbnails_bucket)
        """
        Eventually, this is a good candidate for an asynchronous cleanup job:

            VideoService.delete()
                │
                ├── DB delete + commit
                │
                └── enqueue "delete_video_storage"
                                ↓
                            Celery
                                ↓
                               R2

        That way, the user-facing delete operation is primarily concerned with the database transaction, while storage cleanup is reliable and retryable.
        """
        return {
            "message": "Video deleted successfully.",
            "video_id": str(id),
        }

    async def list(self, status: VideoPublicationStatusEnum | None = None):
        return await self.video_repository.list_videos(status)

    async def get_upload_history(self): # -> list[VideoUploadHistoryRead]:
        videos = await self.video_repository.get_upload_history()

        # return [
        #     VideoUploadHistoryRead(
        #         **VideoUploadHistoryRead.model_validate(video).model_dump(),
        #         video_status=video.upload_status,
        #         progress_percent=video.task_progress_percent
        #     ) for video in videos
        # ]
        return [
            VideoUploadHistoryRead(
                id=video.id,
                title=video.title,
                slug=video.slug,
                language=video.language,
                episode_number=video.episode_number,
                thumbnail_object_key=video.thumbnail_key,
                created_at=video.created_at,
                category=video.category,
                series=video.series,
                video_status=video.processing_status,
                progress_percent=video.progress_percent,
                publication_status=video.publication_status,
                published_at=video.published_at,
            )
            for video in videos
        ]

    async def get_videos_requiring_user_action(self):
        drafts = await self.video_repository.get_drafts()

        response = []

        for video in drafts:
            manager = VideoManager(video)
            if manager.can_publish:
                continue

            response.append(
                {
                    "video_id": video.id,
                    "title": video.title,
                    "upload_status": manager.upload_status,
                    "transcoded": manager.transcoded,
                    "errors": manager.publish_errors,
                }
            )
    
        return response

    async def archive(self, id: UUID):
        video = await self.video_repository.get(id)

        if not video:
            raise VideoNotFound()
        
        archived = await self.video_repository.archive_video(id)

        if not archived:
            raise VideoArchiveFailed()

        try:
            await self.session.commit()
        except SQLAlchemyError:
            await self.session.rollback()
            # logger.exception("Database error. Failed to archive video %s", video_id)
            raise

        return {
            "message": "Video archived successfully.",
            "status": "archived",
        }

    async def get_admin_view(self, status: VideoPublicationStatusEnum | None = None):
        return await self.video_repository.get_for_admin(status)


    async def update_transcript(self, id:UUID):
        video = await self.video_repository.get_with_transcripts(id)

        if not video:
            raise VideoNotFound()


    async def update_metadata(self, id:UUID, req:VideoMetadataUpdate):
        video = await self.video_repository.get_for_metadata(id)

        if not video:
            raise VideoNotFound()

        # Without exclude_unset=True, you would accidentally overwrite existing values with NULL.
        update_data = req.model_dump(exclude_unset=True)

        return await self.update_video_fields(id, update_data)
        """
        try:
            await self.video_repository.update_data(update_data)
            return video
    
        except IntegrityError:
            await self.session.rollback()
            # raise HTTPException(status_code=400, detail="Invalid data. Update violates database constraints.")
            raise DuplicateEntryError()
    
        except SQLAlchemyError:
            await self.session.rollback()
            # logger.exception("Database error while updating video %s", video_id)
            raise
        """

    async def update_seo(self, id:UUID, req:VideoSEOUpdate):
        video = await self.video_repository.get_for_seo(id)

        if not video:
            raise VideoNotFound()

        # Without exclude_unset=True, you would accidentally overwrite existing values with NULL.
        seo_data = req.model_dump(exclude_unset=True)

        return await self.update_video_fields(id, seo_data)
        """
        try:
            await self.video_repository.update_data(seo_data)
            return video
    
        except SQLAlchemyError:
            await self.session.rollback()
            # logger.exception("Database error while updating video %s", video_id)
            raise
        """

    # Used for metadata and SEO update
    async def update_video_fields(self, video_id: UUID, data: dict):
        video = await self.video_repository.get(video_id)

        if video is None:
            raise VideoNotFound()

        # If the client included a slug in the PATCH request,
        # normalize and validate it.
        if "slug" in data:
            # Convert None to an empty string and remove leading/trailing whitespace.
            slug = (data["slug"] or "").strip()

            # If the slug is empty, regenerate it from the current title.
            if not slug:
                # Slug generation requires a title.
                # This should rarely happen, but guard against it anyway.
                if not video.title:
                    raise ValueError("Cannot generate slug because the video has no title.")

                # Generate a unique slug using the title already stored in the database.
                data["slug"] = await self.video_repository.generate_unique_slug(video.title, exclude_video_id=video_id)
            else:
                # Store the cleaned-up slug back into the update payload.
                data["slug"] = slug

        # If the client changed the title but didn't explicitly provide a slug,
        # automatically regenerate the slug from the new title.
        elif "title" in data:
            data["slug"] = await self.video_repository.generate_unique_slug(data["title"], exclude_video_id=video_id)

        # If we're about to save a slug (either user-provided or auto-generated),
        # ensure no other video already uses it.
        if "slug" in data:
            if await self.video_repository.slug_exists(
                data["slug"],
                exclude_video_id=video_id,
            ):
                raise ValueError("Slug already exists.")

        VIDEO_UPDATEABLE_FIELDS = {
            "series_id",
            "category_id",
            "title",
            "description",
            "slug",
            "language",
            "episode_number",
            # "seo_tags",
            # "keywords",
            "secondary_keywords",
            "focus_keywords",
            "seo_summary_en",
            "meta_title",
            "meta_description",
            "thumbnail_alt_text",
            "search_intent",
        }

        # Apply every updated field to the SQLAlchemy model.
        for field, value in data.items():
            if field not in VIDEO_UPDATEABLE_FIELDS:
                raise ValueError(f"Field '{field}' cannot be updated.")

            setattr(video, field, value)

        try:
            video = await self.video_repository.update(video_id, **data)
            await self.session.commit()

        except IntegrityError:
            await self.session.rollback()
            raise DuplicateEntryError()

        except SQLAlchemyError:
            await self.session.rollback()
            raise

        return video


    async def autosave_formdata(self, video_id: UUID, req:AutoSaveFormData):
        video = await self.video_repository.get(video_id)
        
        if not video:
            raise VideoNotFound()

        autosave_data = req.model_dump(exclude_unset=True)

        return await self.update_video_fields(video_id, autosave_data)


    async def get_video_player_page_data(self, video_id: UUID):
        """
        Input: video_id

        Output: title, description, meta_title, meta_description, JSON-LD,
            series, category, category_name, category_image_url,
            thumbnail_object_key, dash/hls manifest key,
            published at, bitrate, codec, width, height, fps, view count,
            like count, dislike count, thumbnail_alt_text, duration_seconds,
            language, slug.
            
            Also, upload session info: upload_session_id, upload_status, uploaded_files_count, total_files.
        """
        
        video = await self.video_repository.get_with_category_series_transcript_upload_session(video_id)
                
        if not video:
            raise VideoNotFound()

        # Get related data
        series = video.series
        category = video.category
        transcripts = video.video_transcripts or []

        # Defaults when no upload session exists
        upload_session_id = None
        upload_status = None
        uploaded_files_count = None
        total_files = None

        # Prefer TranscodedUploadSession, for now
        if video.transcoded_upload_session:
            session = video.transcoded_upload_session

            upload_session_id = session.id
            upload_status = session.status.value
            uploaded_files_count = session.uploaded_files_count
            total_files = session.total_files

        elif video.upload_session:
            session = video.upload_session

            upload_session_id = session.id
            upload_status = session.status.value
            uploaded_files_count = session.uploaded_parts_count
            total_files = session.total_parts
        
        return VideoPlayerViewSchema(
            id = video.id,
            title = video.title,
            slug = video.slug,
            language = video.language,
            description = video.description,
            meta_title = video.meta_title,
            meta_description = video.meta_description,

            thumbnail_object_key = video.thumbnail_key,
            thumbnail_alt_text = video.thumbnail_alt_text,

            dash_manifest_key = video.dash_manifest_key,
            hls_manifest_key = video.hls_manifest_key,

            published_at = video.published_at,
            bitrate = video.bitrate,
            codec = video.codec,
            width = video.width,
            height = video.height,
            fps = video.fps,
            duration_seconds = video.duration_seconds,
            
            view_count = video.view_count,
            like_count = video.like_count,
            dislike_count = video.dislike_count,

            category=category,
            series=series,
            video_transcripts=transcripts,

            category_id = video.category_id,
            # category_name = category.name,
            # category_image_url = category.image_url,
            
            series_id = video.series_id,
            # series_name = series.name,
            episode_number = video.episode_number,

            upload_session_id=upload_session_id,
            upload_status=upload_status,
            uploaded_files_count=uploaded_files_count,
            total_files=total_files,
        )
