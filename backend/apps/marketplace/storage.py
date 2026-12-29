from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class PublicMinIOStorage(S3Boto3Storage):
    """Store media in MinIO/S3 internally while serving browser URLs via Nginx proxy."""

    file_overwrite = False
    default_acl = None
    querystring_auth = False

    def url(self, name, parameters=None, expire=None, http_method=None):
        clean_name = name.lstrip("/")
        return f"{settings.PUBLIC_STORAGE_BASE_URL}/{clean_name}"
